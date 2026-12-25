"""Shared, offline interpretation of business actions. No DOM or runtime dependency."""
from collections import defaultdict
import re

EXCLUSION = re.compile(r'(?:不要|不需要|无需|不用|禁止|不做|不支持|\b(?:without|no|do not|exclude)\b)'
                       r'([^,，、。;；\n]*?)(?=但|改为|而是|功能的|[,，、。;；\n]|$)', re.I)


def positive(text):
    """Discard explicit exclusions within their clause before inferring an action."""
    return EXCLUSION.sub(' ',text).strip()


def instant_count(text):
    return bool(re.search(r'(?:搜索|筛选|选中|已选|勾选).{0,6}(?:数量|数目|计数|条数|结果数|个数)'
                          r'|(?:search|filter\w*|selected|checked)\b.{0,18}\bcount\b',text,re.I))


def actions(text):
    """Only strong, observable actions. Page genres and stylistic options stay in the catalog."""
    text = text.lower().strip()
    if not text:
        return set()
    found = set()
    if re.search(r'导出|下载|另存为?|(?:存成|保存为?|存为|生成)\s*(?:一份)?\s*\.?(?:csv|xlsx?|pdf|png|zip|excel)(?![a-z])'
                 r'|\b(?:download|export|save as|save .{1,32} as)\b',text):
        found.add('export')
    if re.search(r'剪[贴切]板|复制(?!\s*(?:当前|选中)?(?:图层|对象|画板|副本|模板|一份|此页|文件夹))'
                 r'|\b(?:clipboard|copy(?!\s+(?:(?:the|selected) )?(?:layers?|objects?|artboards?|templates?)\b))\b',text):
        found.add('copy')
    if re.search(r'统计口径|计算方式|指标定义|计费规则|指标说明|如何计算|\b(?:metric definitions?|billing rules?|how .{1,20} calculated)\b',text):
        found.add('explain')
    if re.search(r'下一篇|上一篇|下一章|上一章|阅读原文|查看原文|了解更多|\b(?:next article|previous article|read more|learn more)\b',text):
        found.add('link')
    if re.search(r'等待(?:提交|保存|上传|导出)|异步(?:提交|保存|导出)|(?:提交|保存|上传)中|(?:打开|导入)照片|防止重复提交'
                 r'|导出\s*png\b|\b(?:export png|import photos|async submit|while saving)\b',text):
        found.add('wait')
    if re.search(r'轻提示|(?:收藏|提交|保存|操作)成功|操作完成提示|完成后提示|(?:打开|导入)照片'
                 r'|\b(?:toast|snackbar|import photos)\b',text):
        found.add('notice')
    return found


def action_materials(text):
    """Return the phase of the actual action, not the first example in the gallery."""
    cues = actions(positive(text))
    pairs = {}
    if 'explain' in cues:
        pairs.update({'effect-47':'说明入口悬停或聚焦时扫线','effect-05':'点击后就近解释'})
    if 'link' in cues:
        pairs['effect-47']='文字链接悬停或聚焦时扫线'
    if 'wait' in cues:
        pairs['effect-59']='有实际等待时锁定按钮，完成后恢复'
    if 'export' in cues:
        pairs['effect-09']='文件实际生成后反馈结果'
    elif 'notice' in cues:
        pairs['effect-09']='操作完成后短暂提示结果，倒计时线随提示一起收起'
    if 'copy' in cues:
        pairs['effect-60']='写入剪贴板成功后确认，失败时允许重试'
    return pairs


def availability(item, selected):
    """Selected, installed and discoverable are different things in a project copy."""
    key = item['id']
    if 'number' not in item:
        return 'foundation'
    if 'portable' not in item:
        return 'indexed'
    if selected is not None and key not in selected:
        return 'available' if item.get('builtin') else 'unselected'
    return 'portable'


def inspect_actions(review, path, doc, catalog, *, gallery=False, selected=None):
    """Inspect actual controls, never the bundled CSS, gallery specimens or page copy."""
    nodes = [n for n in doc.nodes if not (gallery and
             (n.ancestor('data-case') or n.ancestor('lab-info') or n.ancestor('pds-demo')))]
    ids = {n.a['id']:n for n in nodes if n.a.get('id')}
    effects = {c['number']:c for c in catalog}
    markers = {c['marker']:c['number'] for c in catalog if c.get('marker')}
    terms = defaultdict(set)
    for c in catalog:
        for term in c['intents']:
            if len(term)>=4:
                terms[term.lower()].add(c['number'])
    detected, suggestions = set(), []
    for n in nodes:
        for key,value in n.a.items():
            if key.startswith('data-pds-'):
                number = markers.get(key) or markers.get(key+'='+value)
                if number:
                    detected.add(number)
        for cls in n.classes:
            if '.'+cls in markers:
                detected.add(markers['.'+cls])
    controls = 0

    def status(n):
        return n and (n.has('data-pds-toast') or n.a.get('role') in ('status','alert')
                      or n.a.get('aria-live') in ('polite','assertive'))

    def result(n):
        # An unrelated live count or a different button's success state is not evidence.
        if 'data-pds-result' in n.a:
            return 'linked' if status(ids.get(n.a['data-pds-result'])) else 'broken'
        refs = ' '.join(n.a.get(k,'') for k in ('aria-controls','aria-describedby'))
        if any(status(ids.get(key)) for key in refs.split()):
            return 'linked'
        if n.parent and any(status(s) and not s.has('data-feedback-status') and
                            not s.label() and not s.has('data-pds-toast') for s in n.parent.children):
            return 'nearby'
        return 'shared' if shared else 'absent'

    def suggest(n, number, reason, *, observe=True):
        if number not in effects or any(s['id']==effects[number]['id'] and s['at']==n.where() for s in suggestions):
            return
        row = effects[number]
        suggestion = dict(at=n.where(),id=row['id'],name=row['name'],reason=reason)
        if selected is not None:
            suggestion['status'] = availability(row, selected)
        suggestions.append(suggestion)
        if observe:
            check(n,'U17',row['id'],'')

    def check(n, code, key, reason, number=None):
        review.add(code,path,n.where(),[key,reason],lambda v:v[1],observe=True)
        if reason and number:
            suggest(n,number,reason,observe=False)

    shared = any(n.has('data-pds-toast') for n in nodes)
    for n in nodes:
        a, role = n.a, n.a.get('role')
        selection = a.get('data-pds-selection')
        if role=='tablist' or selection in ('tabs','segment'):
            number = 62 if selection=='segment' else 18
            ready = n.find('data-indicator') if selection else n.contains('data-indicator')
            if ready:
                detected.add(number)
            if number==18:
                check(n,'U17','tabs','' if ready else '标签切换未发现滑动指示条，请核对 18',18)
            elif not ready:
                # U35 already reports the missing plate in the geometry checks.
                suggest(n,62,'分段切换未发现选中底板，请核对 62',observe=False)
        if n.has('data-pds-sweep') or n.has('lk'):
            detected.add(47)
        if n.has('data-pds-copy'):
            detected.add(60)
        if role=='radiogroup' and not selection and (n.has('segment') or n.has('segmented')):
            suggest(n,62,'互斥选项若共用滑动底板，可复用分段控件')
        if n.tag=='details' and not n.has('pds-disclosure'):
            suggest(n,4,'核对原生折叠区是否需要连续展开与中途反向')
        if n.tag=='input' and a.get('type')=='checkbox' and role!='switch' and not n.ancestor('pds-checkbox'):
            suggest(n,53,'核对勾选反馈，保留原生输入与键盘操作')
        if n.tag not in ('button','a') and role not in ('button','menuitem','link') and not (
                n.tag=='input' and a.get('type') in ('submit','button','image')):
            continue
        if role in ('tab','option','radio') or n.has('data-pds-option') or n.ancestor('data-pds-selection'):
            continue
        controls += 1
        text = n.label().strip()
        label = text or a.get('aria-label') or a.get('title') or a.get('value','')
        signals = actions(label)
        if 'download' in a:
            signals.add('export')
        for key in ('data-action','data-pds-action','name'):
            if a.get(key):
                action = a[key].replace('_',' ').replace('-',' ')
                if action!='copy' or not re.search(r'图层|画板|对象|模板|\b(?:layers?|objects?|artboards?|templates?)\b',label,re.I):
                    signals.update(actions(action))
        if not label:
            signals.update(actions(a.get('id','').replace('_',' ')))
        # Only an unambiguous action label may suggest another component. Never
        # infer decorative motion, switch behaviour or a request from ordinary text.
        matches = terms.get(label.lower(),set())
        if not signals and len(matches)==1 and not n.has('aria-pressed'):
            number = next(iter(matches))
            if number not in detected and effects[number]['adoption']!='topic' and number not in (41,47):
                suggest(n,number,'核对操作是否适合「'+effects[number]['intents'][0]+'」，已有等效交互可略过')
        if n.has('pds-button--quiet') and text and not n.children and not n.has('aria-pressed'):
            detected.add(47)
        if signals & {'copy','export'}:
            copy = 'copy' in signals and 'export' not in signals
            wrap = n.ancestor('data-pds-feedback')
            own = copy and (n.has('data-pds-copy') or wrap and wrap.a['data-pds-feedback']=='copy-button')
            state = 'own' if own else result(n)
            if state=='shared':
                suggest(n,60 if copy else 9,'页面有共用提示，请实测此入口的结果反馈，已有等效反馈不叠加')
            missing = '复制操作未发现结果反馈，请核对 60 或 09' if copy else '导出入口未发现结果提示，请核对 09 或已有状态反馈'
            problem = 'data-pds-result 未指向有效的提示或状态区域' if state=='broken' else missing if state=='absent' else ''
            check(n,'U17',['copy' if copy else 'export',state],problem,60 if copy else 9)
        if 'wait' in signals or a.get('aria-busy')=='true':
            wait = n.ancestor('data-pds-feedback')
            if not (wait and wait.a['data-pds-feedback']=='loading-button' or
                    n.contains('progress') or n.has('aria-busy') or n.has('data-loading')):
                suggest(n,59,'有实际等待才显示加载并防止重复提交，即时完成时略过')
        if (text and signals & {'explain','link'} and not n.has('pds-button--quiet')
                and not n.has('pds-button') and not n.has('aria-pressed') and not n.ancestor('data-pds-title-list')
                and not (n.tag=='a' and (a.get('rel') in ('prev','next') or re.match(r'^[上下]一(?:篇|文章)',text)))):
            ready = n.contains('lk') or n.contains('data-pds-sweep') or n.ancestor('d-link')
            check(n,'U31','text-action','' if ready else '文字入口未发现 47 扫线，请核对悬停与键盘焦点反馈',47)
        if ('explain' in signals and n.tag=='button' and not (n.ancestor('data-pds-anchor')
                or a.get('aria-controls') or a.get('aria-haspopup') or n.has('aria-expanded'))):
            suggest(n,5,'短说明可在入口旁展开，已有行内说明则保留')
        if (not text and label and n.find('svg') is not None and not any(
                k in a for k in ('title','aria-describedby','aria-pressed','data-search-clear','data-overlay-close'))
                and not n.ancestor('data-pds-lightbox') and not n.ancestor('data-pds-anchor')
                and not re.match(r'关闭|取消|[上下]一|清空|close\b|next\b|previous\b',label,re.I)):
            suggest(n,6,'纯图标操作若含义不直观，可在悬停和键盘聚焦时解释')

    return dict(file=path.relative_to(review.root).as_posix(),controls=controls,
                detected=sorted(detected),suggestions=suggestions)
