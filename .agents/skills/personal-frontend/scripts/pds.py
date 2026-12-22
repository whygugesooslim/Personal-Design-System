#!/usr/bin/env python3
# coding: utf-8
"""Thin local model entry. Catalog, factories, export and compilation stay authoritative."""
from pathlib import Path
import argparse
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
        sys.exit('项目配置无效：'+str(error))
else:
    SOURCE = LIBRARY/'个人设计系统'
DIST = SOURCE if LOCAL else SOURCE/'dist'
if SOURCE.is_symlink() or not SOURCE.is_dir():
    sys.exit('找不到项目自有材料目录。请检查项目副本。')
sys.path.insert(0, str(SOURCE))
from pds_local import boundary, creating, inside, local_file, write
from pds_links import Site
from project import project_root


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

def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))

def module(path):
    spec = importlib.util.spec_from_file_location('pds_local_'+path.stem, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

def inventory():
    release = read(DIST/'release.json')
    return release, read(DIST/'system.json'), read(DIST/'catalog.json'), read(DIST/'portable.json')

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
    if any(word in t for t in titles): return 85
    if any(word in t for t in intents): return 80
    if word in (item.get('request',item.get('boundary',''))+' '+' '.join(item.get('keywords',[]))).lower(): return 60
    # Accept a short task inside a longer question, without matching an arbitrary shared bigram.
    if len(word) >= 4:
        return max((10+len(t) for t in titles[1:2]+intents if len(t)>=2 and t in word),default=0)
    return 0


def search(query, limit):
    release, system, catalog, portable = inventory()
    query = query.strip().lower()
    words = [query] if re.fullmatch(r'effect \d{1,2}',query) else query.split()
    results = []
    for item in catalog['cases']+system['foundations']:
        scores = [search_score(item, word) for word in words]
        if not all(scores): continue
        ident = item['id']
        result = {'id':ident, 'name':item['name'], 'status':'portable' if ident in portable else 'foundation',
                  'purpose':item.get('request',item.get('boundary',''))}
        if item.get('intents'):
            result['scenario'] = item['intents'][0]
            result['scenes'] = item['scenes']
            if item['applications']: result['examples'] = list(item['applications'])
        results.append((sum(scores),result))
    results.sort(key=lambda pair: (-pair[0], pair[1]['id']))
    return {'version':release['version'], 'totalMatches':len(results), 'results':[item for _,item in results[:limit]]}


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
      'infinite.css':'pds:action(load-more)返回{items,cursor,done}；items的value为唯一非空字符串，cursor为字符串、done为布尔值，Signal取消迟到结果。',
      'surfaces.css':'按签名传可信content或三层layers；active为布尔值，gradient_text的text为纯文字。保留原材质和运动配方。',
      'pointer.css':'content为可信HTML，按钮label为纯文字；已有指针几何及进入/退出机制直接复用。',
      'reveals.css':'before/after/front/back为可信HTML；图片使用真实src和纯文字alt/caption。保留双面、焦点与退出关系。',
      'cursor.css':'使用正式容器和原指针控制器，不另写移动脚本或变更颜色；系统指针效果须在实际环境确认。',
      'results.css':'传真实value/content或text；load/submit以pds:action.respondWith连接实际结果；copy_button的text为实际纯文字。',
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
    data = {'id':ident, 'status':status, 'version':release['version'], 'contract':entry}
    if portable:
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
    return {'project':str(root), 'config':str(config_path), 'projectId':config['id'],
            'scope':'.pds[data-pds-project="'+config['id']+'"]', 'baseline':str(base),
            'version':release['version'],
            'materials':config['materials'], 'tokens':config['tokens'], 'assets':config['assets'],
            'entry':{'css':'design/index.css','js':'design/index.js',
                     'visual':'design/reference.html' if (config_path.parent/'reference.html').is_file() else None}}

def install_entries(root):
    # Two independent host entry points, one project-local CLI. No path to this library.
    paths = {}
    for host in ('.agents', '.workbuddy'):
        name = Path(host)/'skills/personal-frontend'
        for relative in ('scripts/pds.py', 'agents/openai.yaml'):
            src = inside(LIBRARY, LIBRARY/name/relative)
            paths[name/relative] = src.read_text(encoding='utf-8')
        paths[name/'SKILL.md'] = (SOURCE/'templates/SKILL.md').read_text(encoding='utf-8')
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
        config['baseline']={'path':'../system','version':release['version']}
        (design/'project.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        module(SOURCE/'project.py').build(design/'project.json')
        template = (SOURCE/'templates/DESIGN.md').read_text(encoding='utf-8')
        write(staging, staging/'DESIGN.md', template.format(id=args.id, purpose=args.purpose, version=release['version']))
        write(staging, staging/'AGENTS.md',
              '先读 [DESIGN.md](DESIGN.md) 和 design/project.json。只用项目内的独立副本。\n'
              '按 baseline.path 查本地 AGENTS.fragment.md。操作说明见[本地工具](.agents/skills/personal-frontend/SKILL.md)。\n')
        install_entries(staging)
    return inspect_project(target)

def check_project(path):
    root, config_path, config, base, release = resolve_project(path)
    entry = module(SOURCE/'project.py').project_entries(config_path)
    for name, kind in [('index.css', 'css'), ('index.js', 'js')]:
        generated = config_path.parent/name
        if not generated.is_file():
            raise Failure('missing-project-entry', '缺少 '+name+'，请执行 build。')
        if generated.read_text(encoding='utf-8') != entry[kind]:
            raise Failure('stale-project', name+' 与项目配置不同，请执行 build。')
    site = Site(project_root(config_path))
    pages = []
    for directory, dirs, files in os.walk(root):
        folder = Path(directory)
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in
                   {'node_modules', '归档', 'tmp', '__pycache__'} and folder/d != base
                   and not (folder/d/'design/project.json').is_file()]
        for name in sorted(files):
            if not name.lower().endswith(('.html', '.htm')):
                continue
            page = folder/name
            doc = site.inspect(page)
            js = config_path.parent/'index.js'
            css = config_path.parent/'index.css'
            if css not in doc.styles or js not in site.scripts(page) or config['id'] not in doc.scopes:
                raise Failure('missing-project-entry',str(page.relative_to(root))+' 未共同使用项目CSS/JS或项目作用域。')
            pages.append(page.relative_to(root).as_posix())
    site.inspect(config_path.parent/'index.css')
    site.inspect(config_path.parent/'index.js')
    site.finish()
    business=[p for p in pages if p!='design/reference.html']
    return {'ok':True,'level':'static-only','version':release['version'],
            'pages':pages,'businessPages':business,
            'portableMaterials':[ident for ident in config['materials'] if ident in entry['portable']],
            'remaining':'按本次改动实际操作受影响的交互，并观察画面。'}

def render(args):
    _, config_path, config, base, _ = resolve_project(args.project)
    entry = module(SOURCE/'project.py').project_entries(config_path)
    portable = entry['portable']
    if args.material not in config['materials'] or args.material not in portable:
        raise Failure('not-adopted', '该动效未被本项目固定采用：'+args.material)
    factory = portable[args.material]['factory'].split('.')[-1]
    props = json_object(args.props, '--props')
    factory_root = SOURCE if base == (SOURCE/'dist').resolve() else base
    return getattr(module(factory_root/'pds_markup.py'), factory)(**props)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('status')
    p=commands.add_parser('search');p.add_argument('query',nargs='?',default='');p.add_argument('--limit',type=int,choices=range(1,21),default=8)
    p=commands.add_parser('describe');p.add_argument('material');p.add_argument('--example',action='store_true')
    if not LOCAL:
        p=commands.add_parser('connect');p.add_argument('project')
        p=commands.add_parser('init');p.add_argument('destination');p.add_argument('--id',required=True);p.add_argument('--materials',required=True);p.add_argument('--purpose',required=True);p.add_argument('--tokens',help='内联 JSON 对象或 JSON 文件路径');p.add_argument('--density',default='comfortable')
    for name in ['inspect','build','preview','check','render']:
        p=commands.add_parser(name);p.add_argument('--project',required=not LOCAL,default=str(LIBRARY))
        if name=='render':p.add_argument('material');p.add_argument('--props',required=True,help='内联 JSON 对象或 JSON 文件路径')
    args=parser.parse_args()
    try:
        if args.command=='status':
            release,system,catalog,portable=inventory()
            result={'mode':'project-copy' if LOCAL else 'library','library':str(LIBRARY),'version':release['version'],
                    'effects':len(catalog['cases']),'portableEffects':len(portable),
                    'foundations':len(system['foundations']),'entry':str(Path(__file__).resolve())}
        elif args.command=='search':result=search(args.query,args.limit)
        elif args.command=='describe':result=describe(args.material,args.example)
        elif args.command=='connect':result=connect(args.project)
        elif args.command=='init':result=init_project(args)
        elif args.command=='inspect':result=inspect_project(args.project)
        elif args.command=='check':result=check_project(args.project)
        elif args.command=='render':print(render(args));return
        elif args.command in {'build', 'preview'}:
            _,config_path,_,_,_=resolve_project(args.project)
            result=module(SOURCE/'project.py').build(config_path,preview=args.command=='preview')
        emit(result)
    except Failure as error:
        emit({'ok':False,'error':error.code,'message':error.message});sys.exit(1)
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as error:
        emit({'ok':False,'error':'invalid-input-or-dependency','message':str(error)});sys.exit(1)

if __name__=='__main__':main()
