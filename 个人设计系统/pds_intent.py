"""Interpret task requests using the local catalog. No file access or installation."""
from dataclasses import dataclass
import re

from pds_motion import COUNT_CLAUSE, EXCLUSION, FLAGS, action_materials, actions, count_exclusions, count_intent, positive


def renderer_names(item):
    if 'number' not in item:
        return []
    return item.get('names',[])


def control_matches(item, query):
    """Prefer the specific operation, e.g. 多行输入框 over 输入框. Keep distinct requests."""
    if item['id']=='page-layouts':
        query=re.sub(r'(?:滚动|文章|阅读|环形)进度条|(?:reading|scroll|article) progress bar',' ',query)
    ranked=[]
    for control in item.get('controls',[]):
        hits=[term for term in control['terms'] if contains(query,term)]
        if hits:
            ranked.append((max(hits,key=len),control))
    matches=[]
    covered=[]
    for word,control in sorted(ranked,key=lambda hit:-len(hit[0])):
        if not any(word in other for other in covered):
            matches.append(control)
            covered.append(word)
    return matches


def requested_names(query):
    return {s.replace('-','_') for s in re.findall(r'(?<![a-z0-9_-])[a-z][a-z0-9_-]*(?![a-z0-9_-])',query.lower())}


def normalized(text):
    """Fold common English plurals without treating 'tab' as part of 'table'."""
    def singular(m):
        word = m[0]
        if word.endswith(('ches','shes','xes','sses')): return word[:-2]
        if word.endswith('ies'): return word[:-3]+'y'
        return word[:-1] if word.endswith('s') and not word.endswith(('ss','us','is')) else word
    return re.sub(r'[a-z]{3,}', singular, text.lower())


def contains(text, phrase):
    if not phrase: return False
    if phrase=='单选': return bool(re.search('(?<!下拉)单选(?!下拉)',text))
    if not phrase.isascii(): return phrase in text
    return bool(re.search(r'(?<![a-z0-9])'+re.escape(normalized(phrase))+r'(?![a-z0-9])', normalized(text)))


def search_groups(query):
    return [[part] if re.fullmatch(r'effect \d{1,2}',part) else part.split()
            for part in re.split(r'\s+(?:and|or|with)\s+|\s*[,，、&+]\s*',query) if part]


def page_names(query, profiles):
    # A short sample name like 刻度 needs a word boundary.
    parts = re.split(r'[\s，,。；;、]+', query)
    return [name for name,row in profiles.items() if name in parts or
            any(t!=name and contains(query,t.lower()) for t in row['terms'])]


def page_priority(names, profiles):
    picks = {}
    for name in names:
        for number in profiles[name]['priority']:
            picks.setdefault(number,name)
    return picks


def scenarios(query, catalog):
    """Legacy lookup by effect number."""
    profiles = catalog.get('profiles',{})
    return page_priority(page_names(query, profiles), profiles)


def search_score(item, word, genres=()):
    """Rank the catalog's task phrases before descriptive text. Same levels in the browser."""
    code = re.fullmatch(r'(?:effect[-_ ]?|#)?(\d{1,2})', word)
    if code:
        return 120 if item.get('number') == int(code[1]) else 0
    titles = [item['id'],item['name'].lower(),item.get('english','').lower(),
              *renderer_names(item), *(s.replace('_','-') for s in renderer_names(item))]
    intents = item.get('intents',[])
    scopes = item.get('scenes',[]) + list(item.get('applications',{}))
    if word in titles: return 110
    if word in intents[:1]: return 100
    if word in intents or word in scopes: return 95
    if word.isascii() and any(normalized(word)==normalized(t) for t in intents): return 94
    if any(contains(t,word) for t in titles): return 85
    if any(contains(t,word) for t in intents): return 80
    if contains(item.get('request',item.get('boundary',''))+' '+' '.join(item.get('keywords',[])), word): return 60
    # A specific action within a page request outranks the page's generic suggestions.
    if len(word) >= 4:
        return max((min(94,75+len(t)) if genres and t not in genres else 10+len(t)
                    for t in titles[1:2]+intents if len(t)>=2 and contains(word,t)),default=0)
    return 0


# These distinctions concern the requested task, not detection of mounted controls.
MANUAL = re.compile(
    r'(?:键盘|手动|手工|拖[拽动]|方向键|快捷键)[^，,。；;、\n]{0,10}?(?:调序|排序|重排|换位|顺序|上移|下移)'
    r'|调序|调整(?:展示|播放|出场)?顺序|移动列表项|上下移动(?:行|条目|项目|列表项)'
    r'|\breorder(?:ing)?\b|\b(?:manual(?:ly)?|keyboard) sort(?:ing)?\b', FLAGS)
MULTI = re.compile(r'多选下拉(?:框)?|下拉多选|multi[ -]?select(?: dropdown)?', FLAGS)


MENU_USES = {
    'select':'单选下拉保留原生值，选择后更新筛选或表单。',
    'dropdown':'操作菜单就近展开，行内命令作用于当前记录。',
}


def menu_uses(text):
    """One implementation serves two controls. Excluding one need not exclude the other."""
    text = MULTI.sub(' ', text)
    uses = set()
    if re.search(r'下拉(?:框|栏|选择|单选|筛选|选项)|(?:单选|状态|进度|筛选|原生)下拉'
                 r'|\bselect[_-]control\b|\b(?:(?:status|filter) dropdown|select (?:box|menu))\b'
                 r'|(?:^|[，,、])\s*select\s*(?:$|[，,、])',text,FLAGS):
        uses.add('select')
    if re.search(r'操作菜单|行内(?:更多操作|菜单)|下拉(?:菜单|选单)|排序菜单'
                 r'|\b(?:row actions?|actions? menu)\b|(?:^|[，,、])\s*dropdown\s*(?:$|[，,、])',text,FLAGS):
        uses.add('dropdown')
    return uses


def record_materials(text):
    """Identify filtering and data order separately from manual drag reordering."""
    result=set()
    text=MANUAL.sub(' ',text)
    if re.search(r'(?<!下拉)筛选(?!下拉)|过滤|只看|\bfilter(?:s|ing)?\b|\bfor a selected \w+',text,re.I|re.ASCII):
        result.add('field')
    if re.search(r'排序(?!菜单|下拉)|[升降]序|从[高低大小]到[高低大小]|'
                 r'(?:排在|放)(?:最)?[前后上下]面|\bsort(?:ing)?\b|\b(?:newest|oldest|highest|lowest) first\b',text,re.I|re.ASCII):
        result.add('table')
    return result


@dataclass
class Task:
    request: str
    omitted: list
    implied: dict
    records: set
    blocked: set
    pages: list
    picks: dict
    defaults: list
    menus: tuple
    readonly: bool
    static: bool
    no_directory: bool
    recovery: bool
    instant: bool


def task_text(query, actions=(), exclusions=()):
    """Keep explicit inputs readable and reusable in the new project's DESIGN.md."""
    def term(value):
        value = value.strip()
        return f'effect-{int(value):02}' if re.fullmatch(r'\d{1,2}',value) else value
    parts = [query, *map(term,actions), *('不要'+term(x) for x in exclusions)]
    return '，'.join(part for part in parts if part)


def operations(text):
    cues = action_materials(text)
    if MANUAL.search(text):
        cues['effect-55'] = '同一列表内用 Alt 加上下方向键移动当前项，换位后焦点跟随。'
    if re.search(r'批量(?:批准|提交|审核|通过)|(?<!下拉)(?:勾选|多选)(?=后|[、，,]|$)|\b(?:bulk|batch) approval\b', text, FLAGS):
        cues['effect-53'] = '按记录编号保留勾选，操作前核对所选范围。'
    return cues


def blocked_materials(items, omitted, counts, keep, original):
    """An excluded operation need not own all the materials it uses."""
    if not omitted:
        return set()
    blocked = set(operations(omitted)) | record_materials(omitted)
    if original != keep:
        blocked.update(operations(original))
    required = set(operations(keep)) | record_materials(keep)
    exclusions = {term.strip() for term in COUNT_CLAUSE.split(omitted)}
    for item in items:
        ident = item['id']
        scope = counts if item.get('number') == 41 else omitted
        names = (ident,item['name'].lower(),item.get('english','').lower(),*renderer_names(item))
        terms = (*names,*item['intents'])
        # A page keyword is not evidence that an excluded effect is still needed.
        direct = (*names,*item.get('direct',())) if 'number' in item else terms
        if any(name and name in exclusions and name in scope for name in names):
            blocked.add(ident)
        elif ident in required or any(contains(keep,t.lower()) for t in direct):
            blocked.discard(ident)
        elif any(contains(scope,t.lower()) for t in terms):
            blocked.add(ident)
    return blocked


def analyze(query, items, catalog, *, picks=None):
    """Resolve positive operations, exclusions and optional page references once."""
    request = positive(query).lower()
    omitted = list(dict.fromkeys(t.strip() for t in EXCLUSION.findall(query) if t.strip()))
    negative = '，'.join(omitted).lower()
    instant, summary = count_intent(query)
    counts = count_exclusions(query.lower()) if summary else negative
    # Remove a vetoed operation before combining dependencies of the remaining ones.
    original = request
    for clause in sorted(COUNT_CLAUSE.split(negative),key=len,reverse=True):
        term = clause.strip()
        if term and (operations(term) or record_materials(term)):
            pattern = r'\s*'.join(map(re.escape,term.split()))
            request = re.sub(r'\b'+pattern+r'\b' if term.isascii() else pattern,' ',request,flags=FLAGS)
    implied = operations(request)
    records = record_materials(request)
    blocked = blocked_materials(items, negative, counts, request, original)
    excluded_uses = menu_uses(negative)
    uses = menu_uses(request) - excluded_uses
    menus = tuple(key for key in MENU_USES if key in uses)
    if menus and 'effect-08' not in negative:
        blocked.discard('effect-08')
        implied['effect-08'] = ''.join(MENU_USES[key] for key in menus)
    elif excluded_uses:
        blocked.add('effect-08')

    readonly = bool(re.search(r'只读|仅供查阅|仅查看|\bread[ -]?only\b',request,FLAGS))
    static = bool(re.search(r'静态(?:图|照|展示|呈现)|(?:仅|只)(?:展示|显示)(?:图片|照片)|\bstatic (?:images?|photos?)\b',request,FLAGS))
    no_directory = bool(re.search(r'目录|\b(?:toc|table of contents)\b',negative,FLAGS) or '无目录' in request)
    if readonly:
        # Viewing past approvals is not a batch action. Choosing rows for export is.
        blocked.add('effect-55')
        if not re.search(r'勾选|多选|复选|全选|批量选择|选择多|effect-53\b|\b(?:checkbox|(?:select|check) (?:\w+ )?rows)\b',request,FLAGS):
            blocked.add('effect-53')
        if 'export' not in actions(request) and not re.search(r'等待|加载|effect-59\b|\b(?:loading(?:_button)?|wait)\b',request,FLAGS):
            blocked.add('effect-59')
    if (static or re.search(r'无(?:动效|动画)|(?:只|仅)参考(?:设计|风格|样式|(?=[，。；,;]|$))',request)
            or {'动效','动画','motion','animations'}.intersection(negative.split('，'))):
        blocked.update(item['id'] for item in items if 'number' in item)
    if '等待' in negative.split('，') or re.search(r'无等待|即时完成|立即完成|\bno wait\b',query,FLAGS):
        blocked.add('effect-59')
    if instant and not summary:
        blocked.add('effect-41')
    if 'table' in records and 'effect-55' not in implied and 'effect-55' not in request:
        blocked.add('effect-55')
    implied = {key:value for key,value in implied.items() if key not in blocked}
    records -= blocked
    recovery = (not readonly and 'effect-53' in implied
                and re.search(r'批量|勾选|多选|\b(?:bulk|batch|rows)\b',request,FLAGS)
                and re.search(r'重试|重发|重提|失败|\bretry\b|\bpartial failure\b',request,FLAGS)
                and not re.search(r'重试|重发|\bretry\b',negative,FLAGS))

    # Keep the layout even when its sample interactions no longer fit this task.
    profiles = catalog.get('profiles',{})
    pages = page_names(request,profiles)
    defaults = ['page-layouts'] if pages else []
    if not (static or no_directory):
        defaults.extend(profiles[name]['foundation'] for name in pages)
    if static or no_directory or readonly:
        picks = {}
    elif picks is None:
        picks = page_priority(pages,profiles)
    return Task(request, omitted, implied, records, blocked, pages, picks, defaults, menus,
                readonly, static, no_directory, bool(recovery), instant)


def workflow_goals(task, catalog):
    """Goals and worked examples are advice. They never supply installation inputs."""
    goals = {}
    # Recognising a workflow through an operation does not work in reverse.
    triggers = {'effect-55'}.intersection(task.implied)
    if task.recovery:
        triggers.add('effect-53')
    for name,row in catalog.get('workflows',{}).items():
        samples = row.get('samples',())
        if (set(task.pages).intersection(samples)
                or any(contains(task.request,term) for term in (name,*row['terms']))
                or triggers.intersection(row.get('examples',{}))):
            goals[name] = row['goal']
            if len(samples)==1 and samples[0] not in task.pages and not task.recovery:
                goals[name] += catalog['profiles'][samples[0]]['layout']
    return goals


def purpose(item, task):
    if item['id'] in task.implied:
        return task.implied[item['id']]
    example = task.picks.get(item['number'])
    use = item.get('applications',{}).get(example)
    return f'{example} · {use}' if use else item['intents'][0]


def business_work(text):
    """Business logic the closest controls cannot provide on their own."""
    notes={}
    if re.search(r'看板.{0,12}拖[动拽]|拖[动拽].{0,12}看板|\bkanban\b|跨列(?:移动|拖)',text):
        notes['看板']='55 只在同一列重排。跨列移动、权限与保存由业务实现。'
    if re.search(r'树形表格|树表|\btree[ -]?(?:grid|table)\b',text):
        notes['树形表格']='普通表格只处理平铺行。层级、展开和树形键盘导航由业务实现。'
    if '消息气泡' in text:
        notes['消息气泡']='短暂结果用 09，点击查看用 05。右上角定位与持久通知列表由业务实现。'
    return notes


def task_advice(task, required, feedback):
    notes = business_work(task.request)
    retest = {}
    if task.recovery:
        notes['批量提交'] = feedback['U52']['fix']
        retest['U52'] = feedback['U52']['check']
    if 'effect-55' in required:
        if re.search(r'撤销|撤回|\bundo\b', task.request, FLAGS):
            notes['撤销'] = "业务保存移动前的顺序和当前编号，撤销时调用 setOrder(previous, 'undo', value) 恢复并回焦。"
            retest['U46'] = '聚焦另一行，连续按 Alt 加上下箭头，核对移动和撤销后仍能看到同一项的焦点。'
        if 'effect-60' in required:
            notes['复制顺序'] = '顺序改变时同步更新预览和待复制文本，写入剪贴板后再确认成功。'
    return notes, retest


def operation_text(task, profiles):
    text = task.request
    for name in task.pages:
        for term in sorted(profiles[name]['terms'],key=len,reverse=True):
            if contains(text,term.lower()):
                text = text.replace(term.lower(),' ')
    return text.strip()


def recommend(task, items, profiles):
    """Rank direct requests, then optional matches. Only direct requests affect init."""
    q, picks = task.request, task.picks
    implied, records = task.implied, task.records
    required = set()
    # A page name alone is not an explicit request for an effect. Specific actions
    # still outrank page defaults, which are advice only and never affect init.
    defaults = task.defaults
    intent = operation_text(task,profiles)
    # A compound control may contain the name of a different, simpler one.
    # Keep the full request for composition advice and explicit IDs.
    motion=MULTI.sub(' ',intent)
    if motion!=intent:
        motion=re.sub(r'管理(?:系统|后台)|admin panel|management console',' ',motion)
    if 'effect-07' in implied:
        motion=re.sub(r'搜索命令(?:的弹窗)?|命令搜索(?:弹窗)?',' ',motion)
        intent=re.sub(r'搜索命令|命令搜索',' ',intent)
    explicit = requested_names(q)
    numbers = {int(n) for n in re.findall(r'(?:effect[-_ ]?|#)(\d{1,2})(?!\d)', q)}
    if re.fullmatch(r'\d{1,2}', q):
        numbers.add(int(q))
    # Generic nouns (“侧边栏”, “搜索框”) identify foundations, not a request
    # for an additional drawer or autocomplete motion.
    basics = {word for item in items if 'number' not in item for word in item.get('intents',[])}
    exact = any(intent in c['terms'] for item in items for c in item.get('controls',[]))
    exact_motion = any('number' in item and intent in item.get('intents',[]) for item in items)
    ranked = []
    for item in items:
        ident = item['id']
        number = item.get('number')
        phrases = [item['name'], item.get('english',''), *item.get('intents',[])]
        target=motion if number else intent
        matches = [t.lower() for t in phrases if len(t)>=2 and contains(target,t.lower())]
        if (exact or (exact_motion and item.get('controls'))) and intent not in matches:
            matches = []
        if 'number' in item:
            matches = [t for t in matches if t not in basics or t == item['name'].lower() or ident=='effect-52' and t in ('switch','toggle switch')]
        names=renderer_names(item)
        named=(ident.replace('-','_') in explicit or number in numbers
               or any('_' in key and key in explicit for key in names))
        operation=ident in implied or ident in records
        if q.replace('-','_') in names:
            score = 220
        elif named:
            score = 200
        elif operation:
            score = 150
        elif ident in defaults and not matches:
            score = 99-defaults.index(ident)
        elif number in picks and not matches:
            score = 95-list(picks).index(number)
        elif matches:
            # A long action is more specific than a word like “链接” or “切换”.
            score = 100 + max(len(t) for t in matches)
            if item['name'].lower() in matches: score += 2
            if 'number' not in item: score += 2
            if item.get('adoption')=='topic' and number not in picks and item['name'].lower() not in matches:
                score -= 20
        else:
            continue
        # init adopts the same operations as brief, without page suggestions or
        # loose keyword matches. Explicit identifiers and renderer names win.
        if ident not in task.blocked and (
                named or operation or not explicit.isdisjoint(names)
                or matches and (not number or item['name'].lower() in matches
                                or any(term in matches for term in item.get('direct',())))):
            required.add(ident)
        ranked.append((score, item))
    if not ranked and q and not numbers and not task.instant:
        for item in items:
            score = search_score(item, q)
            if score>=80:
                ranked.append((score, item))
    ordered = []
    for score,item in sorted(ranked, key=lambda pair: -pair[0]):
        if item['id'] in task.blocked:
            continue
        # With explicit controls, stop after the layout and relevant foundation.
        if profiles and score < 100 and item['id'] not in required and (
                item['id'] in defaults and len(ordered)>=5 or
                item.get('number') in picks and (required or len(ordered)>=4)):
            continue
        ordered.append(item)
    return ordered, required


def task_materials(query, items, picks=None, profiles=None, *, required=None):
    """Compatibility entry for consumers of the original list API."""
    task = analyze(query, items, {'profiles':profiles or {}}, picks=picks)
    ordered, direct = recommend(task, items, profiles)
    if required is not None:
        required.update(direct)
    return ordered


def review_cases(task, feedback, profiles, selected, required, retest):
    """A requested recovery path outranks incidental controls on the same page."""
    keys = list(retest)
    if task.instant:
        keys.append('U38')
    keys.extend(key for key,info in feedback.items() if key != 'U52'
                and any(contains(task.request,t) for t in info.get('terms',())))
    if task.pages:
        keys.append('U24')

    # Narrow targets generally beat incidental mentions of the same control.
    # Waiting by itself says nothing about a collision between an icon and a title.
    for ident in dict.fromkeys(selected):
        if not ident.startswith('effect-') or ident not in required:
            continue
        relevant = [key for key,info in reversed(feedback.items())
                    if not info.get('terms') and ident in info['targets']
                    and (key!='U43' or 'button' in selected)]
        if relevant:
            key = min(relevant,key=lambda k:len(feedback[k]['targets']))
            if key!='U17' or not keys:
                keys.append(key)
    if task.pages:
        keys.extend(key for name in task.pages for key in profiles[name]['checks']
                    if not (key=='U39' and task.no_directory or key=='U37' and 'effect-53' in task.blocked
                            or key=='U46' and 'effect-55' in task.blocked))
    else:
        keys.extend(k for k,v in feedback.items() if task.request.upper() in v['rule'].split(', '))
        if not keys and not task.records:
            keys.extend(k for k,v in reversed(feedback.items())
                        if not v.get('terms') and set(selected).intersection(v['targets'])
                        and not (k=='U43' and 'button' not in selected))
            keys = keys[:1]
    return {key:feedback[key]['problem'] for key in list(dict.fromkeys(keys))[:3] if key in feedback}
