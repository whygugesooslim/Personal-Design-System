#!/usr/bin/env python3
# coding: utf-8
"""Thin local model entry. Catalog, factories, export and compilation stay authoritative."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import inspect
import json
import os
import re
import subprocess
import sys

if os.name == 'nt':
    os.environ['PYTHONUTF8'] = '1'
    if not sys.flags.utf8_mode:
        sys.exit(subprocess.call([sys.executable, '-X', 'utf8', *sys.argv]))

sys.dont_write_bytecode = True


def abort(code, message, status=1):
    print(json.dumps({'ok':False, 'error':code, 'message':message}, ensure_ascii=False,
                     separators=(',', ':')), file=sys.stderr)
    raise SystemExit(status)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        abort('invalid-argument', message, 2)


LIBRARY = Path(__file__).resolve().parents[4]
LOCAL = (LIBRARY/'design/project.json').is_file()
if LOCAL:
    config_file = LIBRARY/'design/project.json'
    try:
        if config_file.resolve() != config_file:
            raise ValueError('项目配置不能转向其他位置')
        config = json.loads(config_file.read_text(encoding='utf-8'))
        SOURCE = Path(os.path.abspath(config_file.parent/config['baseline']['path']))
        if not SOURCE.is_relative_to(LIBRARY) or SOURCE.resolve() != SOURCE:
            raise ValueError('固定包必须在当前项目内')
    except (OSError, ValueError, KeyError, TypeError) as error:
        abort('invalid-project', '项目配置无效：'+str(error))
else:
    SOURCE = LIBRARY/'个人设计系统'
DIST = SOURCE if LOCAL else SOURCE/'dist'
if SOURCE.is_symlink() or not SOURCE.is_dir():
    abort('missing-baseline','找不到项目自有材料目录。请检查项目副本。')
sys.path.insert(0, str(SOURCE))
try:
    from pds_local import boundary, creating, file_bytes, inside, local_file, marked, write
    from pds_links import Site
    from pds_review import audit
    from project import (LOCK, RUNTIME_FILES, baseline_root, compatibility, digest, project_mode, project_root, project_entries,
                         material_files, effect_names, read_lock, inline_entries)
    from pds_motion import EXCLUSION, actions, action_materials, availability, positive, count_intent, count_exclusions
except (ImportError, OSError) as error:
    abort('missing-baseline', '项目自有材料不完整：'+str(error))


class Failure(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(message)

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def json_object(value, option):
    message = f'{option} 接受内联 JSON 对象或包含 JSON 对象的文件路径。'
    try:
        data = json.loads(value) if value.lstrip().startswith(('{', '[')) else read(value)
    except (OSError, ValueError) as error:
        raise Failure('invalid-'+option[2:], f'{message} {error}') from error
    if not isinstance(data, dict):
        raise Failure('invalid-'+option[2:], message)
    return data

def emit(data, compact):
    options = {'separators': (',', ':')} if compact else {'indent': 2}
    print(json.dumps(data, ensure_ascii=False, **options))

def module(path):
    spec = importlib.util.spec_from_file_location('pds_local_'+path.stem, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

def inventory(*, writing=False, diagnostics=False):
    # Queries in the checkout see one current snapshot, even between editing and rebuilding.
    # Projects and offline kits have no build sources and always read their own fixed files.
    snapshot = {}
    pending = []
    if not LOCAL and inside(SOURCE,SOURCE/'build.py').is_file():
        if writing:
            from export import ensure_current
            ensure_current()
        else:
            from build import query_snapshot
            snapshot, pending = query_snapshot()
    def get(name):
        path = DIST/name
        return json.loads(snapshot[path]) if snapshot else read(path)
    record = get('release.json')
    release = dict(record) if diagnostics else {'version':record['version']}
    system, catalog = get('system.json'), get('catalog.json')
    if pending:
        release.update(stale=True,pending=pending[:4],rebuild='查询使用最新源码。取用前运行 python3 -B 工具/check_docs.py --rebuild。')
        system['_reference'] = snapshot[SOURCE/'经验与纠错.md']
    if not release['version'] == system['version'] == catalog['version']:
        raise Failure('version-mismatch','目录、参数和固定包版本不同，请核对当前副本。')
    return release, system, catalog, get('portable.json')

def selected(text):
    return list(dict.fromkeys(x.strip() for x in text.split(',') if x.strip()))

SCOPE = {'default-candidate':'常用','conditional':'按场景','topic':'专题专用'}

def renderer_names(item):
    if 'number' not in item:
        return []
    return item.get('names',[])


def aliases(system, cases):
    """Numeric IDs, public names and factory names all resolve against this copy."""
    table = {item['name']:item['id'] for item in system['foundations'] if not item.get('effect')}
    for item in system['foundations']:
        for control in item.get('controls',[]):
            if 'render' in control:
                for name in (control['render'],*control.get('aliases',())):
                    table[name]=item['id']
    for row in cases:
        number = row['number']
        for name in [row['name'], str(number), f'{number:02}', f'effect-{number}', *renderer_names(row)]:
            table[name] = row['id']
    return {key:ident for name,ident in table.items() for key in (name,name.replace('_','-'))}


def lookup_items(system, catalog):
    # A foundation may be the same native control as a numbered effect.
    return [f for f in system['foundations'] if not f.get('effect')] + catalog['cases']


def foundation_factory(item, name):
    name = item['id'] if name==item.get('name') else name.replace('-','_')
    control = next((c for c in item.get('controls',[]) if name==c.get('render') or name in c.get('aliases',())),None)
    if control:
        return control.get('factory',name), control
    if 'sampleProps' in item and name==item['id']:
        return name, {'props':item['sampleProps']}
    return None, {}


def effect_factory(spec, requested):
    name=requested.replace('-','_')
    for key,variant in spec.get('variants',{}).items():
        if name in (key,variant['factory'].rsplit('.',1)[-1]):
            return key,variant
    return effect_names(spec)[0],spec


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


def select_intent(query):
    return bool(re.search(r'\bselect[_-]control\b|下拉(?:框|栏|选择|单选|筛选|选项)|(?:单选|状态|进度|筛选)下拉|\b(?:(?:status|filter) dropdown|select (?:box|menu))\b|^\s*select\s*$',query,re.I))

def material_status(item):
    if LOCAL and 'number' not in item:
        css,js=material_files({},[item['id']])
        if any(not inside(DIST,DIST/name).is_file() for name in (*css,*js)):
            return 'indexed'
    return availability(item,config['materials'] if LOCAL else None)


def find(requested, snapshot=None):
    release, system, catalog, portable = snapshot or inventory()
    ident = aliases(system,catalog['cases']).get(requested,requested)
    entry = next((x for x in catalog['cases']+system['foundations'] if x['id'] == ident), None)
    if entry is None:
        for item in system['foundations']:
            for control in item.get('controls',[]):
                if 'render' not in control and requested.lower() in control['terms']:
                    return dict(item, name=control['terms'][0], boundary=control['use']), 'composition', None, release
        raise Failure('unknown-material','未知材料：'+ident)
    status = material_status(entry)
    return entry, status, portable.get(ident), release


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

def scenarios(query,catalog):
    """Page-sized requests inherit real examples and ordering, never mandatory dependencies."""
    picks = {}
    for name,profile in catalog.get('profiles',{}).items():
        if query==name or any(term!=name and contains(query,term.lower()) for term in profile['terms']):
            for number in profile['priority']:
                picks.setdefault(number,name)
    return picks


def workflow_goals(request, catalog, samples):
    """A task can span several pages. Its goals never feed material selection or init."""
    return {name:row['goal'] for name,row in catalog.get('workflows',{}).items()
            if not samples.isdisjoint(row.get('samples',()))
            or any(contains(request,term) for term in (name,*row['terms']))}

def excluded(query, items):
    """A default suggestion for a page must never reintroduce an excluded action."""
    omitted=' '.join(EXCLUSION.findall(query.lower())).strip()
    if not omitted:
        return set()
    keep=positive(query).lower()
    blocked=set(action_materials(omitted))-set(action_materials(keep))
    blocked.update(record_materials(omitted)-record_materials(keep))
    counts = count_exclusions(query.lower()) if count_intent(query)[1] else omitted
    for item in items:
        scope = counts if item.get('number')==41 else omitted
        terms=(item['id'],item['name'],item.get('english',''),*item['intents'])
        if 'number' not in item and any(contains(keep,t.lower()) for t in terms):
            blocked.discard(item['id'])
        elif any(contains(scope,t.lower()) for t in terms):
            blocked.add(item['id'])
    return blocked

def purpose(item, picks, implied):
    if item['id'] in implied:
        return implied[item['id']]
    example = picks.get(item['number'])
    use = item.get('applications',{}).get(example)
    return f'{example} · {use}' if use else item['intents'][0]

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


def search(query, limit):
    release, system, catalog, portable = inventory()
    blocked=excluded(query,catalog['cases'])
    if query.strip() and not positive(query):
        return {**release, 'totalMatches':0, 'results':[]}
    query = positive(query).lower()
    groups = search_groups(query)
    implied = action_materials(query)
    picks = scenarios(query,catalog)
    genres = {t.lower() for p in catalog['profiles'].values() for t in p['terms']} if picks else set()
    results = []
    for item in lookup_items(system,catalog):
        if item['id'] in blocked: continue
        controls=control_matches(item,query)
        scores = [[search_score(item, word, genres) for word in words] for words in groups]
        rank = max((sum(group) for group in scores if all(group)),default=0)
        if item['id'] in implied:
            rank = max(rank,99)
        if controls:
            rank=max(rank,105 if query in controls[0]['terms'] else 85)
        if item.get('number') in picks:
            rank = max(rank,75-list(picks).index(item['number']))
        if item.get('number')==41 and count_intent(query)==(True,False):
            continue
        if groups and not rank: continue
        ident = item['id']
        result = {'id':ident, 'name':item['name'], 'status':material_status(item),
                  'purpose':item.get('request', item.get('boundary') or item['intents'][0])}
        if controls:
            if 'render' in controls[0]:result['render']=controls[0]['render']
            if 'use' in controls[0]:result['purpose']=controls[0]['use']
        elif renderer_names(item):result['render']=renderer_names(item)[0]
        elif 'sampleProps' in item:result['render']=ident
        if ident=='effect-08':result['render']='select' if select_intent(query) else 'dropdown'
        if 'number' in item:
            result['scope'] = SCOPE[item['adoption']]
        if item.get('intents'):
            result['scenario'] = purpose(item,picks,implied) if 'number' in item else item['intents'][0]
            if controls:result['scenario']=controls[0]['terms'][0]
            if item.get('scenes'): result['scenes'] = item['scenes']
            if item.get('applications'): result['examples'] = list(item['applications'])
        results.append((rank,result))
    results.sort(key=lambda pair: (-pair[0], pair[1]['id']))
    return {**release, 'totalMatches':len(results), 'results':[item for _,item in results[:limit]]}


def record_materials(text):
    """Identify filtering and data order separately from manual drag reordering."""
    result=set()
    if re.search(r'(?<!下拉)筛选(?!下拉)|过滤|只看|\bfilter(?:s|ing)?\b|\bfor a selected \w+',text,re.I|re.ASCII):
        result.add('field')
    if re.search(r'(?<!拖动)(?<!拖拽)(?<!列表)排序(?!菜单|下拉)|[升降]序|从[高低大小]到[高低大小]|'
                 r'(?:排在|放)(?:最)?[前后上下]面|\bsort(?:ing)?\b|\b(?:newest|oldest|highest|lowest) first\b',text,re.I|re.ASCII):
        result.add('table')
    return result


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


def task_materials(query, items, picks=None, profiles=None, *, required=None):
    """Match several operations in a sentence using the same registry as search."""
    q = positive(query).lower()
    blocked = excluded(query,items)
    picks = picks or {}
    implied = action_materials(q)
    records = record_materials(q)
    # A page name alone is not an explicit request for an effect. Specific actions
    # still outrank page defaults, which are advice only and never affect init.
    defaults = []
    intent = q
    if profiles and picks:
        defaults.append('page-layouts')
        for name in dict.fromkeys(picks.values()):
            profile = profiles[name]
            defaults.append(profile['foundation'])
            for term in sorted(profile['terms'],key=len,reverse=True):
                if contains(intent,term.lower()):
                    intent = intent.replace(term.lower(),' ')
    # A compound control may contain the name of a different, simpler one.
    # Keep the full request for composition advice and explicit IDs.
    motion=re.sub(r'多选下拉(?:框)?|下拉多选|multi[ -]?select(?: dropdown)?',' ',intent)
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
        elif number==41 and count_intent(q)==(True,False):
            continue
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
        if required is not None and ident not in blocked and (
                named or operation or not explicit.isdisjoint(names)
                or matches and (not number or item['name'].lower() in matches
                                or any(term in matches for term in item.get('direct',())))):
            required.add(ident)
        ranked.append((score, item))
    if not ranked and q and not numbers and not count_intent(q)[0]:
        for item in items:
            score = search_score(item, q)
            if score>=80:
                ranked.append((score, item))
    ordered = []
    for score,item in sorted(ranked, key=lambda pair: -pair[0]):
        if item['id'] in blocked:
            continue
        # Page defaults only fill the first five slots. They never crowd out explicit controls.
        if profiles and picks and len(ordered)>=5 and score<100 and (
                item['id'] in defaults or item.get('number') in picks):
            continue
        ordered.append(item)
    return ordered


def fit_brief(data, overrides=()):
    """Prefer a small handoff, but never replace a decision with an opaque code.

    Measure a pretty-printed response including Windows line endings. A new agent
    needs the same meaning even when a query combines several different controls.
    """
    def fits():
        raw=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
        return len(raw.replace('\n','\r\n').encode('utf-8')) < 6*1024

    if fits():
        return data
    if data.pop('examples',None) and fits():
        return data
    data['more']='需要更多细节时按单项操作查 brief，按案例编号查修法，例如 brief U33 查看开关尺寸。'
    project=data.get('project')
    if project is not None:
        # The full inventory can be recovered via inspect. Keep project decisions first.
        project.pop('materials',None)
        if fits():
            return data
    for row in data['materials']:
        for field in ('check','example'):
            row.pop(field,None)
        if 'render' in row:
            row.pop('entry',None)
        if 'when' in row:
            row.pop('use',None)
    if fits():
        return data
    # Omit the full parameter table before omitting a material's name, use or verification.
    # Keep the effective project choices when they override the defaults in AGENTS.md.
    params = data.pop('parameters', {})
    if overrides:
        data['parameters'] = {k:params[k] for k in overrides}
    if fits():
        return data
    if project is not None:
        if not project.get('tokens') or len(json.dumps(project['tokens'],ensure_ascii=False).encode())>384:
            project.pop('tokens', None)
        if len(project['design'].encode('utf-8'))>384:
            project['design']='取用前先读本项目的 DESIGN.md，核对任务与例外。运行 inspect 查看项目配置。'
        if fits():
            return data
    for row in data['materials']:
        row.pop('entry',None)
        row.pop('themes',None)
    for page in data.get('pages',{}).values():
        page.pop('sample',None)
    if fits():
        return data
    # Remove whole lower-ranked suggestions. The remaining checks must be executable.
    for field in ('pages','cases','review'):
        entries=data.get(field,{})
        while len(entries)>1:
            entries.popitem()
            if fits():
                return data
    # A project's custom guidance may be larger than the budget by itself. Do not
    # truncate its text, drop a requested control or abbreviate its instructions.
    return data


def brief(query, known_rules=None):
    release, system, catalog, portable = inventory()
    guide = inside(LIBRARY, LIBRARY/'AGENTS.md').read_text(encoding='utf-8')
    core = marked(guide,'rules')[1].strip()
    rule_id = hashlib.sha256(core.encode('utf-8')).hexdigest()[:16]
    result = {'mode':'project-copy' if LOCAL else 'library', **release, 'rulesId':rule_id}
    if known_rules != rule_id:
        result['rules'] = [line for line in core.splitlines() if line.strip()]
    values = {k:v['value'] for k,v in system['tokens'].items()}
    if LOCAL:
        entry = project_entries(LIBRARY/'design/project.json')
        config = entry['config']
        values = entry['values']
        notes = inside(LIBRARY, LIBRARY/'DESIGN.md')
        if not notes.is_file():
            raise Failure('missing-design','缺少 DESIGN.md，请确认本项目的任务与例外。')
        content = re.sub(r'<!--.*?-->', '', notes.read_text(encoding='utf-8'), flags=re.S).strip()
        result['project'] = {'id':config['id'], 'density':config.get('density','comfortable'),
                             'materials':config['materials'], 'tokens':config.get('tokens',{}),
                             'design':content if len(content.encode())<=3072 else 'DESIGN.md 较长，须先核对其中的项目选择与例外。'}
        for ext in ('css','js'):
            built = inside(LIBRARY, LIBRARY/f'design/index.{ext}')
            if not built.is_file() or built.read_text(encoding='utf-8') != entry[ext]:
                result['warning']='参数来自当前项目配置，页面入口尚未同步。先运行 build，再用 check 核对。'
    result['theme'] = config.get('theme',system['project']['theme']) if LOCAL else system['project']['theme']
    if LOCAL and not query.strip():
        query = re.sub(r'^#.*\n?', '', content).strip()
    request = positive(query).lower()
    picks = scenarios(request,catalog)
    goals = workflow_goals(request,catalog,set(picks.values()))
    if goals:
        result['workflows'] = goals
    implied = action_materials(query)
    profiles = catalog.get('profiles',{})
    if picks:
        names = list(dict.fromkeys(picks.values()))
        result['scenarios'] = names
        pages = result['pages'] = {name:{'layout':profiles[name]['layout']} for name in names}
        # Source previews are deliberately absent from offline kits and project copies.
        if not LOCAL and (SOURCE/'source/site-navigation.json').is_file():
            samples = read(inside(SOURCE,SOURCE/'source/site-navigation.json'))['samples']
            for name,page in pages.items():
                folder = samples[name].get('folder')
                path = ('整页样板/'+folder if folder else '动效演示台-v1')+'/index.html'
                if inside(LIBRARY,LIBRARY/path).is_file():
                    page['sample'] = path
    required = set()
    items = task_materials(query, lookup_items(system,catalog),picks,profiles,required=required)
    # Only lower-ranked suggestions count toward the cutoff for a large explicit request.
    limit_materials = max(8,len(required))
    records = record_materials(request)
    notes=business_work(request)
    if notes:
        result['business']=notes
    layout_index = next((i for i,item in enumerate(items[:limit_materials]) if item['id']=='page-layouts'),None)
    # A layout plus other operations needs the same concise brief as a named page.
    # Keep the full sidebar example for focused layout queries and describe --example.
    page_task = layout_index is not None and (bool(picks) or len(items) > 1)
    materials = []
    params = {k:values[k] for k,token in system['tokens'].items() if token.get('common')}
    for item in items[:limit_materials]:
        ident = item['id']
        material = {'id':ident, 'name':item['name']}
        if LOCAL:
            material['selected'] = ident in config['materials']
        if 'number' in item:
            material.update(use=item.get('boundary',item['intents'][0]),when=purpose(item,picks,implied),
                            scope=SCOPE[item['adoption']],status=material_status(item))
            if ident in portable:
                material.update(entry=portable[ident]['factory'],render=renderer_names(item)[0])
                if ident=='effect-08':
                    if select_intent(positive(query)):
                        material.update(entry='pds_markup.select_control',render='select')
                    material['example']='单选 render select --props \'{"label":"进度","options":["未发放","已收回"]}\'，动作菜单 render dropdown'
            elif ident=='effect-47' and LOCAL and 'button' in config['materials']:
                material['alternative']='文字入口已有基础实现，可用 render button 的 quiet 样式。'
        else:
            material.update(use=item['boundary'], entry=item['implementation'])
            if material_status(item)=='indexed':
                material['status']='indexed'
            if item.get('verification') and not page_task:
                material['check']=item['verification']
        if ident=='semantic-tokens':
            material['themes'] = {k:t['label'] for k,t in system['themes'].items()}
            params.update(primary=values['primary'],soft=values['soft'],muted=values['muted'])
        if ident in {'semantic-tokens','selection','effect-62'}:
            params.update({k:values[k] for k in ('stage','control-track','muted')})
        if ident in {'semantic-tokens','switch','effect-52'}:
            params.update({k:values[k] for k in ('switch-width','switch-height','switch-inset','switch-off')})
        if ident in {'semantic-tokens','table','field'}:
            params.update({k:values[k] for k in ('hover','soft','checked','search-line')})
        if ident=='page-layouts':
            params.update({k:values[k] for k in ('rail','rail-cap','rail-min','rail-max','work-min','gutter','measure')})
            if not page_task:
                material['example'] = item['example']
        if ident=='button':
            params['button-press-offset'] = values['button-press-offset']
            params.update({k:str(system['motion'][k])+'ms' for k in ('press','feedback')})
        controls=control_matches(item,positive(query).lower())
        if ident=='table' and ident in records:
            material['use']='表格可启用 data-pds-table，管理排序方向、焦点与可见行勾选。业务提供数据、排序比较、批量处理和导出动作。'
        if ident=='field' and ident in records and not controls:
            controls=[dict(item['controls'][0],use='按文字筛选用搜索框，按枚举值筛选用单选下拉或复选框组。')]
        if not controls and 'sampleProps' in item:
            controls=[{'render':ident,'props':item['sampleProps']}]
        if not controls and ident=='field' and query.strip()=='field':
            controls=item['controls'][:1]
        base_material=material
        for control in controls:
            material=base_material.copy()
            if len(controls)>1 or 'render' not in control:
                material['operation']=control['terms'][0]
            if 'use' in control or control.get('render',ident)!=ident:
                material.pop('check',None)
            if 'use' in control:
                material['use']=control['use']
            if 'render' in control:
                render=control['render']
                props=json.dumps(control['props'],ensure_ascii=False,separators=(',',':'))
                material.update(render=render,entry='pds_markup.'+control.get('factory',render),
                                example="render "+render+" --props '"+props+"'")
            else:
                material.pop('example',None)
                material.pop('entry',None)
                material['status']='composition'
            materials.append(material)
        if not controls:
            materials.append(material)
    result.update(parameters=params,materials=materials)
    if goals and not LOCAL:
        selected={m['id'] for m in materials}
        examples=['example '+key for name in goals
                  for action,key in catalog['workflows'][name].get('examples',{}).items() if action in selected]
        if examples:
            result['examples']=examples
    instant = count_intent(query)[0]
    if instant:
        hint = '数字滚动（41）只用于汇总统计。' if any(m['id']=='effect-41' for m in materials) else ''
        result['instant']=hint+'搜索、筛选和勾选计数与结果同步更新。'
    if re.search(r'\bdark[ -](?:mode|theme)\b|(?:深色|暗色|暗黑)(?:模式|主题)',request):
        result['unavailableTheme']='No built-in dark theme. 当前预设只有陶土和中性灰，均为浅色。'
    requested = set(re.findall(r'effect-\d{2}\b',positive(query).lower(),re.ASCII))
    unknown = requested - {item['id'] for item in catalog['cases']}
    indexed = [m['id'] for m in materials if m.get('status')=='indexed']
    missing = (requested - set(portable)) | set(indexed)
    if missing:
        result['unavailable'] = sorted(missing)
        if unknown:
            result['warningMaterial'] = '目录查不到这些编号，请核对名称或编号。' + '、'.join(sorted(unknown))
        elif LOCAL:
            result['warningMaterial'] = '当前副本只有目录信息，尚未复制实现。'
    context = query+' '+' '.join(m['name'] for m in materials if m['id'] in portable)
    relevant = []
    for r in system['rules']:
        score = sum(len(t) for t in r['terms'] if contains(context,t))
        if r['id'].lower() in query.lower() or page_task and r['id']=='G02': score+=100
        if score: relevant.append((score,r))
    relevant.sort(key=lambda pair:-pair[0])
    limit = 2 if page_task else 3
    # The global rules and material rows already carry the policy for compound tasks.
    result['review'] = {r['id']:r['check'] if (len(materials)>=3 or page_task and r['id']=='G02') and r['id'].lower() not in query.lower()
                        else r['rule']+' '+r['check'] for _,r in relevant[:limit]}
    case_id = re.fullmatch(r'U\d+', query.strip(), re.I)
    feedback = system.get('feedback',{})
    if case_id:
        key = case_id[0].upper()
        reference = system.get('_reference') or inside(SOURCE, SOURCE/'经验与纠错.md').read_text(encoding='utf-8')
        hit = re.search(r'^#{3,4} '+key+r' .*?(?=^#{2,4} |\Z)', reference, re.M|re.S)
        if not hit:
            raise Failure('unknown-case','未找到反馈编号：'+query)
        result['feedback'] = hit[0].strip()
        if key in feedback:
            info=feedback[key]
            result['checks']=info['via']
            result['review']={r['id']:r['rule'] for r in system['rules'] if r['id'] in info['rule'].split(', ')}
            result['targets']=info['targets']
    elif not query.strip():
        result['next']='brief 后附本次操作或已有编号可查看适用材料与复查要点。'
    elif not materials and instant:
        result['next']='更新列表时读出实际条数，连续操作后核对显示值。'
    elif LOCAL and not materials:
        result['next']='本项目未匹配到材料。先换具体操作词，确实缺少时另行取用，不能回链或自造替代。'
    elif not materials and (goals or result['review']):
        result['next']='以上是相关判断与复查要点。需要具体实现时，按操作名称或编号再查。'
    elif not materials:
        result['next']='本次没有匹配到材料。请换成具体操作词或编号，缺少的实现须明确说明。'
    elif LOCAL:
        if indexed:
            result['next']=f'indexed 表示缺少实现。按需在同版基准库运行 add 项目目录 --materials {indexed[0]}，多项用逗号分隔。'
        elif any(not m['selected'] and m.get('status')!='available' for m in materials):
            result['next']='未启用的材料（selected 为 false）要先加入 design/project.json 的 materials，再运行 build。'
        else:
            result['next']='用 render 生成已启用或基础包自带的组件。'
    else:
        result['next']='按用途选择材料，用 init 将所选实现复制到新项目。'
    example=next((m.get('render',m['id']) for m in materials if m.get('status') not in ('composition','indexed')),None)
    if example:
        result['next']+=f'例如用 describe {example} --example 查用法。'
    if any(m.get('status')=='composition' for m in materials):
        result['next']='标记为 composition 的需求没有单独的生成命令，按 use 所述组合已有控件。'+result['next']
    if len(items)>limit_materials or len(relevant)>limit:
        result['more']='已列最相关项。用单一操作或具体编号再次查询可缩小范围。'
    checks = ['U38'] if instant else []
    def action_case(ident):
        # Prefer the most specific case, then the most recent one at the same specificity.
        keys = [k for k in reversed(feedback) if ident in feedback[k]['targets']]
        if keys:
            checks.append(min(keys,key=lambda k:len(feedback[k]['targets'])))
    request = positive(query)
    specific = [key for key, info in feedback.items()
                if any(contains(request, term) for term in info.get('terms',[]))]
    if page_task and picks:
        # Only actions ahead of the layout were requested explicitly. A default
        # field or selection control does not imply a dynamic mounting issue.
        checks.append('U24')
        for action in items[:layout_index]:
            if 'number' in action:
                action_case(action['id'])
        checks.extend(specific)
        checks.extend(key for name in names for key in profiles[name]['checks'])
    elif not case_id and query.strip():
        selected_ids={m['id'] for m in materials}
        # Give each explicit action one relevant case before general layout matches.
        for material in materials:
            if material['id'] in implied:
                action_case(material['id'])
        checks.extend(specific)
        matched=[key for key,info in feedback.items()
                 if (not info.get('terms') and selected_ids.intersection(info['targets'])) or query.upper() in info['rule'].split(', ')]
        checks.extend(matched[-3:])
    if checks:
        result['cases'] = {key:feedback[key]['problem'] for key in list(dict.fromkeys(checks))[:3]
                           if key in feedback}
    overrides = [k for k in ('ui-body','button-height','rail','rail-cap')
                 if LOCAL and k in params and values[k] != system['tokens'][k]['value']]
    return fit_brief(result, overrides)


def describe(requested, example=False, snapshot=None):
    row, status, portable, release = find(requested,snapshot)
    entry = row.copy()
    sample = entry.pop('example',None)
    for key in ('portable','sampleProps','props','controls','layout','marker','direct'):
        entry.pop(key,None)
    data = {'id':row['id'], 'status':status, **release, 'contract':entry}
    if status=='composition':
        data['contract']={k:entry[k] for k in ('name','boundary')}
        return data
    if status=='indexed':
        data['next']='仅有目录信息。在同版基准库运行 add 项目目录 --materials '+row['id']+' 后本地生成。'
        return data
    if portable:
        render,spec=effect_factory(portable,requested)
        factory=spec['factory'].rsplit('.',1)[-1]
        props=spec.get('props',row['props'])
        data['portable']={k:v for k,v in portable.items() if k!='variants'}
        if 'states' in portable:entry.pop('states',None)
        if spec is not portable:
            data['portable'].update(factory=spec['factory'],contract=spec['contract'])
        if 'variants' in portable:
            entry['renderers']=[effect_names(portable)[0],*portable['variants']]
    else:
        factory,control=foundation_factory(row,requested)
        render=control.get('render',requested)
        keys=list(dict.fromkeys(c['render'] for c in row.get('controls',[]) if 'render' in c))
        if keys:entry['renderers']=keys
        if not factory:
            if example and sample:data['example']=sample
            return data
        props=control['props']
        if 'use' in control:entry['boundary']=control['use']
        if render!=row['id']:
            entry.update(implementation='pds_markup.'+factory,intents=control['terms'])
            entry.pop('verification',None)
    fn=getattr(module(SOURCE/'pds_markup.py'),factory)
    data.update(render=render,signature=fn.__name__+str(inspect.signature(fn)),props=props)
    if example:
        data['example']=fn(**props)
    return data


def material_summary(requested, snapshot):
    """Compact discovery first. An unknown operation must not discard its neighbours."""
    release,system,catalog,_=snapshot
    rows=[]
    if not requested:
        for item in lookup_items(system,catalog):
            if item.get('adoption')=='topic':
                continue
            names=renderer_names(item) or list(dict.fromkeys(c['render'] for c in item.get('controls',[]) if 'render' in c))
            if not names and 'sampleProps' in item:
                names=[item['id']]
            rows.append(' '.join((item['id'],item['name'],','.join(names) or '—',item['intents'][0])))
        return {**release,'materials':rows,'next':'按名称或入口批量查 describe --summary，含专题。'}
    for name in requested:
        try:
            item=describe(name,snapshot=snapshot)
        except Failure as error:
            if error.code!='unknown-material':
                raise
            notes=business_work(name.lower())
            rows.append(dict(query=name,status='unknown',use=next(iter(notes.values()),'未收录')))
            continue
        contract=item['contract']
        row=dict(query=name,id=item['id'],name=contract['name'],status=item['status'],use=contract['boundary'])
        if LOCAL:
            row['selected']=item['id'] in config['materials']
        if 'render' in item:
            row['render']=item['render']
        elif item['status']=='indexed':
            row['next']=item['next']
        elif 'implementation' in contract:
            row['entry']=contract['implementation']
        rows.append(row)
    return {**release,'materials':rows}


def resolve_project(path, *, require_source=False):
    root = boundary(path)
    if LOCAL and root != LIBRARY:
        raise Failure('other-project', '项目内入口只操作当前项目。')
    config_path = root/'design/project.json'
    scope = project_root(config_path)
    config = read(config_path)
    base = baseline_root(scope,config_path.parent,config)
    if project_mode(config)=='runtime':
        if LOCAL:
            raise Failure('missing-baseline','轻量项目请使用外部取用源。')
        if require_source:
            from export import ensure_current
            ensure_current()
        record=read_lock(file_bytes(root,LOCK),'runtime')
        release={key:record[key] for key in ('version','revision')}
    else:
        release=read(inside(base,base/'release.json'))
    if config['baseline']['version'] != release['version']:
        raise Failure('version-mismatch', '项目声明与固定包版本不符。')
    return root, config_path, config, base, release

def inspect_project(path):
    root, config_path, config, base, release = resolve_project(path)
    theme = config.get('theme')
    mode=project_mode(config)
    if theme is None:
        theme = read(inside(base,base/'system.json'))['project'].get('theme')
    return {'project':str(root), 'config':str(config_path), 'projectId':config['id'],
            'scope':'.pds[data-pds-project="'+config['id']+'"]', 'baseline':str(base) if mode=='full' else None,
            'mode':mode,'version':release['version'],'revision':release.get('revision'),
            'theme':theme, 'materials':config['materials'], 'tokens':config['tokens'], 'assets':config['assets'],
            'entry':{'css':'design/index.css','js':'design/index.js',
                     'visual':'design/reference.html' if mode=='full' and (config_path.parent/'reference.html').is_file() else None}}

def install_entries(root):
    # Two independent host entry points, one project-local CLI. No path to this library.
    from export import entry_files
    paths={Path(name):data.decode() for name,data in entry_files().items()}
    missing = []
    for name, text in paths.items():
        path = inside(root, root/name)
        if not path.exists():
            missing.append((path, text))
        elif not path.is_file() or path.read_text(encoding='utf-8') != text:
            raise Failure('entry-exists', '已有不同的入口，未覆盖：'+str(path))
    for path, text in missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        write(root, path, text)
    return bool(missing)


def connect(path):
    root, _, _, base, release = resolve_project(path)
    if base != root/'system' or release != read(DIST/'release.json'):
        raise Failure('incompatible', '只补齐本版本项目内缺少的本地入口。')
    return {'project': str(root), 'mode': 'local-copy', 'changed': install_entries(root)}


def material_ids(value, system, catalog):
    options = aliases(system,catalog['cases'])
    return list(dict.fromkeys(options.get(i,i) for i in selected(value)))


def update_project(args):
    from export import migrate
    _,system,catalog,_=inventory(writing=True)
    if args.command=='upgrade':
        report=migrate(args.project,apply=args.apply,old_source=args.old_source)
        report['ok']=not report['conflicts']
        if args.apply and not report['ok']:
            print(json.dumps(report,ensure_ascii=False),file=sys.stderr)
            raise SystemExit(1)
        return report
    ids=material_ids(args.materials,system,catalog)
    if not ids:
        raise Failure('empty-materials','请指定材料编号或名称。')
    root,_,config,base,release=resolve_project(args.project)
    if project_mode(config)=='full' and base!=root/'system':
        raise Failure('incompatible','只维护使用项目内 system 的完整副本。')
    report=migrate(root,apply=True,**{args.command:ids})
    if report['conflicts']:
        raise Failure('conflict','存在同名文件或本地改动，未覆盖：'+'、'.join(report['conflicts']))
    return {'project':str(root),'version':release['version'],'changed':report['changed'],
            'added':report['added'],'removed':report['removed']}


def project_status(path):
    root,_,config,_,release=resolve_project(path)
    mode=project_mode(config)
    record=read_lock(file_bytes(root,LOCK),mode)
    state=compatibility(root/'design/project.json',record,release,read(DIST/'release.json'))
    result={'project':str(root),'mode':mode,'version':release['version'],'revision':release.get('revision'),
            'managed':bool(record),**state}
    changed=[]
    if record:
        for key,expected in record['files'].items():
            path=inside(root,root/key)
            if not path.is_file() or digest(path.read_bytes())!=expected:
                changed.append(key)
        result.update(lockFormat=record['format'],changedFiles=changed)
    if not release.get('revision'):
        result['notice']='旧副本缺少 revision，无法仅按版本号确定取用源。'
    legacy=mode=='runtime' and record['format']==1
    if legacy:
        result['notice']='旧轻量清单只认原构建。预演 upgrade 后用 --apply 写入兼容记录。'
    result['next']=('先核对受管文件的本地改动。' if changed else
                    'build --project 项目目录' if state['compatible'] and record and not legacy else
                    'upgrade 项目目录'+(' --from 可信旧取用源' if not state['sameSource'] and not record else ''))
    return result


def init_project(args):
    target = boundary(args.destination)
    runtime=args.mode=='runtime'
    if target.exists() and (not runtime or not target.is_dir() or inside(target,target/'design').exists()):
        raise Failure('target-exists','已有同名路径，未覆盖：'+str(target/'design' if runtime else target))
    release, system, catalog, portable = inventory(writing=True)
    picks = scenarios(positive(args.purpose).lower(),catalog)
    items=lookup_items(system,catalog)
    wanted=set()
    candidates = task_materials(args.purpose,items,picks,catalog.get('profiles'),required=wanted)
    implied = action_materials(args.purpose)
    # An explicit list is authoritative. Without one, only include unambiguous actions.
    if args.materials is None:
        omitted=excluded(args.purpose,items)
        ids=[key for key in ('button','field','selection') if key not in omitted]
        ids.extend(i['id'] for i in candidates if i['id'] in wanted and i['id'] not in ids)
    else:
        ids = material_ids(args.materials,system,catalog)
    if 'page-layouts' not in ids:
        ids.append('page-layouts')
    if not re.fullmatch(r'[a-z][a-z0-9-]*', args.id):
        raise Failure('invalid-project-id','项目id使用小写字母、数字和连字符。')
    tokens = json_object(args.tokens, '--tokens') if args.tokens is not None else {}
    from export import install
    config=read(SOURCE/'templates/project.json')
    config.update(id=args.id,density=args.density,materials=ids,tokens=tokens)
    if args.theme is not None:
        config['theme']=args.theme
    config['baseline']={'version':release['version'],**({'mode':'runtime'} if runtime else {'path':'../system'})}
    if runtime and target.exists():
        install(target,config)
    else:
        with creating(target) as staging:
            install(staging,config)
            if not runtime:
                template = (SOURCE/'templates/DESIGN.md').read_text(encoding='utf-8')
                write(staging, staging/'DESIGN.md', template.format(id=args.id, purpose=args.purpose, version=release['version']))
                guide = inside(LIBRARY, LIBRARY/'AGENTS.md').read_text(encoding='utf-8')
                common = marked(guide,'library',tail=True)[0]
                marked(common,'rules')
                write(staging, staging/'AGENTS.md', common.rstrip()+'\n')
    result = inspect_project(target)
    result['motion'] = [
        {'id':c['id'],'name':c['name'],'when':purpose(c,picks,implied),'scope':SCOPE[c['adoption']],
         'status':'portable' if c['id'] in ids else 'available' if c.get('builtin') else 'indexed'}
        for c in candidates if 'number' in c][:6]
    return result

def html_pages(root, base):
    for directory, dirs, files in os.walk(root):
        folder = Path(directory)
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in
                   {'node_modules', '归档', 'tmp', '__pycache__'} and folder/d != base
                   and not (folder/d/'design/project.json').is_file()]
        yield from (folder/name for name in sorted(files) if name.lower().endswith(('.html','.htm')))


def inline_page(path, name):
    root, config_path, config, _, _ = resolve_project(path, require_source=True)
    if project_mode(config) != 'runtime':
        raise Failure('invalid-mode', '单页内嵌请用轻量项目。')
    page = local_file(root,root,name)
    if page.suffix.lower() not in {'.html','.htm'} or page.is_dir():
        raise Failure('invalid-entry', '请指定项目内 HTML 相对路径。')
    entry = project_entries(config_path)
    parts = inline_entries(entry,config_path.parent,page)
    if re.search(r'</(?:script|style)\b',parts['script']+parts['style'],re.I):
        raise Failure('invalid-entry', '内嵌内容含结束标签，请核对项目配置。')
    return (f'<!doctype html>\n<html lang="zh-CN"><meta charset="utf-8">\n'
            f'<style>{parts["style"]}</style>\n<body class="pds" data-pds-project="{config["id"]}">\n'
            f'<script type="module">{parts["script"]}mount(document);\n</script></body></html>')


def check_project(path, full=False, *, profile='project', entries=(), web_root=None):
    root, config_path, config, base, release = resolve_project(path,require_source=True)
    entry = module(SOURCE/'project.py').project_entries(config_path)
    for name, kind in [('index.css', 'css'), ('index.js', 'js')]:
        generated = config_path.parent/name
        if not generated.is_file():
            raise Failure('missing-project-entry', '缺少 '+name+'，请执行 build。')
        if generated.read_text(encoding='utf-8') != entry[kind]:
            raise Failure('stale-project', name+' 与项目配置不同，请执行 build。')
    js, css = config_path.parent/'index.js', config_path.parent/'index.css'
    host = profile == 'host'
    if host and not entries:
        raise Failure('missing-entry','宿主模式要用 --entry 指定项目内的 HTML 入口。')
    if not host and (entries or web_root):
        raise Failure('invalid-profile','指定入口或网站根目录时请用 --profile host。')
    public = inside(root, root/(web_root or '.'))
    if not public.is_dir():
        raise Failure('invalid-web-root','网站根目录不存在。')
    runtime=project_mode(config)=='runtime'
    if runtime:
        record=read_lock(file_bytes(root,LOCK),'runtime')
        for key in RUNTIME_FILES:
            data=file_bytes(root,key)
            if data is None or record['files'].get(key)!=digest(data):
                raise Failure('stale-project','轻量交付文件缺失或已修改：'+key)
    site = Site(project_root(config_path), profile=profile, web_root=public,
                inline_entries=(lambda page:inline_entries(entry,config_path.parent,page)) if runtime else None,
                protected=(js,css) if runtime else (base,js,css,config_path.parent/'reference.html'))
    candidates = ([local_file(root, root, n) for n in entries] if host else html_pages(root, base))
    pages,unresolved = [], set()
    for page in dict.fromkeys(candidates):
        if page.suffix.lower() not in {'.html','.htm'}:
            raise Failure('invalid-entry','--entry 只接受 HTML 入口。')
        doc = site.inspect(page)
        label = page.relative_to(root).as_posix()
        styled = css in doc.styles or 'style' in doc.embedded
        scripted = js in site.scripts(page) or 'script' in doc.embedded
        if not styled or not scripted or config['id'] not in doc.scopes:
            if not host:
                hint = '轻量单页用 inline --project 项目目录 --entry '+label+' 生成内嵌入口。' if runtime else ''
                raise Failure('missing-project-entry', label+' 未共同使用项目CSS/JS或项目作用域。'+hint)
            unresolved.add(label)
        if profile=='offline':
            site.check_offline_page(page)
        pages.append(label)
    site.inspect(config_path.parent/'index.css')
    site.inspect(config_path.parent/'index.js')
    site.finish()
    business=[p for p in pages if p!='design/reference.html']
    review=audit(site,[root/page for page in pages],base,entry['system'],config,full=full)
    if not business:
        site.deferred.add('未发现业务页面。请核对交付入口，参考页只能展示材料。')
    for label in business:
        counts=review['staticCoverage'][label]
        if label in unresolved or not counts['controls']:
            detail=('未发现项目根' if not counts['roots'] else '项目根内未发现静态控件'
                    if not counts['controls'] else '打包后的 CSS 或 JS 无法逐项对应')
            site.deferred.add(f"{label} {detail}。在浏览器确认 {config['id']} 已挂载、样式生效且页面可用。")
    browser=[key for key in review['ran']
             if 'checkGeometry' in entry['system'].get('feedback',{}).get(key,{}).get('via',[])]
    if review['mode']=='full':
        remaining='首次在双主题下等布局停稳，运行 PersonalDesign.checkGeometry()。'
    elif browser:
        remaining='停稳后运行 PersonalDesign.checkGeometry(document, '+json.dumps(browser)+')。'
    elif review['pageReview']:
        remaining='在 pageReview 所列页面实测受影响的操作，停稳后运行 PersonalDesign.checkGeometry()。'
    elif review['ran']:
        remaining='复查受影响的操作。'
    else:
        remaining='静态输入未变。'
    if browser and review['pageReview']:
        remaining+='脚本或样式影响范围不明时，在 pageReview 所列页面检查全部适用项。'
    if browser or review['mode']=='full' or review['pageReview']:
        remaining+='未命中目标时先核对页面和触发状态。'
        if runtime:
            remaining+='在开发服务中显式导入同一取用源的 check-geometry.js，将入口导出的 PersonalDesign 传给 installGeometry。'
        elif inside(root,config_path.parent/'preview/check-geometry.js').is_file():
            remaining+='本机预览自动加载，其他地址可加 ?pds-check=1。自动化先确认 await PersonalDesign.checkReady 返回 true。'
        else:
            remaining+='本副本未含开发检查器，请在含 design/preview 的开发副本中复查。'
    if business and set(browser).intersection({'U24','U46','U50'}):
        remaining+='先在日常桌面看构图并完成任务。允许自然滚动，可用 PersonalDesign.measureView() 核对焦点与遮挡，见《材料采用》。'
    if set(browser).intersection({'U46','U49','U50','U51'}):
        remaining+='用真实数据核对布局和状态，几何结果的 warnings 仅供判断，保留有意设计。'
    if review['warnings']:
        remaining+=f"警告不阻断交付。可用 brief {review['warnings'][0]['id']} 查看首条警告的修法和复查步骤。"
    remaining+=review.get('remaining','')
    recommended=any(page['suggestions'] for page in review['motion'])
    if recommended:
        remaining+='按 motion 定位可补的反馈，已有等效交互可略过。'
    if site.deferred:
        remaining+='按 deferred 核对入口与运行时依赖。'
    needs_review=review['manual'] or recommended or site.deferred or browser or review['pageReview']
    return {'ok':True,'version':release['version'],
            'profile':profile,'deferred':sorted(site.deferred),
            'status':'warning' if review['warnings'] else 'review' if needs_review else 'ok',
            **review,
            'pages':pages,'businessPages':business,
            'portableMaterials':[ident for ident in config['materials'] if ident in entry['portable']],
            'remaining':remaining}

def render(args):
    _, config_path, config, base, _ = resolve_project(args.project,require_source=True)
    entry = module(SOURCE/'project.py').project_entries(config_path)
    portable = entry['portable']
    cases = read(inside(base,base/'catalog.json'))['cases']
    ident = aliases(entry['system'],cases).get(args.material,args.material)
    factory = None
    if ident in portable and (ident in config['materials'] or not any(material_files(portable,[ident]))):
        _,spec = effect_factory(portable[ident],args.material)
        factory = spec['factory'].rsplit('.',1)[-1]
    elif ident in config['materials']:
        item=next((f for f in entry['system']['foundations'] if f['id']==ident),{})
        factory,_=foundation_factory(item,args.material)
    if not factory:
        raise Failure('not-adopted', '该材料未被本项目固定采用：'+ident+'。请先取用所需实现。')
    props = json_object(args.props, '--props')
    cues = actions(str(props.get('trigger',props.get('label',''))))
    if factory=='popover':
        if 'label' in props:
            props.setdefault('trigger',props['label'])
        if 'explain' in cues:
            props.setdefault('quiet',True)
    if factory=='button' and cues & {'link','explain'}:
        props.setdefault('variant','quiet')
    factory_root = SOURCE if base == (SOURCE/'dist').resolve() else base
    build_markup = getattr(module(factory_root/'pds_markup.py'), factory)
    try:
        inspect.signature(build_markup).bind(**props)
    except TypeError as exc:
        raise Failure('invalid-props',str(exc)) from exc
    try:
        return build_markup(**props)
    except ValueError as exc:
        raise Failure('invalid-props',str(exc)) from exc

def main():
    parser=Parser(description=__doc__)
    parser.add_argument('--compact',action='store_true',help='紧凑 JSON')
    commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('status')
    p.add_argument('--project',help='核对项目与本取用源的构建标识')
    p=commands.add_parser('brief',help='按本次任务汇总现行规则、材料和复查重点');p.add_argument('query',nargs='?',default='')
    p.add_argument('--known-rules',help='已读的 rulesId，匹配时省略全局规则')
    p=commands.add_parser('search');p.add_argument('query',nargs='?',default='');p.add_argument('--limit',type=int,choices=range(1,21),default=8)
    p=commands.add_parser('describe');p.add_argument('material',nargs='*')
    detail=p.add_mutually_exclusive_group()
    detail.add_argument('--example',action='store_true')
    detail.add_argument('--summary',action='store_true',help='不指定材料时列常用与按场景目录，指定时逐项核对入口和缺口')
    if not LOCAL:
        p=commands.add_parser('example',help='查看组合范例，指定新目录时生成独立页面')
        p.add_argument('name',nargs='?')
        p.add_argument('destination',nargs='?')
        p=commands.add_parser('inline',help='输出轻量单页 HTML，按页面位置解析登记的素材，不改文件')
        p.add_argument('--project',required=True)
        p.add_argument('--entry',default='index.html',help='页面相对项目根的位置，默认 index.html')
        p=commands.add_parser('connect');p.add_argument('project')
        for name in ('add','remove'):
            p=commands.add_parser(name);p.add_argument('project')
            p.add_argument('--materials',required=True,help='用逗号分隔的材料编号或名称')
        p=commands.add_parser('upgrade',help='按本取用源预演升级，默认不写入')
        p.add_argument('project')
        p.add_argument('--from',dest='old_source',help='无清单时指定可信旧库根目录，将运行该库的 CLI 复建旧文件')
        p.add_argument('--apply',action='store_true',help='无冲突才写入')
        p=commands.add_parser('init');p.add_argument('destination');p.add_argument('--id',required=True);p.add_argument('--materials',help='指定取用清单，省略时按用途带入基础控件与明确的操作反馈');p.add_argument('--purpose',required=True);p.add_argument('--tokens',help='内联 JSON 对象或 JSON 文件路径');p.add_argument('--density',default='comfortable')
        p.add_argument('--mode',choices=('full','runtime'),default='full',help='完整独立副本或只有 design/ 的轻量交付')
        p.add_argument('--theme',help='覆盖新项目的初始配色。默认值与可选标识见 brief 配色。')
    for name in ['inspect','build','preview','check','render']:
        p=commands.add_parser(name);p.add_argument('--project',required=not LOCAL and name!='check',default=str(LIBRARY))
        if name=='check':
            p.add_argument('--profile',choices=('project','host','offline'),default='project')
            p.add_argument('--entry',action='append',default=[],help='宿主 HTML 入口，相对项目根，可重复')
            p.add_argument('--web-root',help='宿主构建产物根目录，相对项目根')
            p.add_argument('--full',action='store_true',help='影响范围不明时重跑全部适用的静态检查')
        if name=='render':
            p.add_argument('material')
            p.add_argument('--props',required=True,help='内联 JSON 对象或文件路径。内容槽默认转义，项目自有 HTML 模板才传 trusted_html=true。')
    for sub in commands.choices.values():
        sub.add_argument('--compact',action='store_true',default=argparse.SUPPRESS,help='紧凑 JSON')
    args=parser.parse_args()
    try:
        if args.command=='status' and args.project:
            result=project_status(args.project)
        elif args.command=='status':
            release,system,catalog,portable=inventory(diagnostics=True)
            result={'mode':'project-copy' if LOCAL else 'library','library':str(LIBRARY),**release,
                    'effects':len(catalog['cases']),'portableEffects':len(portable),
                    'foundations':len(system['foundations']),'entry':str(Path(__file__).resolve())}
            result['next']='brief "本次任务"'
        elif args.command=='brief':result=brief(args.query,args.known_rules)
        elif args.command=='search':result=search(args.query,args.limit)
        elif args.command=='describe':
            if not args.summary and not args.material:
                parser.error('describe 需要材料名称或 --summary')
            snapshot=inventory()
            if args.summary:
                result=material_summary(args.material,snapshot)
            else:
                rows=[describe(name,args.example,snapshot) for name in args.material]
                result=rows[0] if len(rows)==1 else rows
        elif args.command=='example':
            from examples import example
            result=example(args.name,args.destination)
        elif args.command=='inline':print(inline_page(args.project,args.entry));return
        elif args.command=='connect':result=connect(args.project)
        elif args.command=='init':result=init_project(args)
        elif args.command in ('upgrade','add','remove'):result=update_project(args)
        elif args.command=='inspect':result=inspect_project(args.project)
        elif args.command=='check':
            if not LOCAL and Path(args.project).resolve()==LIBRARY:
                if args.profile=='host' or args.entry or args.web_root:
                    raise Failure('invalid-profile','宿主模式只检查取用后的项目，请指定 --project。')
                checker=inside(LIBRARY,LIBRARY/'工具/check_docs.py')
                if checker.is_file():
                    sys.path.insert(0,str(checker.parent))
                    result=module(checker).check(full=args.full)
                else:
                    _,system,_,_=inventory()
                    result=audit(Site(LIBRARY),[],DIST,system,{},library=True,full=args.full)
            else:
                result=check_project(args.project,args.full,profile=args.profile,entries=args.entry,web_root=args.web_root)
        elif args.command=='render':print(render(args));return
        elif args.command in {'build', 'preview'}:
            _,config_path,_,_,_=resolve_project(args.project,require_source=True)
            result=module(SOURCE/'project.py').build(config_path,preview=args.command=='preview')
        emit(result,args.compact)
    except Failure as error:
        abort(error.code,error.message)
    except (OSError,ValueError) as error:
        abort('invalid-input-or-dependency',str(error))
    except (KeyError,TypeError,AttributeError) as error:
        # Only the location is public. Looking up source lines can emit loader warnings
        # on stderr for run_path callers, corrupting the single JSON diagnostic.
        tb=error.__traceback__
        while tb.tb_next is not None:
            tb=tb.tb_next
        code=tb.tb_frame.f_code
        abort('internal-error',f'{type(error).__name__} · {Path(code.co_filename).name}:{tb.tb_lineno} ({code.co_name})')

if __name__=='__main__':main()
