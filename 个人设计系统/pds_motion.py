"""Shared, offline interpretation of business actions. No DOM or runtime dependency."""
from collections import defaultdict
import re

# Keep these patterns compatible with both Python and the gallery's RegExp.
# ASCII boundaries let English commands sit next to Chinese text in either engine.
FLAGS = re.I | re.ASCII
EXCLUSION = re.compile(r'(?:不要|不需要|无需|不用|禁止|不做|不支持|\b(?:without|no(?![ -]results?\b)|do not|exclude)\b)'
                       r'([^，。;；.\n]*?)(?=但|改为|而是|只要|保留|功能的|[,，] *(?=[\u4e00-\u9fff])'
                       r'|\b(?:but|instead|only|with|keep|include|add)\b|[，。;；.\n]|$)', FLAGS)
COUNT_CLAUSE = re.compile(r'[,，、。;；\n&+和与]|同时|并且|以及|但|(?:都|均|一律|全部)(?=不|禁止|无需)'
                          r'|\b(?:and|but|while|with)\b',FLAGS)
INSTANT_COUNT = re.compile(r'(?:搜索|筛选|检索|过滤|选中|已选|勾选|批量选择).*(?:数量|数目|计数|条数|结果数|个数|匹配数)'
                           r'|\b(?:search\w*|filter\w*|selected|checked)\b.*\bcounts?\b',FLAGS)
SUMMARY_COUNT = re.compile(r'汇总|统计数字|统计指标|关键指标|数字滚动|营收数字|数字增长|销售趋势'
                           r'|\b(?:kpi|count up|number counter|animated number|sales metrics|summary|totals?)\b',FLAGS)
ACTIONS = {
    'dropdown': (
        r'(?<!多选)下拉(?:框|栏|菜单|选单|选择|单选|箭头|筛选|选项)|(?:单选|状态|进度|排序|筛选)下拉|行内(?:状态|操作)菜单'
        r'|(?<!multi select )(?<!multi-select )(?<!multiselect )\b(?:dropdowns?|select (?:menu|box|chevron))\b|^\s*select\s*$',
        {'effect-08': '单选用 render select，操作菜单用 render dropdown。下拉菜单（08）靠近屏幕边缘时调整展开方向，箭头随开合原位转向，收起复位'}),
    'tabs': (
        r'标签页|同级选项卡|页签切换|\b(?:tabs|tab bar|tablist)\b',
        {'effect-18': '同级内容共用一条平移指示线，悬停不要逐项扫线'}),
    'explain': (
        r'统计口径|计算方式|指标定义|计费规则|指标说明|如何计算|\b(?:metric definitions?|billing rules?|how .{1,20} calculated)\b',
        {'effect-47': '说明入口悬停或聚焦时扫线', 'effect-05': '点击后就近解释'}),
    'link': (
        r'下一篇|上一篇|下一章|上一章|阅读原文|查看原文|了解更多|\b(?:next article|previous article|read more|learn more)\b',
        {'effect-47': '文字链接悬停或聚焦时扫线'}),
    'wait': (
        r'等待(?:提交|保存|上传|导出)|异步(?:提交|保存|导出)|(?:提交|保存|上传)中|(?:打开|导入)照片|防止重复提交'
        r'|提交加载|(?:后台|异步)(?:生成|导出)|导出[^，。；,]{0,16}(?:要等|需等|等待|防重复)|防重复点击'
        r'|导出\s*png\b|\b(?:export png|import photos|async submit|async export|asynchronous export|while saving'
        r'|export asynchronously|disable the export button|generate [^,.]{0,24} in the background)\b',
        {'effect-59': '有实际等待时锁定按钮，完成后恢复'}),
    'batch': (
        r'批量(?:选择|操作|勾选|分派|审批|调整|核对|处理|选中)|(?:勾选|多选)(?:多|几|若干|数)(?!少)'
        r'|记住我|\b(?:(?:bulk|batch) (?:actions?|select(?:ion)?|operations?)|remember me'
        r'|(?:select|check) (?:(?:all|several|multiple) )?rows)\b',
        {'effect-53': '复选框保留原生值。批量操作按记录标识保存勾选，操作前核对范围'}),
    'reading': (
        r'(?:阅读|滚动|文章)进度|\b(?:reading|scroll|article) progress\b',
        {'effect-45': '按正文滚动位置显示阅读进度，标明实际滚动容器'}),
    'reorder': (
        r'拖[拽动](?:看板|重排|排序)|看板.{0,8}拖[拽动]|\bdrag[ -]and[ -]drop(?: reorder(?:ing)?)?\b',
        {'effect-55': '同一列表内拖动或用键盘调整顺序'}),
    'billing': (
        r'(?:年付|按年).{0,6}(?:月付|按月)|(?:月付|按月).{0,6}(?:年付|按年)|\bmonthly (?:or|and|vs) (?:annual|yearly)\b',
        {'effect-62': '用分段控件切换互斥的计费周期，价格和选中值同步更新'}),
    'command': (
        r'(?:ctrl|cmd|⌘)\s*\+?\s*k\b|命令面板|搜索命令|\bcommand palette\b',
        {'effect-07': '保留可见的命令入口，快捷键与按钮打开同一面板'}),
    'message': (
        r'(?:点击|点开|展开|查看).{0,5}消息气泡|消息气泡.{0,5}(?:查看|展开|点开)',
        {'effect-05': '用触发器旁的浮层展示可点击查看的短消息'}),
    'notice': (
        r'轻提示|(?:收藏|提交|保存|操作)成功|完成(?:后)?提示|(?:打开|导入)照片'
        r'|\b(?:toast|snackbar|import photos)\b',
        {'effect-09': '操作完成后短暂提示结果，倒计时线随提示一起收起'}),
    'export': (
        r'导出|下载|另存为?|(?:存成|保存为?|存为|生成)\s*(?:一份)?\s*\.?(?:csv|xlsx?|pdf|png|zip|excel)(?![a-z])'
        r'|\b(?:download|export|save as|save .{1,32} as)\b',
        {'effect-09': '文件实际生成后反馈结果'}),
    'copy': (
        r'剪[贴切]板|复制(?!\s*(?:当前|选中)?(?:图层|对象|画板|副本|模板|一份|此页|文件夹))'
        r'|\b(?:clipboard|copy(?!\s+(?:(?:the|selected) )?(?:layers?|objects?|artboards?|templates?)\b))\b',
        {'effect-60': '写入剪贴板成功后确认，失败时允许重试'}),
}


def search_policy():
    # Embedded in the gallery only. Independent projects already have this module.
    return dict(exclusion=EXCLUSION.pattern, clause=COUNT_CLAUSE.pattern, instant=INSTANT_COUNT.pattern,
                summary=SUMMARY_COUNT.pattern,
                actions=[[pattern,list(effects)] for pattern,effects in ACTIONS.values()])


def positive(text):
    return EXCLUSION.sub(' ',text).strip()


def count_intent(text):
    """Only a separate statistical target can also use 41 in a live-count request."""
    instant = summary = False
    for clause in COUNT_CLAUSE.split(positive(text)):
        if INSTANT_COUNT.search(clause):
            instant = True
        elif SUMMARY_COUNT.search(clause):
            summary = True
    return instant, summary


def count_exclusions(text):
    """A local ‘不要数字滚动’ on a live count leaves a separate KPI untouched."""
    return ' '.join(term for clause in COUNT_CLAUSE.split(text)
                    if not INSTANT_COUNT.search(clause) for term in EXCLUSION.findall(clause))


def actions(text):
    return {key for key,(pattern,_) in ACTIONS.items() if re.search(pattern,text,FLAGS)}


def action_materials(text):
    request = positive(text)
    cues = actions(request)
    if '消息气泡' in request and 'message' not in cues:
        cues.add('notice')
    return {ident:reason for key,(_,effects) in ACTIONS.items() if key in cues
            for ident,reason in effects.items()}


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
        if selection=='segment':
            if n.find('data-indicator'):
                detected.add(62)
            else:
                suggest(n,62,'分段切换未发现选中底板，请核对分段控件（62）',observe=False)
        elif (role=='tablist' or selection=='tabs' or n.has('pds-tabs') and selection!='navigation') and a.get('aria-orientation')!='vertical':
            count=sum(child.has('data-indicator') for child in n.children)
            sweep=any(child.contains('data-pds-sweep') or child.contains('lk') for child in n.children
                      if child.tag in ('button','a') or child.a.get('role')=='tab')
            reason=('横向标签应共用一条滑动指示线，请核对标签页（18）' if count!=1 else
                    '标签页（18）已有共用指示线，请移除每个标签单独触发的下划线扫过（47）' if sweep else '')
            if count==1:
                detected.add(18)
            check(n,'U27','tabs',reason,18)
        if n.tag=='select' and 'multiple' not in a and a.get('size','1') in ('','0','1'):
            if n.has('pds-select') and n.parent and n.parent.has('pds-select-wrap'):
                if selected is not None and 'effect-08' not in selected:
                    check(n,'U28','select-menu','单选只有收起样式，取用下拉菜单（08）并挂载到表单控件',8)
                else:
                    detected.add(8)
            else:
                suggest(n,8,'单选用 render select 保留表单值，并接入下拉菜单（08）')
        if a.get('aria-haspopup')=='menu' and not n.ancestor('data-pds-anchor'):
            suggest(n,8,'检查菜单是否按触发器展开、贴边翻转并支持键盘关闭')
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
        if n.has('data-pds-copy'):
            signals.add('copy')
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
            if copy and not (wrap and wrap.a['data-pds-feedback']=='copy-button'):
                check(n,'U12','clipboard','')
            own = copy and (n.has('data-pds-copy') or wrap and wrap.a['data-pds-feedback']=='copy-button')
            state = 'own' if own else result(n)
            if state=='shared':
                suggest(n,60 if copy else 9,'页面有共用提示，请实测此入口的结果反馈，已有等效反馈不叠加')
            missing = '复制操作未发现结果反馈，请核对复制反馈（60）或轻提示（09）' if copy else '导出入口未发现结果提示，请核对轻提示（09）或已有状态反馈'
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
            check(n,'U31','text-action','' if ready else '文字入口未发现下划线扫过（47），请核对悬停与键盘焦点反馈',47)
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
