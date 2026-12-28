#!/usr/bin/env python3
"""Use the checked local release for queries, installation and explicitly requested changes."""
import argparse
import inspect
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
if os.name == 'nt':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')

LIBRARY = Path(__file__).resolve().parents[4]
SOURCE = LIBRARY/'个人设计系统'
DIST = SOURCE/'dist'
sys.path.insert(0, str(SOURCE))


def abort(code, message, status=1):
    print(json.dumps(dict(ok=False, error=code, message=message), ensure_ascii=False), file=sys.stderr)
    raise SystemExit(status)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        abort('invalid-argument', message, 2)


def arguments():
    cli = Parser(description='在本地设计库查询材料。已有项目加 --project 指定项目根目录。')
    commands = cli.add_subparsers(dest='command', required=True)
    for name in ('status', 'inspect', 'init', 'build', 'upgrade', 'inline', 'check',
                 'render', 'example', 'brief', 'search', 'describe'):
        p = commands.add_parser(name, allow_abbrev=False)
        if name != 'init':
            p.add_argument('--project', type=Path, required=name in ('inspect','build','upgrade','inline'))
        if name == 'init':
            p.add_argument('destination', type=Path)
            p.add_argument('--id', required=True)
            p.add_argument('--materials', required=True, help='材料 ID、编号或别名，用逗号分隔')
            p.add_argument('--purpose', default='')
            p.add_argument('--theme')
            p.add_argument('--density')
            p.add_argument('--tokens', help='JSON 对象或文件路径')
        elif name == 'build':
            p.add_argument('--add', metavar='MATERIALS', help='用项目原库添加材料并构建。多个 ID、编号或别名用逗号分隔')
        elif name == 'upgrade':
            p.add_argument('--apply', action='store_true', help='写入预演的变更')
        elif name == 'inline':
            p.add_argument('--entry', required=True, help='项目内 HTML 相对路径，默认输出到标准输出')
            p.add_argument('--apply', action='store_true', help='仅更新现有页面中可核对的 CSS 和 JS 生成区')
        elif name == 'check':
            p.add_argument('--profile', choices=('project','host','offline'), default='project')
            p.add_argument('--entry', action='append', default=[], help='HTML 相对路径，可重复')
            p.add_argument('--web-root')
        elif name == 'render':
            p.add_argument('material')
            p.add_argument('--props', required=True, help='JSON 对象或文件路径')
        elif name == 'example':
            p.add_argument('name', nargs='?')
            p.add_argument('destination', nargs='?')
        elif name == 'brief':
            p.add_argument('query', nargs='?', default='')
        elif name == 'search':
            p.add_argument('query', help='编号、名称、别名或操作词，多项用逗号分隔')
            p.add_argument('--limit', type=int, default=8)
        elif name == 'describe':
            p.add_argument('materials', nargs='*')
            detail = p.add_mutually_exclusive_group()
            detail.add_argument('--summary', action='store_true')
            detail.add_argument('--example', action='store_true')
    for parser in (cli, *commands.choices.values()):
        parser.add_argument('--compact', action='store_true', default=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.command == 'describe' and not args.materials and not args.summary:
        cli.error('describe 需要材料名称或 --summary')
    if args.command == 'search' and (args.limit < 1 or not args.query.strip()):
        cli.error('请输入关键词，--limit 须为正整数')
    return args


try:
    import export
    import pds_intent as index
    import pds_markup
    import project as projects
    from pds_local import boundary, inside, local_file, marked
    from project import CONFIG, Project, load_json
except ImportError as error:
    abort('missing-dependency', str(error))


def json_object(value):
    data = json.loads(value) if value.lstrip().startswith(('{','[')) else load_json(Path(value))
    if not isinstance(data, dict):
        raise ValueError('请传入 JSON 对象或包含对象的文件路径。')
    return data


def require(items, name, *, explicit=False):
    item = index.lookup(items, name, explicit=explicit)
    if not item:
        abort('unknown-material', '未找到明确的材料名称或编号：'+name)
    return item


def material_ids(items, text):
    ids = list(dict.fromkeys(require(items, name.strip(), explicit=True)['id']
                             for name in text.split(',') if name.strip()))
    if not ids:
        abort('empty-materials', '请至少指定一项材料。')
    return ids


def add_hint(project, material):
    if not project.same_source:
        return projects.source_hint(project.config['baseline'])
    return f'如需添加，运行 build --project "{project.root}" --add {material}。'


def summary(item, option, project):
    ident = item['id']
    row = dict(id=ident, name=item['name'], use=option.get('use', item['boundary']),
               status='portable' if 'number' in item else 'foundation')
    if project:
        row['selected'] = ident in project.selected
    if 'render' in option:
        row['render'] = option['render']
    elif 'use' in option:
        row.update(status='composition', operation=option['terms'][0])
    if 'number' in item:
        row['scope'] = {'default-candidate':'常用', 'conditional':'按场景', 'topic':'专题专用'}[item['adoption']]
        if item['portable'].get('variants'):
            row['contract'] = option['contract']
    return row


def factory(option):
    if 'render' not in option:
        abort('no-renderer', option.get('use', '该材料没有独立生成器，请用 describe 查看用法。'))
    return getattr(pds_markup, option.get('factory', option['render']).split('.')[-1])


def describe(args, items, release, project):
    if not args.materials:
        return {**release, 'materials':[
            ' '.join((i['id'], i['name'], ','.join(index.renderers(i)) or '—')) for i in items]}
    rows = []
    for name in args.materials:
        item = index.lookup(items, name)
        if not item:
            if project and not project.same_source and name in project.selected:
                rows.append(dict({} if args.summary else release, id=name, selected=True, status='unknown',
                                 query=name, message='项目已选此材料，当前库没有对应说明。'))
                continue
            if not args.summary:
                abort('unknown-material', '未知材料：'+name)
            rows.append(dict(query=name, status='unknown'))
            continue
        option = index.control(item, name)
        row = summary(item, option, project)
        if args.summary:
            rows.append(dict(query=name, **row))
            continue
        contract = {k:v for k,v in item.items() if k not in
                    ('controls','sampleProps','props','example','portable','layout','marker','direct','intents')}
        contract.update(boundary=row['use'], renderers=index.renderers(item))
        data = dict(release, id=item['id'], status=row['status'], contract=contract)
        if project:
            data['selected'] = row['selected']
        if 'portable' in item:
            css, js = projects.entry_dependencies({item['id']:item['portable']}, [item['id']])
            data['portable'] = dict(factory=option['factory'], contract=option['contract'], css=list(css), js=list(js),
                                    states=item['portable'].get('states',item['states']))
        if 'render' in option:
            fn = factory(option)
            data.update(render=option['render'], signature=fn.__name__+str(inspect.signature(fn)), props=option['props'])
            if args.example:
                data['example'] = fn(**option['props'])
        elif row['status'] == 'composition':
            data['contract'] = dict(name=row['operation'], boundary=row['use'])
        elif args.example and 'example' in item:
            data['example'] = item['example']
        rows.append(data)
    if args.summary:
        return dict(release, materials=rows)
    return rows[0] if len(rows)==1 else rows


def brief(query, items, system, catalog, release, project):
    feedback = system['feedback']
    code = query.strip().upper()
    if re.fullmatch(r'U\d+', code):
        if code not in feedback:
            abort('unknown-case', '未找到反馈编号：'+code)
        record = feedback[code]
        text = (SOURCE/'经验与纠错.md').read_text(encoding='utf-8')
        match = re.search(r'^#{3,4} '+code+r' .*?(?=^#{2,4} |\Z)', text, re.M|re.S)
        return dict(release, id=code, feedback=match[0].strip(), targets=record['targets'], checks=record['via'])
    config = project.config if project else {}
    guide = (LIBRARY/'AGENTS.md').read_text(encoding='utf-8')
    rules = [s for s in marked(guide,'rules')[1].splitlines() if s.strip()]
    terms = index.keywords(query, items, catalog)
    rows = [summary(item, option, project) for item,option in index.search(items,catalog,terms,brief=True)]
    data = dict(release, rules=rules, materials=rows, theme=config.get('theme',system['project']['theme']))
    overrides = config.get('tokens', {})
    if project:
        data['project'] = {k:config[k] for k in ('id','materials','density','tokens')}
        if not isinstance(overrides, dict):
            raise ValueError('项目的 tokens 须为 JSON 对象。')
        try:
            values = projects.theme_values(system, config['theme'], config['density'], overrides)
        except (KeyError, TypeError, ValueError):
            if project.same_source:
                raise
            values = {}
            data['parameterSource'] = '当前库无法解析项目的主题、密度或参数，仅列出项目配置中的覆盖值。'
        else:
            if not project.same_source:
                data['parameterSource'] = '参数按当前库和项目配置推算，仅供参考。项目覆盖值见 project.tokens。'
    else:
        values = {k:v['value'] for k,v in system['tokens'].items()}
    data['parameters'] = {k:v for k,v in values.items() if system['tokens'][k].get('common')}
    data['parameters'].update(overrides)
    ids = {row['id'] for row in rows}
    # Rules can also mention words outside the material catalog.
    rule_terms = (*terms, index.key(query))
    data['review'] = {r['id']:r['rule']+' '+r['check'] for r in system['rules'] if index.relevant(rule_terms,r['id'],r)}
    data['pages'] = {n:r['layout'] for n,r in catalog['profiles'].items() if index.relevant(terms,n,r,exact=True)}
    if '刻度' in data['pages'] or 'effect-12' in ids:
        repo = 'https://github.com/whygugesooslim/Personal-Design-System'
        tag = 'v'+release['version']
        gallery = '动效演示台-v1/index.html'
        demo = '多组信息可参考 12 号，用同一周的数据比较各店销量，或先看合计再看贡献。'
        if not (LIBRARY/gallery).is_file():
            demo += f'本地缺少演示页，可取 `{repo}/tree/{tag}` 的源码，按 README 构建。'
        demo += f'在源码库的本机预览中打开 `{gallery}#effect-12`。'
        if '刻度' in data['pages']:
            image = '整页样板/05_数据分析与可视化/桌面.jpg'
            if not (LIBRARY/image).is_file():
                image = f'{repo}/blob/{tag}/{image}'
            data['pages']['刻度'] += f'整页图见 `{image}`。'+demo
        else:
            next(row for row in rows if row['id']=='effect-12')['use'] += demo
    data['business'] = {n:r['goal'] for n,r in catalog['workflows'].items()
                        if index.relevant(terms,n,r,exact=True) or any(p in data['pages'] for p in r.get('samples',()))}
    checks = set()
    for name in data['pages']:
        profile = catalog['profiles'][name]
        checks.update(profile['checks'])
        foundation = profile['foundation']
        if foundation not in ids:
            rows.append(summary(require(items, foundation, explicit=True), {}, project))
            ids.add(foundation)
    data['retest'] = {n:r['check'] for n,r in feedback.items()
                      if n in checks or index.relevant(rule_terms,n,r) or
                      (not r.get('terms') and not ids.isdisjoint(r['targets']))}
    if not project:
        data['next'] = '用 describe 材料 --example 查用法。init --materials 只填写选定的编号或别名。'
    else:
        missing = next((row for row in rows if not row['selected']), None)
        data['next'] = (add_hint(project, missing.get('render', missing['id'])) if missing else
                        '用 describe 材料 --example 查看用法。')
    return data


def inspect_project(root, config):
    return dict(config['baseline'], project=str(root), config=str(root/CONFIG), projectId=config['id'],
                scope=f'.pds[data-pds-project="{config["id"]}"]', materials=config['materials'],
                theme=config['theme'], density=config['density'], tokens=config['tokens'], assets=config['assets'],
                entry=dict(css='design/index.css', js='design/index.js', types='design/index.d.ts', icons='design/icons.svg'))


def init(args, items):
    root = boundary(args.destination)
    config = load_json(SOURCE/'templates/project.json')
    config.update(id=args.id, materials=material_ids(items,args.materials))
    for key in ('theme','density'):
        if getattr(args,key) is not None:
            config[key] = getattr(args,key)
    if args.tokens is not None:
        config['tokens'] = json_object(args.tokens)
    return inspect_project(root, export.install(root,config,purpose=args.purpose))


def inline(project, name, *, apply=False):
    page = local_file(project.root,project.root,name)
    if page.suffix.lower() not in ('.html','.htm') or page.is_dir():
        abort('invalid-entry','请指定项目内 HTML 相对路径。')
    if apply and not page.is_file():
        abort('invalid-entry','--apply 只能更新已有页面。首次生成请去掉 --apply，将输出保存为指定页面。')
    from pds_check import checked_entry
    from pds_compile import inline_blocks
    entry = checked_entry(project)
    parts = projects.inline_entries(entry,project.path.parent,page)
    try:
        blocks = inline_blocks(parts)
    except ValueError as error:
        abort('invalid-entry',str(error))
    if apply:
        from pds_links import InlineError, refresh_inline
        from pds_local import apply_files
        key = page.relative_to(project.root).as_posix()
        raw = page.read_bytes()
        try:
            updated = refresh_inline(raw.decode('utf-8'), parts, blocks).encode('utf-8')
        except InlineError as error:
            raise error.at(project.root, page) from error
        changed = updated != raw
        if changed:
            before = {key:raw, CONFIG:project.raw, 'design/index.css':entry['css'].encode(),
                      'design/index.js':entry['js'].encode()}
            apply_files(project.root, before, {key:updated})
        return dict(project=str(project.root), entry=key, changed=changed, applied=changed)
    return ('<!doctype html>\n<html lang="zh-CN"><meta charset="utf-8">\n'
            f'<style>\n{blocks["style"]}\n</style>\n'
            f'<body class="pds" data-pds-project="{project.config["id"]}">\n'
            f'<script type="module">\n{blocks["script"]}\n'
            'mount(document);\n</script></body></html>')


def render(args, items, project):
    item = require(items,args.material)
    option = index.control(item,args.material)
    if project and item['id'] not in project.selected:
        abort('not-adopted', '项目尚未选用 '+item['id']+'。'+add_hint(project, option.get('render', item['id'])))
    fn = factory(option)
    try:
        return fn(**json_object(args.props))
    except (TypeError, ValueError) as exc:
        abort('invalid-props',str(exc))


def check(args, root):
    if not root:
        if args.profile != 'project' or args.entry or args.web_root:
            abort('invalid-profile', '检查项目或成品须指定 --project。')
        if (LIBRARY/'工具/check_docs.py').is_file():
            sys.path.insert(0,str(LIBRARY/'工具'))
            from check_docs import check
            return check()
        export.ensure_current()
        from pds_links import Site
        from pds_review import audit
        return audit(Site(LIBRARY),[],DIST,load_json(DIST/'system.json'),{},library=True)
    from pds_check import check_delivery, check_project
    if args.web_root is not None and args.profile != 'host':
        abort('invalid-profile', '--web-root 仅适用于 host。')
    if not inside(root,root/CONFIG).exists():
        export.ensure_current()
        return check_delivery(root,args.entry,SOURCE,profile=args.profile)
    return check_project(Project(root/CONFIG),profile=args.profile,entries=args.entry,web_root=args.web_root)


def run(args):
    cmd = args.command
    root = boundary(args.project) if getattr(args,'project',None) else None
    if cmd == 'status' and root:
        return projects.project_status(root)
    if cmd == 'upgrade':
        plan = export.upgrade(root,apply=args.apply)
        if args.apply and plan['conflicts']:
            abort('conflict','存在本地改动，未覆盖：'+'、'.join(plan['conflicts'])+'。'+plan['next'])
        return plan
    if cmd == 'check':
        return check(args,root)
    project = Project(root/CONFIG) if root else None
    if project and (cmd in ('build', 'render', 'inline') or cmd == 'example' and args.destination):
        projects.require_release(project.config, project.release)
    if cmd == 'inspect':
        return dict(inspect_project(root,project.config), **project.notice())
    if cmd == 'build' and args.add is None:
        return projects.build(project.path,project=project)
    if cmd == 'inline':
        return inline(project,args.entry,apply=args.apply)
    if cmd == 'example':
        if not project and not args.destination:
            export.ensure_current()
        from examples import example
        result = example(args.name,args.destination)
        if project:
            result.update(project.notice())
        return result
    if cmd not in ('init','build'):
        release = dict(project.release, **project.notice()) if project else export.ensure_current()
    try:
        system = project.system if project else load_json(inside(SOURCE,DIST/'system.json'))
        catalog = load_json(inside(SOURCE,DIST/'catalog.json'))
    except (ValueError, OSError):
        export.ensure_current()
        raise
    items = index.materials(system,catalog)
    if cmd == 'init':
        return init(args,items)
    if cmd == 'build':
        return projects.build(project.path,project=project,add=material_ids(items,args.add))
    if cmd == 'status':
        return dict(release, library=str(LIBRARY), effects=len(catalog['cases']), foundations=len(system['foundations']))
    if cmd == 'describe':
        return describe(args,items,release,project)
    if cmd == 'brief':
        return brief(args.query,items,system,catalog,release,project)
    if cmd == 'search':
        matches = index.search(items,catalog,args.query)
        return dict(release,totalMatches=len(matches),results=[summary(i,c,project) for i,c in matches[:args.limit]])
    return render(args,items,project)


if __name__ == '__main__':
    args = arguments()
    try:
        result = run(args)
        if isinstance(result,str):
            print(result)
        elif getattr(args,'compact',False):
            print(json.dumps(result,ensure_ascii=False,separators=(',',':')))
        else:
            print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError, OSError, ImportError, KeyError, TypeError) as error:
        abort(getattr(error,'code','invalid-input-or-dependency'), str(error))
