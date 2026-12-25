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
    from pds_local import boundary, creating, inside, local_file, marked, write
    from pds_links import Site
    from pds_review import audit
    from project import project_root, project_entries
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

def inventory():
    if not LOCAL:
        from export import ensure_current
        ensure_current()
    release = read(DIST/'release.json')
    system, catalog = read(DIST/'system.json'), read(DIST/'catalog.json')
    if not release['version'] == system['version'] == catalog['version']:
        raise Failure('version-mismatch','目录、参数和固定包版本不同，请核对当前副本。')
    return release, system, catalog, read(DIST/'portable.json')

def selected(text):
    return list(dict.fromkeys(x.strip() for x in text.split(',') if x.strip()))

def find(ident):
    release, system, catalog, portable = inventory()
    entry = next((x for x in catalog['cases']+system['foundations'] if x['id'] == ident), None)
    if entry is None:
        raise Failure('unknown-material', '未知材料：'+ident)
    status = 'portable' if ident in portable else 'foundation'
    return entry, status, portable.get(ident), release

def signature(entry, base):
    factory = entry['factory'].split('.')[-1]
    return factory, str(inspect.signature(getattr(module(base/'pds_markup.py'), factory)))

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
    if not phrase.isascii(): return phrase in text
    return bool(re.search(r'(?<![a-z0-9])'+re.escape(normalized(phrase))+r'(?![a-z0-9])', normalized(text)))

def search_groups(query):
    return [[part] if re.fullmatch(r'effect \d{1,2}',part) else part.split()
            for part in re.split(r'\s+(?:and|or|with)\s+|\s*[,，、&+]\s*',query) if part]

def search_score(item, word):
    """Rank the catalog's task phrases before descriptive text. Same levels in the browser."""
    code = re.fullmatch(r'(?:effect[-_ ]?|#)?(\d{1,2})', word)
    if code:
        return 120 if item.get('number') == int(code[1]) else 0
    titles = [item['id'],item['name'].lower(),item.get('english','').lower(),
              item.get('portable',{}).get('factory','').lower()]
    intents = item.get('intents',[])
    scopes = item.get('scenes',[]) + list(item.get('applications',{}))
    if word in titles: return 110
    if word in intents[:1]: return 100
    if word in intents or word in scopes: return 95
    if word.isascii() and any(normalized(word)==normalized(t) for t in intents): return 94
    if any(contains(t,word) for t in titles): return 85
    if any(contains(t,word) for t in intents): return 80
    if contains(item.get('request',item.get('boundary',''))+' '+' '.join(item.get('keywords',[])), word): return 60
    # Accept a short task inside a longer question, without matching an arbitrary shared bigram.
    if len(word) >= 4:
        return max((10+len(t) for t in titles[1:2]+intents if len(t)>=2 and contains(word,t)),default=0)
    return 0


def search(query, limit):
    release, system, catalog, portable = inventory()
    query = query.strip().lower()
    groups = search_groups(query)
    results = []
    for item in catalog['cases']+system['foundations']:
        scores = [[search_score(item, word) for word in words] for words in groups]
        rank = max((sum(group) for group in scores if all(group)),default=0)
        if groups and not rank: continue
        ident = item['id']
        result = {'id':ident, 'name':item['name'], 'status':'portable' if ident in portable else 'foundation',
                  'purpose':item.get('request',item.get('boundary',''))}
        if item.get('intents'):
            result['scenario'] = item['intents'][0]
            if item.get('scenes'): result['scenes'] = item['scenes']
            if item.get('applications'): result['examples'] = list(item['applications'])
        results.append((rank,result))
    results.sort(key=lambda pair: (-pair[0], pair[1]['id']))
    return {'version':release['version'], 'totalMatches':len(results), 'results':[item for _,item in results[:limit]]}


def task_materials(query, items):
    """Match several operations in a sentence using the same registry as search."""
    q = query.lower().strip()
    explicit = set(re.findall(r'(?<![a-z0-9-])[a-z][a-z0-9-]*(?![a-z0-9-])', q))
    numbers = {int(n) for n in re.findall(r'(?:effect[-_ ]?|#)(\d{1,2})(?!\d)', q)}
    if re.fullmatch(r'\d{1,2}', q):
        numbers.add(int(q))
    # Generic nouns (“侧边栏”, “搜索框”) identify foundations, not a request
    # for an additional drawer or autocomplete motion.
    basics = {word for item in items if 'number' not in item for word in item.get('intents',[])}
    ranked = []
    for item in items:
        ident = item['id']
        phrases = [item['name'], item.get('english',''), *item.get('intents',[])]
        matches = [t.lower() for t in phrases if len(t)>=2 and contains(q,t.lower())]
        if 'number' in item:
            matches = [t for t in matches if t not in basics or t == item['name'].lower() or ident=='effect-52' and t in ('switch','toggle switch')]
        if ident in explicit or item.get('number') in numbers:
            score = 200
        elif matches:
            # A long action is more specific than a word like “链接” or “切换”.
            score = 100 + max(len(t) for t in matches)
            if item['name'].lower() in matches: score += 2
            if 'number' not in item: score += 2
            if item.get('adoption')=='topic' and item['name'].lower() not in matches:
                if '专题' not in q and all(not t.isascii() and any(b in t for b in basics) for t in matches):
                    continue
                score -= 20
        else:
            continue
        ranked.append((score, item))
    if not ranked and q and not numbers:
        for item in items:
            score = search_score(item, q)
            if score>=80:
                ranked.append((score, item))
    return [item for _,item in sorted(ranked, key=lambda pair: -pair[0])]


def brief(query, known_rules=None):
    release, system, catalog, portable = inventory()
    guide = inside(LIBRARY, LIBRARY/'AGENTS.md').read_text(encoding='utf-8')
    core = marked(guide,'rules')[1].strip()
    rule_id = hashlib.sha256(core.encode('utf-8')).hexdigest()[:16]
    result = {'mode':'project-copy' if LOCAL else 'library', 'version':release['version'], 'rulesId':rule_id}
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
    items = task_materials(query, system['foundations']+catalog['cases'])
    materials = []
    params = {k:values[k] for k in ('canvas','paper','ink','accent','button-height','radius-control',
                                    'selection-inset','radius-surface','radius-nested')}
    for item in items[:5]:
        ident = item['id']
        material = {'id':ident, 'name':item['name']}
        if LOCAL:
            material['selected'] = ident in config['materials']
        if ident in portable:
            material.update(use=item['request'],entry=portable[ident]['factory'],
                            scope={'default-candidate':'常用','conditional':'按场景','topic':'专题专用'}[item['adoption']])
        else:
            material.update(use=item['boundary'], entry=item['implementation'])
            if item.get('verification'):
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
        if ident=='field':
            material['example']='render field --props \'{"label":"搜索资料","ident":"search"}\''
        if ident=='page-layouts':
            params.update({k:values[k] for k in ('rail','rail-cap','rail-min','rail-max','work-min','gutter','measure')})
            material['example'] = item['example']
        if ident=='button':
            params['button-press-offset'] = values['button-press-offset']
            params.update({k:str(system['motion'][k])+'ms' for k in ('press','feedback')})
        materials.append(material)
    result.update(parameters=params,materials=materials)
    if re.search(r'\bdark[ -](?:mode|theme)\b|深色(?:模式|主题)|暗色(?:模式|主题)',query,re.I):
        result['unavailableTheme']='No built-in dark theme. 当前预设只有陶土和中性灰，均为浅色。'
    requested = set(re.findall(r'effect-\d{2}\b',query.lower(),re.ASCII))
    missing = sorted(requested-set(portable))
    if missing:
        result['unavailable'] = missing
        result['warningMaterial'] = '当前副本没有这些动效，请按需另行取用。' if LOCAL else '库中没有这些动效编号。'
    context = query+' '+' '.join(m['name'] for m in materials if m['id'] in portable)
    relevant = []
    for r in system['rules']:
        score = sum(len(t) for t in r['terms'] if contains(context,t))
        if r['id'].lower() in query.lower(): score+=100
        if score: relevant.append((score,r))
    relevant.sort(key=lambda pair:-pair[0])
    result['review'] = {r['id']:r['rule']+' '+r['check'] for _,r in relevant[:3]}
    case_id = re.fullmatch(r'U\d+', query.strip(), re.I)
    feedback = system.get('feedback',{})
    if case_id:
        key = case_id[0].upper()
        reference = inside(SOURCE, SOURCE/'经验与纠错.md').read_text(encoding='utf-8')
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
    elif LOCAL and not materials:
        result['next']='本项目未匹配到材料。先换具体操作词，确实缺少时另行取用，不能回链或自造替代。'
    elif not materials and result['review']:
        result['next']='以上是相关判断与复查要点。需要具体实现时，按操作名称或编号再查。'
    elif not materials:
        result['next']='本次没有匹配到材料。请换成具体操作词或编号，缺少的实现须明确说明。'
    elif LOCAL:
        if any(not m['selected'] for m in materials):
            result['next']='只使用本地副本。selected 为 false 的材料须先在本项目配置中启用并 build。'
        else:
            result['next']='用 describe ID --example 查看单项参数，render 可生成已选搜索框和动效。'
    else:
        result['next']='按用途选用，不必全部采用。describe ID --example 查看参数，init 将选定材料复制到独立项目。'
    if len(items)>5 or len(relevant)>3:
        result['more']='已列最相关项。用单一操作或具体编号再次查询可缩小范围。'
    if not case_id and query.strip():
        selected_ids={m['id'] for m in materials}
        matched=[(key,info['problem']) for key,info in feedback.items()
                 if selected_ids.intersection(info['targets']) or query.upper() in info['rule'].split(', ')]
        if matched:
            result['cases']=dict(matched[-3:])
    return result



def usage(portable):
    # Only the selected family is returned; the signature and registry stay authoritative.
    hints={
      'choice.css':'items含label/value；tabs和accordion另含可信content HTML；accordion可含open/disabled。保留原生表单值、reset和实例退出。',
      'overlay.css':'label/content/trigger对应真实业务；sheet另需background。确认以pds:action.respondWith连接真实结果；local仅限定预览，业务默认视口。',
      'anchored.css':'菜单items含唯一value/label及可选disabled；popover的content为可信HTML，tooltip为纯文字；动作以pds:action.respondWith连接，保留长按释放保护。',
      'actions.css':'命令items含value/label及keywords/shortcut；灯箱items含src/thumb/alt/caption；toast以show(message,{duration})显示真实结果；命令和悬浮动作以pds:action.respondWith连接。',
      'list-gestures.css':'items含唯一value/label与可信content；排序回传真实顺序。删除以pds:action.respondWith连接实际结果，Signal用于取消，保留恢复路径。',
      'media-gestures.css':'双击点赞传content/value/liked；图像对比的before/after含src/alt，value为0至100。以pds事件回传真实值，不重写手势。',
      'refresh.css':'content为可信业务HTML；pds:action.respondWith连接实际刷新结果，Signal用于退出取消，等待期间保持下拉位置。',
      'scroll.css':'滚屏items含唯一value/label/content；滚动正文content为可信HTML，滚动揭示items为HTML字符串，视差items为卡片HTML并可选background；粘底actions含value/label/primary。height为120至2400的px数。',
      'continuous.css':'rows为纯文字行，durations为每行秒数；实际宽度决定循环周期，不重写时间线。',
      'carousel.css':'items含唯一value/label/content；以真实内容尺寸建立吸附点和边界，不固定假步距。',
      'infinite.css':'pds:action(load-more)返回{items,cursor,done}；value非空且唯一，content按文本写入，富内容用已构造的node。cursor为字符串、done为布尔值，Signal取消迟到结果。',
      'surfaces.css':'按签名传可信content或三层layers；active为布尔值，gradient_text的text为纯文字。保留原材质和运动配方。',
      'pointer.css':'content为可信HTML，按钮label为纯文字；已有指针几何及进入/退出机制直接复用。',
      'reveals.css':'before/after/front/back为可信HTML；图片使用真实src和纯文字alt/caption。保留双面、焦点与退出关系。',
      'cursor.css':'使用正式容器和原指针控制器，不另写移动脚本或变更颜色；系统指针效果须在实际环境确认。',
      'results.css':'骨架屏content默认纯文本，富内容用setNode；load/submit以pds:action.respondWith连接实际结果；copy_button的text为实际纯文字。',
      'forms.css':'使用真实输入与name/value；自动补全items含唯一value/label及可选disabled，异步query通过Signal取消，区分查询文字与选中值；强度只呈现项目给定0至4等级和描述，通知为实际数量。',
      'steps.css':'items为真实步骤，保留首末步边界及明确完成状态；异步切换以pds:action.respondWith连接，不自动假称业务完成。',
      'compositions.css':'items含可信content和可选height；默认自然高度，illustration仅供参考图示，不用于真实项目占位。',
      'timing.css':'items按签名传内容；easing_compare的项含easing/label/content，stagger可含content/opacity；保留既有时间参数和pds:activate动作。',
      'shared-object.css':'src/alt/content对应同一真实对象；setOpen保持对象身份及正文状态，直接复用连续开合。',
      'text-effects.css':'text和lines为纯文字；链接items含label/href；保留完整字素、原生导航和既有节奏。'
    }
    # More specific actions override their overlay dependency.
    names=list(portable.get('css',[]));primary=next((n for n in names if n!='overlay.css' and n in hints),next((n for n in names if n in hints),None))
    return 'JSON键直接对应signature；普通文字自动转义，HTML内容仅传可信业务模板。'+hints.get(primary,'按签名提供真实内容与状态，保留既有结构、运动和生命周期。')

def describe(ident, example=False):
    entry, status, portable, release = find(ident)
    entry = entry.copy()
    sample = entry.pop('example', None)
    data = {'id':ident, 'status':status, 'version':release['version'], 'contract':entry}
    if sample and example:
        data['example'] = sample
    if ident=='field':
        field = module(SOURCE/'pds_markup.py').search_field
        data.update(signature='search_field'+str(inspect.signature(field)),
                    props='只传业务文案和属性。监听 input 更新结果，清空和 Esc 由控件处理。')
        if example:
            data['example'] = field('搜索资料',ident='search')
    if portable:
        if entry.get('portable') == portable:
            entry.pop('portable')
        factory, args = signature(portable, SOURCE)
        data.update(portable=portable, signature=factory+args,
                    props=usage(portable))
        if example:
            data['example'] = module(SOURCE/'foundation_examples.py').portable_examples()[ident]
    return data

def resolve_project(path):
    root = boundary(path)
    if LOCAL and root != LIBRARY:
        raise Failure('other-project', '项目内入口只操作当前项目。')
    config_path = root/'design/project.json'
    scope = project_root(config_path)
    config = read(config_path)
    base = local_file(scope, config_path.parent, config['baseline']['path'])
    inside(base, base/'release.json')
    release = read(base/'release.json')
    if config['baseline']['version'] != release['version']:
        raise Failure('version-mismatch', '项目声明与固定包版本不符。')
    return root, config_path, config, base, release

def inspect_project(path):
    root, config_path, config, base, release = resolve_project(path)
    theme = config.get('theme')
    if theme is None:
        theme = read(inside(base,base/'system.json'))['project'].get('theme')
    return {'project':str(root), 'config':str(config_path), 'projectId':config['id'],
            'scope':'.pds[data-pds-project="'+config['id']+'"]', 'baseline':str(base),
            'version':release['version'],
            'theme':theme, 'materials':config['materials'], 'tokens':config['tokens'], 'assets':config['assets'],
            'entry':{'css':'design/index.css','js':'design/index.js',
                     'visual':'design/reference.html' if (config_path.parent/'reference.html').is_file() else None}}

def install_entries(root):
    # Two independent host entry points, one project-local CLI. No path to this library.
    paths = {}
    for host in ('.agents', '.workbuddy'):
        name = Path(host)/'skills/personal-frontend'
        for relative in ('SKILL.md', 'scripts/pds.py', 'agents/openai.yaml'):
            src = inside(LIBRARY, LIBRARY/name/relative)
            paths[name/relative] = src.read_text(encoding='utf-8')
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


def init_project(args):
    target = boundary(args.destination)
    if target.exists():
        raise Failure('target-exists','目标已存在；未覆盖。已有项目先inspect或connect。')
    ids = selected(args.materials)
    if 'page-layouts' not in ids:
        ids.append('page-layouts')
    release, _, _, _ = inventory()
    if not re.fullmatch(r'[a-z][a-z0-9-]*', args.id):
        raise Failure('invalid-project-id','项目id使用小写字母、数字和连字符。')
    tokens = json_object(args.tokens, '--tokens') if args.tokens is not None else {}
    # The existing exporter/compiler validate their own sources and configuration.
    with creating(target) as staging:
        run = subprocess.run([sys.executable,'-B',str(SOURCE/'export.py'),str(staging/'system'),
                              '--materials',','.join(ids)], capture_output=True,text=True)
        if run.returncode:
            raise Failure('export-failed',run.stderr.strip() or run.stdout.strip())
        design = staging/'design'; design.mkdir()
        config = read(SOURCE/'templates/project.json')
        config.update(id=args.id, density=args.density, materials=ids,
                      tokens=tokens)
        if args.theme is not None:
            config['theme']=args.theme
        config['baseline']={'path':'../system','version':release['version']}
        (design/'project.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        module(SOURCE/'project.py').build(design/'project.json')
        template = (SOURCE/'templates/DESIGN.md').read_text(encoding='utf-8')
        write(staging, staging/'DESIGN.md', template.format(id=args.id, purpose=args.purpose, version=release['version']))
        guide = inside(LIBRARY, LIBRARY/'AGENTS.md').read_text(encoding='utf-8')
        common = marked(guide,'library',tail=True)[0]
        marked(common,'rules')
        write(staging, staging/'AGENTS.md', common.rstrip()+'\n')
        install_entries(staging)
    return inspect_project(target)

def html_pages(root, base):
    for directory, dirs, files in os.walk(root):
        folder = Path(directory)
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in
                   {'node_modules', '归档', 'tmp', '__pycache__'} and folder/d != base
                   and not (folder/d/'design/project.json').is_file()]
        yield from (folder/name for name in sorted(files) if name.lower().endswith(('.html','.htm')))


def check_project(path, full=False, *, profile='project', entries=(), web_root=None):
    root, config_path, config, base, release = resolve_project(path)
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
    site = Site(project_root(config_path), profile=profile, web_root=public,
                protected=(base, js, css, config_path.parent/'reference.html'))
    candidates = ([local_file(root, root, n) for n in entries] if host else html_pages(root, base))
    pages = []
    for page in dict.fromkeys(candidates):
        if page.suffix.lower() not in {'.html','.htm'}:
            raise Failure('invalid-entry','--entry 只接受 HTML 入口。')
        doc = site.inspect(page)
        label = page.relative_to(root).as_posix()
        if css not in doc.styles or js not in site.scripts(page) or config['id'] not in doc.scopes:
            if not host:
                raise Failure('missing-project-entry', label+' 未共同使用项目CSS/JS或项目作用域。')
            site.deferred.add('构建并在浏览器确认 '+label+' 挂载 '+config['id']+'，且已加载项目 CSS 和 JS。')
        pages.append(label)
    site.inspect(config_path.parent/'index.css')
    site.inspect(config_path.parent/'index.js')
    site.finish()
    business=[p for p in pages if p!='design/reference.html']
    review=audit(site,[root/page for page in pages],base,entry['system'],config,full=full)
    browser=[key for key in review['ran']
             if 'checkGeometry' in entry['system'].get('feedback',{}).get(key,{}).get('via',[])]
    if review['mode']=='full':
        remaining='在两主题下实测适用项，停稳后运行 PersonalDesign.checkGeometry()。'
    elif browser:
        remaining='只复测受影响处。停稳后运行 PersonalDesign.checkGeometry(document, '+json.dumps(browser)+')。'
    elif review['ran']:
        remaining='只核对本轮受影响处，无需全页几何检查。'
    else:
        remaining='案例输入无变化，无需重复回归。'
    if review['warnings']:
        remaining+='警告不阻断，按编号查 brief。'
    if review['manual']:
        remaining+='按 manual 复核实际交互或画面。'
    if site.deferred:
        remaining+=' 另核对 deferred 中的构建和运行时依赖。'
    return {'ok':True,'level':'static-only','version':release['version'],
            'profile':profile,'deferred':sorted(site.deferred),
            'status':'warning' if review['warnings'] else 'review' if review['manual'] or site.deferred else 'ok',
            **review,
            'pages':pages,'businessPages':business,
            'portableMaterials':[ident for ident in config['materials'] if ident in entry['portable']],
            'remaining':remaining}

def render(args):
    _, config_path, config, base, _ = resolve_project(args.project)
    entry = module(SOURCE/'project.py').project_entries(config_path)
    portable = entry['portable']
    if args.material not in config['materials'] or (args.material != 'field' and args.material not in portable):
        raise Failure('not-adopted', '该材料未被本项目固定采用：'+args.material)
    factory = 'search_field' if args.material=='field' else portable[args.material]['factory'].split('.')[-1]
    props = json_object(args.props, '--props')
    factory_root = SOURCE if base == (SOURCE/'dist').resolve() else base
    return getattr(module(factory_root/'pds_markup.py'), factory)(**props)

def main():
    parser=Parser(description=__doc__)
    parser.add_argument('--compact',action='store_true',help='紧凑 JSON')
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('status')
    p=commands.add_parser('brief',help='按本次任务汇总现行规则、材料和复查重点');p.add_argument('query',nargs='?',default='')
    p.add_argument('--known-rules',help='已读的 rulesId，匹配时省略全局规则')
    p=commands.add_parser('search');p.add_argument('query',nargs='?',default='');p.add_argument('--limit',type=int,choices=range(1,21),default=8)
    p=commands.add_parser('describe');p.add_argument('material');p.add_argument('--example',action='store_true')
    if not LOCAL:
        p=commands.add_parser('connect');p.add_argument('project')
        p=commands.add_parser('init');p.add_argument('destination');p.add_argument('--id',required=True);p.add_argument('--materials',required=True);p.add_argument('--purpose',required=True);p.add_argument('--tokens',help='内联 JSON 对象或 JSON 文件路径');p.add_argument('--density',default='comfortable')
        p.add_argument('--theme',help='覆盖新项目的初始配色。默认值与可选标识见 brief 配色。')
    for name in ['inspect','build','preview','check','render']:
        p=commands.add_parser(name);p.add_argument('--project',required=not LOCAL and name!='check',default=str(LIBRARY))
        if name=='check':
            p.add_argument('--profile',choices=('project','host','offline'),default='project')
            p.add_argument('--entry',action='append',default=[],help='宿主 HTML 入口，相对项目根，可重复')
            p.add_argument('--web-root',help='宿主构建产物根目录，相对项目根')
            p.add_argument('--full',action='store_true',help='首次自动全查。仅在影响范围不明时明确重测全部适用项')
        if name=='render':p.add_argument('material');p.add_argument('--props',required=True,help='内联 JSON 对象或 JSON 文件路径')
    for sub in commands.choices.values():
        sub.add_argument('--compact',action='store_true',default=argparse.SUPPRESS,help='紧凑 JSON')
    args=parser.parse_args()
    try:
        if args.command=='status':
            release,system,catalog,portable=inventory()
            result={'mode':'project-copy' if LOCAL else 'library','library':str(LIBRARY),'version':release['version'],
                    'effects':len(catalog['cases']),'portableEffects':len(portable),
                    'foundations':len(system['foundations']),'entry':str(Path(__file__).resolve())}
            result['next']='brief "本次任务"'
        elif args.command=='brief':result=brief(args.query,args.known_rules)
        elif args.command=='search':result=search(args.query,args.limit)
        elif args.command=='describe':result=describe(args.material,args.example)
        elif args.command=='connect':result=connect(args.project)
        elif args.command=='init':result=init_project(args)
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
            _,config_path,_,_,_=resolve_project(args.project)
            result=module(SOURCE/'project.py').build(config_path,preview=args.command=='preview')
        emit(result,args.compact)
    except Failure as error:
        abort(error.code,error.message)
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as error:
        abort('invalid-input-or-dependency',str(error))

if __name__=='__main__':main()
