#!/usr/bin/env python3
"""从库端操作临时项目。所有 CLI 子进程都只用 Python 标准库。"""
from hashlib import sha256
from html import escape, unescape
import json
from pathlib import Path
import re
from runpy import run_path
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT/'个人设计系统'
DIST = SYSTEM/'dist'
CLI = '.agents/skills/personal-frontend/scripts/pds.py'
WORKBUDDY = CLI.replace('.agents', '.workbuddy')
OUTPUTS = {'design/'+name for name in ('index.css', 'index.js', 'index.d.ts', 'icons.svg', 'LICENSE')}
sys.path.insert(0, str(SYSTEM))


def cli(*args, library=ROOT, script=CLI, reject=None, stdin=None):
    result = subprocess.run([sys.executable, '-S', '-B', script, *args], cwd=library,
                            input=stdin, capture_output=True, text=True, encoding='utf-8')
    if reject is None and not result.returncode:
        return result.stdout
    if reject and result.returncode in (1, 2) and not result.stdout:
        error = json.loads(result.stderr)
        if error['ok'] is False and (error['error'] == reject or reject in error['message']):
            return error['message']
    raise AssertionError(f'{args} 预期 {reject or "成功"}\n{result.stderr[:1200]}\n{result.stdout[:300]}')


def query(*args):
    """同一进程内批查只读结果。退出码、标准流和异库运行仍用 cli。"""
    with patch.object(sys, 'argv', [CLI, *map(str, args)]), patch.object(sys, 'path', sys.path.copy()):
        commands = run_path(str(ROOT/CLI))
        return commands['run'](commands['arguments']())


def read(path):
    return path.read_text(encoding='utf-8')


def snapshot(root):
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


class Baseline(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.app = self.root/'资料 项目'
        self.config = self.app/'design/project.json'

    def init(self, materials='button', *options, **kwargs):
        return cli('init', self.app, '--id', 'docs', '--materials', materials, *options, **kwargs)

    def project(self, action, *args, **kwargs):
        return cli(action, '--project', self.app, *args, **kwargs)

    def status(self, library=ROOT):
        data = json.loads(self.project('status', library=library))
        config = self.settings()
        self.assertEqual(set(data), {'project', 'projectId', 'baseline', 'library', 'changedFiles', 'missingFiles', 'next'})
        self.assertEqual(Path(data['project']), self.app)
        self.assertEqual(data['projectId'], config['id'])
        self.assertEqual(data['baseline'], config['baseline'])
        self.assertEqual(data['library'], json.loads(read(library/SYSTEM.name/'dist/release.json')))
        self.assertTrue(data['next'].strip())
        return data

    def settings(self, **changes):
        data = json.loads(read(self.config))
        if changes:
            data.update(changes)
            self.config.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        return data

    def assert_delivery(self, *, palette=False):
        config = self.settings()
        release = json.loads(read(DIST/'release.json'))
        fields = {'id', 'materials', 'theme', 'density', 'tokens', 'assets', 'baseline', 'files'}
        if palette:
            fields.add('palette')
        self.assertEqual(set(config), fields)
        self.assertEqual(config['baseline'], release)
        self.assertEqual(set(config['files']), OUTPUTS)
        actual = snapshot(self.app)
        self.assertEqual(config['files'], {name: actual[name] for name in OUTPUTS})
        self.assertEqual(read(self.app/'design/LICENSE'), read(ROOT/'LICENSE'))

    def source_copy(self):
        src = self.root/'源码 副本'
        for name in ('.agents', '.workbuddy', SYSTEM.name):
            shutil.copytree(ROOT/name, src/name, ignore=shutil.ignore_patterns('dist', 'design', 'index.html', '__pycache__'))
        for name in ('AGENTS.md', 'LICENSE', 'README.md', 'README.en.md'):
            shutil.copyfile(ROOT/name, src/name)
        return src

    def test_source_project(self):
        # Windows CI 用 -S 运行这一项。源码缺产物时只能提示重建，不能临时编译。
        src = self.source_copy()
        dist = src/SYSTEM.name/'dist'
        self.init(library=src, reject='--rebuild')
        cli('example', 'proofread', self.app, library=src, reject='--rebuild')
        self.assertFalse(dist.exists())
        self.assertFalse(self.app.exists())

        shutil.copytree(DIST, dist)
        self.init('button', '--purpose', '资料搜索和导出', library=src)
        self.assertEqual(set(snapshot(self.app)), OUTPUTS | {'design/project.json', 'DESIGN.md'})
        self.assertEqual(self.settings()['materials'], ['button'])
        self.assert_delivery()
        notes = read(self.app/'DESIGN.md')
        self.assertIn('资料搜索和导出', notes)
        self.assertIn('AGENTS.md', notes)
        self.assertIn('--page', notes)
        self.assertIn('revision', notes)
        self.assertIn('baseline.version', notes)
        self.assertIn('releases/tag/v', notes)
        self.assertNotIn(self.settings()['baseline']['version'], notes)
        for path in self.app.rglob('*'):
            self.assertFalse(path.is_symlink(), path)
            if path.is_file():
                for source in (ROOT, src):
                    self.assertNotIn(str(source).encode(), path.read_bytes(), path)
        before = snapshot(self.app)
        info = json.loads(self.project('inspect', library=src))
        self.assertEqual(info['scope'], '.pds[data-pds-project="docs"]')
        self.assertEqual(info['entry']['types'], 'design/index.d.ts')
        self.assertFalse(json.loads(self.project('build', library=src))['changed'])
        status = self.status(src)
        self.assertEqual(status['baseline'], status['library'])
        self.assertFalse(status['changedFiles'] or status['missingFiles'])
        self.assertNotIn('upgrade --project', status['next'])
        self.assertEqual(cli('brief', '按钮', library=src),
                         cli('brief', '按钮', library=src, script=WORKBUDDY))
        (dist/'runtime.js').write_bytes(b'// stale')
        self.project('build', library=src, reject='--rebuild')
        self.assertEqual((dist/'runtime.js').read_bytes(), b'// stale')
        self.assertEqual(snapshot(self.app), before)

    def test_existing_project(self):
        self.app.mkdir()
        for name in ('DESIGN.md', 'AGENTS.md', '业务.js'):
            (self.app/name).write_bytes('沿用现有决定。\r\n'.encode())
        host = snapshot(self.app)
        cli('init', self.app, '--id', 'docs', '--purpose', '搜索', reject='invalid-argument')
        self.init('missing', reject='unknown-material')
        self.assertEqual(snapshot(self.app), host)
        palette = {'accent': {'clay': '#904321', 'dark': '#edb193'}, 'sales': {'clay': '#617192', 'dark': '#9eb0eb'}}
        self.init('button', '--theme', 'dark', '--density', 'compact', '--tokens', '{"button-height":"40px"}',
                  '--palette', json.dumps(palette))
        after = snapshot(self.app)
        self.assertEqual(after.keys() - host.keys(), OUTPUTS | {'design/project.json'})
        self.assertEqual({key: after[key] for key in host}, host)
        self.assert_delivery(palette=True)
        css = read(self.app/'design/index.css')
        self.assertIn('--pds-button-height:40px', css)
        self.assertEqual(self.settings()['theme'], 'dark')
        self.assertEqual(self.settings()['palette'], palette)
        direct = query('brief', '--pick', 'button', '--project', self.app)
        self.assertTrue(direct['picks'][0]['materialConfigured'])
        self.assertNotIn('visual', direct)
        brief = query('brief', '--list', '--project', self.app)
        self.assertEqual(brief['theme'], 'dark')
        self.assertEqual(brief['colors']['accent'], palette['accent']['dark'])
        self.assertEqual(snapshot(self.app), after)
        for role, colors in palette.items():
            for color in colors.values():
                self.assertIn(f'--pds-{role}:{color};', css)
        self.assertEqual(self.settings()['density'], 'compact')
        before = snapshot(self.app)
        self.init('table', reject='已有 design')
        self.assertEqual(snapshot(self.app), before)

        config = self.settings()
        self.assertTrue(json.loads(self.project('build', '--add', 'select'))['changed'])
        added = self.settings()
        self.assertEqual(added, dict(config, materials=['button', 'effect-08'], files=added['files']))
        self.assert_delivery(palette=True)
        after = snapshot(self.app)
        self.assertEqual({key: after[key] for key in host}, host)

        def files():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.app.rglob('*') if p.is_file()}

        unchanged = files()
        self.assertFalse(json.loads(self.project('build', '--add', '08,select,dropdown'))['changed'])
        self.assertEqual(files(), unchanged)
        self.project('build', '--add', 'table,not-a-material', reject='unknown-material')
        self.assertEqual(files(), unchanged)

    def test_unmanaged_reuse(self):
        (self.app/'src/ui').mkdir(parents=True)
        (self.app/'src/ui/index.js').write_text('export function EntryRow(row) {return row.title}', encoding='utf-8')
        page = self.app/'src/main.js'
        source = 'import {EntryRow as Row} from "./ui";\nRow(item);\n// Row(other);'
        page.write_text(source, encoding='utf-8')
        before = snapshot(self.app)
        direct = query('brief', '--pick', '连续阅读', '--project', self.app)
        self.assertNotIn('reuse', direct)
        self.assertNotIn('visual', direct)
        self.assertIn('src/ui/index.js', self.project('brief', '--pick', 'button'))
        self.assertIn('src/ui/index.js', self.project('brief', '--list'))
        result = json.loads(self.project('inspect'))
        self.assertFalse(result['managed'])
        row, = result['reuse']['components']
        self.assertEqual(row['name'], 'EntryRow')
        self.assertEqual(row['definition'], 'src/ui/index.js:1')
        self.assertEqual(row['calls'], ['src/main.js:2'])
        self.assertEqual(snapshot(self.app), before)
        # 另一次调用只沿当前源码给出证据，不沿用旧结论或把注释计为调用。
        page.write_text(source.replace('Row(item);', ''), encoding='utf-8')
        self.assertNotIn('src/main.js:', self.project('inspect'))
        self.assertFalse((self.app/'design').exists())

    def test_materials(self):
        from project import entry_dependencies

        portable = json.loads(read(DIST/'portable.json'))
        selected = ['effect-07', 'effect-09', 'effect-10', 'effect-21']
        for ext, files in zip(('css', 'js'), entry_dependencies(portable, selected)):
            self.assertEqual(len(files), len(set(files)))
            for material in selected:
                order = [files.index(name) for name in portable[material][ext]]
                self.assertEqual(order, sorted(order), material)

        self.init()
        js = self.app/'design/index.js'
        original = snapshot(self.app)
        css = self.app/'design/index.css'
        minimal = read(css)
        self.assertNotIn('@import', minimal)
        shared = ('[data-pds-theme-picker]>.pds-content-segment', '.pds-content-segment>button{position:relative',
                  '--pds-sidebar-width:clamp(')
        optional = ('.pds-reading{', '.pds-content-tabs{', '.pds-accordion{', '.pds-switch-track{')
        for rule in shared:
            self.assertIn(rule, minimal)
        for rule in optional:
            self.assertNotIn(rule, minimal)
        self.assertNotRegex(read(js), r"(?m)^import |window\.PersonalDesign|check-geometry|register\('(table|anchored)'")
        for symbol in ('mount', 'destroy', 'assetURL', 'PersonalDesign'):
            self.assertIn(symbol, read(self.app/'design/index.d.ts'))
        select = json.loads(cli('describe', 'select', '--example'))
        self.assertEqual(select['id'], 'effect-08')
        self.assertIn('<select ', select['example'])
        args = ('select', '--props', json.dumps(select['props']))
        self.assertEqual(cli('render', *args).strip(), select['example'])
        self.assertIn('--add select', self.project('render', *args, reject='not-adopted'))
        for material in ('selection', 'effect-04', 'effect-52'):
            self.assertIn('choice.css', entry_dependencies(portable, [material])[0], material)
        selected = ['button', 'table', 'page-layouts', 'selection']
        self.settings(materials=selected)
        self.assertIn('build', self.status()['next'])
        self.project('check', reject='stale-project')
        self.project('build', '--add', 'select,04,08,52,table')
        self.assertEqual(self.settings()['materials'], selected + ['effect-08', 'effect-04', 'effect-52'])
        self.assert_delivery()
        expanded = read(css)
        for rule in shared + optional:
            self.assertIn(rule, expanded)
        self.assertEqual(expanded.count('.pds-accordion{'), 1)
        for name in ('table', 'anchored'):
            self.assertEqual(read(js).count(f"register('{name}'"), 1)
        self.assertEqual(self.project('render', *args).strip(), select['example'])

        aliases = {'switch': 'effect-52', 'checkbox': 'effect-53'}
        self.settings(materials=['button', *aliases])
        self.project('build')
        rows = query('describe', '52', '53', '--summary', '--project', self.app)['materials']
        self.assertEqual([row['id'] for row in rows if row['selected']], list(aliases.values()))
        for name in aliases:
            self.assertIn('pds-'+name, self.project('render', name, '--props', '{"label":"启用"}'))
        self.project('build', '--add', 'switch,52,53,checkbox,table')
        self.assertEqual([aliases.get(m, m) for m in self.settings()['materials']],
                         ['button', 'effect-52', 'effect-53', 'table'])
        self.project('build', '--add', '12')
        for layout in ('lead', 'equal'):
            props = json.dumps(dict(items=['甲', '乙'], layout=layout))
            self.assertIn(f'data-layout="{layout}"', self.project('render', '12', '--props', props))
        self.settings(materials=['button'])
        self.project('build')
        self.assertEqual(snapshot(self.app), original)

    def test_render_inputs(self):
        import pds_markup as ui

        text = '<em>正文</em>'
        items = [dict(value='1', label='内容', content=text)]
        for factory, args, options in (
            (ui.drawer, ('资料', text), {'background': text}),
            (ui.tabs, (items,), {'label': '资料'}),
            (ui.infinite_list, (items,), {}),
            (ui.skeleton_card, (text,), {}),
        ):
            with self.subTest(factory=factory.__name__):
                html = factory(*args, **options)
                self.assertIn(escape(text), html)
                self.assertNotIn(text, html)
                self.assertIn(text, factory(*args, trusted_html=True, **options))
                with self.assertRaises(ValueError):
                    factory(*args, trusted_html='false', **options)
        self.assertEqual(items[0]['content'], text)
        self.assertIn('&lt;/textarea&gt;', ui.textarea('备注', value='</textarea>'))
        self.assertIn('value="0" selected', ui.select_control([0, 1], label='类别', selected=0))
        grid = ui.bento_grid([dict(label=text, content=text, unit=text, note=text, series=[2, 4]),
                              dict(content=2, series=[2])], layout='equal')
        self.assertEqual(grid.count(escape(text)), 4)
        self.assertEqual([float(h) for h in re.findall(r'height:([\d.]+)%', grid)], [50, 100, 50])
        with self.assertRaises(ValueError):
            ui.bento_grid([dict(series=[-1])])
        props = dict(label=text, ident='a" title="b')
        button = cli('render', 'button', '--props', json.dumps(props))
        self.assertIn('id="a&quot; title=&quot;b"', button)
        self.assertIn(escape(text), button)
        cli('render', 'button', '--props', '{"label":"保存","disabled":"false"}', reject='invalid-props')

    def test_project_boundaries(self):
        self.init()
        outside = self.root/'说明.txt'
        outside.write_bytes(b'unchanged')
        config = self.settings()
        for changes, reason in (
            (dict(assets={'doc': {'path': '../../说明.txt'}}), '越过项目边界'),
            (dict(assets={'doc': {'path': '../不存在.txt'}}), '素材不存在'),
            (dict(assets={'doc': {'path': '../说明.txt', 'alt': '说明'}}), '未支持字段'),
            (dict(assets={'doc': {'path': 'https://example.invalid/a'}}), '相对地址'),
            (dict(tokens={'page': '10px;}</style><script>'}), '无效参数值'),
            (dict(materials=['effect-99']), 'effect-99'),
            (dict(files={**config['files'], '../说明.txt': sha256(outside.read_bytes()).hexdigest()}), 'files 路径'),
        ):
            with self.subTest(changes=changes):
                self.settings(**{**config, **changes})
                before = snapshot(self.root)
                self.project('build', reject=reason)
                self.assertEqual(snapshot(self.root), before)
        self.settings(**config)
        self.project('inline', '--entry', '../越界.html', reject='越过项目边界')
        self.assertFalse((self.root/'越界.html').exists())

    def test_symlink(self):
        self.init()
        css = self.app/'design/index.css'
        outside = self.root/'外部.css'
        css.rename(outside)
        try:
            css.symlink_to(outside)
        except OSError:
            self.skipTest('当前系统无法创建测试链接')
        self.settings(tokens={'button-height': '40px'})
        before = snapshot(self.root)
        self.project('build', reject='链接或联接点')
        self.assertTrue(css.is_symlink())
        self.assertEqual(snapshot(self.root), before)

    def test_local_changes(self):
        from export import upgrade

        self.init()
        target = self.app/'design/index.js'
        original = snapshot(self.app)
        target.unlink()
        status = self.status()
        self.assertEqual(status['missingFiles'], ['design/index.js'])
        self.assertIn('build', status['next'])
        self.project('build')
        self.assertEqual(snapshot(self.app), original)
        custom = b'window.showDetails = true;'
        target.write_bytes(target.read_bytes()+custom)
        self.assertIn('design/index.js', self.project('check', reject='stale-project'))
        self.settings(tokens={'button-height': '40px'})
        edited = snapshot(self.app)
        status = self.status()
        self.assertEqual(status['changedFiles'], ['design/index.js'])
        self.assertRegex(status['next'], '本地|改动|冲突')
        self.assertIn('备份', status['next'])
        self.assertNotIn('build --project', status['next'])
        self.assertIn('design/index.js', self.project('build', reject='本地改动'))
        self.assertIn('--add', self.project('build', '--add', 'select', reject='design/index.js'))
        self.assertEqual(snapshot(self.app), edited)
        report = upgrade(self.app, apply=True)
        self.assertEqual(report['conflicts'], ['design/index.js'])
        self.assertFalse(report['applied'])
        self.assertIn('预演', report['next'])
        self.assertIn('design/index.js', self.project('upgrade', '--apply', reject='conflict'))
        self.assertEqual(snapshot(self.app), edited)

        backup = self.root/'原入口.js'
        target.rename(backup)
        (self.app/'业务.js').write_bytes(custom)
        self.project('build', '--add', 'select')
        self.assert_delivery()
        self.assertEqual(self.settings()['materials'], ['button', 'effect-08'])
        self.assertTrue(backup.read_bytes().endswith(custom))
        self.assertEqual((self.app/'业务.js').read_bytes(), custom)
        self.assertNotIn(custom, target.read_bytes())

    def check_other_source(self, current):
        baseline = self.settings()['baseline']

        def lookup(*args):
            result = query(*args, '--project', self.app)
            self.assertEqual(result['baseline'], baseline, args)
            self.assertEqual(result['library'], current, args)
            self.assertTrue(result['notice'], args)
            return result

        with patch('project.compile_materials', side_effect=AssertionError('只读查询重编了项目')):
            self.assertEqual(lookup('inspect')['materials'], ['button', 'table'])
            self.assertEqual(lookup('brief', '整页')['rules'], query('brief')['rules'])
            self.assertEqual(lookup('brief', '--list')['visual'], query('brief', '--list')['visual'])
            self.assertEqual(lookup('brief', '工单列表')['theme'], 'dark')
            self.assertEqual(lookup('brief', 'U33')['id'], 'U33')
            self.assertIn('effect-09', {r['id'] for r in lookup('search', '导出')['results']})
            self.assertIn('<select ', lookup('describe', 'select', '--example')['example'])
            report = lookup('check', '--profile', 'offline', '--entry', 'index.html')
            self.assertEqual(report['pages'], ['index.html'])
            self.assertIn('U30', {w['id'] for w in report['warnings']})

    def test_upgrade(self):
        src = self.source_copy()
        lib = src/SYSTEM.name
        shutil.copytree(DIST, lib/'dist')

        def rebuild():
            subprocess.run([sys.executable, '-B', SYSTEM.name+'/build.py'], cwd=src, check=True, stdout=subprocess.PIPE)

        # 预览、取材和检查变化会让源码库过期，重建后仍能继续开发原项目。
        self.init('button', '--theme', 'dark')
        initial = self.settings()
        path = lib/'materials/catalog.json'
        catalog = json.loads(read(path))
        note = catalog['knowledge']['构图']['总量与构成']
        note['text'] += ' 测试取材更新。'
        path.write_text(json.dumps(catalog, ensure_ascii=False), encoding='utf-8')
        for name, change in [('source/stage-preview.css', '.pds-preview-only{padding:1px}'),
                             ('pds_intent.py', '# Search only.'), ('pds_check.py', '# Check only.')]:
            path = lib/name
            path.write_text(read(path)+'\n'+change+'\n', encoding='utf-8')
        self.project('build', '--add', 'select', library=src, reject='--rebuild')
        self.assertEqual(self.settings(), initial)
        rebuild()
        self.assertEqual(json.loads(read(lib/'dist/release.json')), initial['baseline'])
        self.assertEqual(json.loads(cli('brief', '--pick', '总量与构成', library=src))['picks'][0]['text'], note['text'])
        self.project('build', '--add', 'select', library=src)
        self.assertEqual(self.settings()['materials'], ['button', 'effect-08'])
        self.settings(tokens={'button-height': '40px'})
        self.project('build', library=src)
        self.assertIn('--pds-button-height:40px', read(self.app/'design/index.css'))
        self.assert_delivery()
        self.app.rename(self.root/'原项目')

        # 表格实现已变，即使只选按钮的项目五份文件完全相同，也不能跨指纹生成。
        table = lib/'source/table.js'
        marker = 'PersonalDesign.testTableRevision = 1;'
        table.write_text(read(table)+'\n'+marker+'\n', encoding='utf-8')
        rebuild()
        self.init('button', '--theme', 'dark', library=src)
        (self.app/'DESIGN.md').write_bytes('保留自定的分栏布局。'.encode())
        (self.app/'业务.txt').write_bytes(b'project data')
        current = initial['baseline']
        baseline = self.settings()['baseline']
        self.assertEqual(current['version'], baseline['version'])
        self.assertNotEqual(current['revision'], baseline['revision'])
        self.assertEqual(initial['files'], self.settings()['files'])
        render = ('render', 'button', '--props', '{"label":"保存"}')
        inline = ('inline', '--entry', 'index.html')

        def reject_generation():
            self.assertRegex(self.status()['next'], '原构建|原库|upgrade')
            for args in [('build',), ('build', '--add', 'select'), render, inline]:
                self.project(*args, reject='version-mismatch')

        pristine = snapshot(self.app)
        self.assertEqual(query('check', '--project', self.app)['baseline'], baseline)
        reject_generation()
        self.assertEqual(snapshot(self.app), pristine)
        js = self.app/'design/index.js'
        original = js.read_bytes()
        js.unlink()
        self.project('check', reject='missing-project-entry')
        self.project('build', reject='version-mismatch')
        self.assertFalse(js.exists())
        self.project('build', library=src)
        self.assertEqual(snapshot(self.app), pristine)
        js.write_bytes(b'// local changes')
        edited = snapshot(self.app)
        self.project('check', reject='stale-project')
        self.project('build', library=src, reject='design/index.js')
        self.project(*inline, library=src, reject='design/index.js')
        self.project('upgrade', '--apply', reject='conflict')
        self.assertEqual(snapshot(self.app), edited)
        js.write_bytes(original)

        self.settings(materials=['button', 'table'])
        pending = snapshot(self.app)
        self.project('build', reject='version-mismatch')
        self.assertEqual(snapshot(self.app), pending)
        self.project('build', library=src)
        self.assertIn(marker, read(js))

        # 第二次仅改变版本，五份产物完全相同，仍须显式换版。
        entry = self.app/'index.html'
        for source, changes in [(src, {'design/index.js', 'design/project.json'}), (ROOT, {'design/project.json'})]:
            page = self.project(*inline, library=source)
            page = page.replace('<script type="module">', '<h2>标题<br>换行</h2><script type="module">')
            if source == ROOT:
                self.settings(baseline=dict(current, version=current['version']+'-rc.1'))
            else:
                entry.write_text(page+'<img src="missing.png">', encoding='utf-8')
                self.project('check', reject='missing.png')
            entry.write_text(page, encoding='utf-8')
            before = snapshot(self.app)
            self.check_other_source(current)
            reject_generation()
            plan = json.loads(self.project('upgrade'))
            self.assertFalse(plan['applied'])
            self.assertEqual(set(plan['replace']), changes)
            self.assertEqual(snapshot(self.app), before)
            self.assertTrue(json.loads(self.project('upgrade', '--apply'))['applied'])
            self.assert_delivery()
            after = snapshot(self.app)
            self.assertEqual({k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}, changes)
            self.assertNotIn(marker, read(js))

    def test_neutral_upgrade(self):
        # 只模拟旧配置。保留未改动的受管文件和散列，验证跨版本读写边界。
        self.init('button', '--tokens', '{"button-height":"40px","accent":"#476185"}')
        old = self.settings(theme='neutral', baseline=dict(version='2.2.0', revision='0'*24))
        before = snapshot(self.app)
        self.assertEqual(json.loads(self.project('inspect'))['theme'], 'neutral')
        self.project('build', reject='version-mismatch')
        plan = json.loads(self.project('upgrade'))
        self.assertEqual(plan['source'], old['baseline'])
        self.assertFalse(plan['applied'])
        self.assertIn('design/project.json', plan['replace'])
        self.assertEqual(plan['paletteMigration']['movedTokens'], ['accent'])
        self.assertEqual(snapshot(self.app), before)

        self.assertTrue(json.loads(self.project('upgrade', '--apply'))['applied'])
        self.assert_delivery(palette=True)
        migrated = self.settings()
        self.assertEqual(migrated['theme'], 'clay')
        self.assertEqual(migrated['tokens'], {'button-height': '40px'})
        for key, light in [('canvas', '#f7f7f7'), ('ink', '#292929'), ('accent', '#476185')]:
            self.assertEqual(migrated['palette'][key], {'clay': light})
        self.assertFalse(json.loads(self.project('build'))['changed'])

    def test_interrupted_write(self):
        from export import install
        from pds_local import apply_files

        self.init()
        config = self.settings()
        config.pop('files')
        dest = self.root/'宿主'
        dest.mkdir()
        (dest/'业务.js').write_bytes(b'keep')
        before = snapshot(dest)
        replace = Path.replace
        written = []

        def interrupt(path, target):
            result = replace(path, target)
            written.append(target)
            if len(written) == 2:
                raise OSError('模拟替换后中断')
            return result

        with patch.object(Path, 'replace', interrupt), self.assertRaisesRegex(OSError, '模拟替换后中断'):
            install(dest, config, purpose='资料整理')
        self.assertEqual(snapshot(dest), before)
        self.assertFalse((dest/'design').exists())

        # 回滚只撤销本次写入，同时发生的外部修改要保留并报出路径。
        def concurrent_write():
            (dest/'note').write_bytes(b'external')

        with self.assertRaisesRegex(ValueError, 'note'):
            apply_files(dest, {'业务.js': b'keep', 'note': None},
                        {'业务.js': b'changed', 'note': b'ours'}, verify=concurrent_write)
        self.assertEqual((dest/'业务.js').read_bytes(), b'keep')
        self.assertEqual((dest/'note').read_bytes(), b'external')

    def test_inline_delivery(self):
        region = re.compile(r'^/\* pds:(css|js) proofread [0-9a-f]{24} \*/\n(.*?)^/\* /pds:\1 \*/$', re.M | re.S)
        cli('example', 'proofread', self.app)
        css, js = (read(self.app/f'design/index.{ext}') for ext in ('css', 'js'))
        entry = self.app/'单页.html'
        refresh = ('inline', '--apply', '--entry')
        html = self.project('inline', '--entry', entry.name)
        self.project(*refresh, entry.name, reject='invalid-entry')
        self.assertFalse(entry.exists())
        style, script = region.finditer(html)
        self.assertEqual(style[2].strip(), css.strip())
        self.assertEqual(script[2].strip(), js.strip())
        self.assertIn('mount(document);', html.split('/* /pds:js */', 1)[1])
        self.assertEqual(html.count(read(ROOT/'LICENSE').strip()), 1)
        html = html.replace('<script type="module">', '<button class="pds-button">保存</button><script type="module">')
        html = html.replace(style[2], '\n'+style[2]+'\n')
        args = ('check', '--profile', 'offline', '--entry', entry.name)
        entry.write_text(html, encoding='utf-8')
        modified = entry.stat().st_mtime_ns
        report = json.loads(self.project(*args))
        self.assertFalse(report['warnings'] or report['deferred'])
        self.assertEqual(report['dependencies'][entry.name], [])
        self.assertIn('双击', report['remaining'])
        self.assertNotRegex(report['remaining'], 'checkGeometry|check-geometry')
        unchanged = json.loads(self.project(*refresh, entry.name))
        self.assertFalse(unchanged['changed'] or unchanged['applied'])
        self.assertEqual(entry.stat().st_mtime_ns, modified)
        self.assertEqual(read(entry), html)
        body = '<body class="pds" data-pds-project="proofread">'
        for bad in (html.replace(body, body.replace('proofread', 'other'), 1),
                    html.replace('<script type="module">', '<script>', 1),
                    html.replace('<style>', '<style media="print">', 1)):
            entry.write_text(bad, encoding='utf-8')
            self.project(*args, reject='missing-project-entry')
        entry.write_text(html.replace('mount(document);', 'import "./missing.js";'), encoding='utf-8')
        self.project(*args, reject='missing.js')
        entry.write_text(html.replace('</style>', '.business{background:url(missing.png)}</style>'), encoding='utf-8')
        self.project(*args, reject='missing.png')

        for bad in (html.replace('/* /pds:css */', ''),
                    html.replace(style[2], style[2]+'body{margin:0}\n'),
                    html.replace(script[0], script[0]+'\n'+script[0])):
            entry.write_text(bad, encoding='utf-8')
            self.project(*args, reject='invalid-inline-entry')
            self.project(*refresh, entry.name, reject='invalid-inline-entry')
            self.assertEqual(read(entry), bad)
        legacy = region.sub(r'/* pds:\1 */\n\2/* /pds:\1 */', html)
        entry.write_text(legacy, encoding='utf-8')
        self.project(*refresh, entry.name, reject='invalid-inline-entry')
        self.assertEqual(read(entry), legacy)

        example = self.app/'index.html'
        custom = read(example).replace('<title>', '<title>定制校对 · ', 1)
        example.write_text(custom, encoding='utf-8')
        self.project('build', '--add', 'select')
        entry.write_text('<a href="index.html">校对</a>', encoding='utf-8')
        hint = self.project(*args, reject='invalid-inline-entry')
        self.assertIn('过期', hint)
        self.assertEqual(hint.count('inline --project'), 1)
        self.assertIn('--entry "index.html" --apply', hint)
        self.assertEqual(read(example), custom)
        applied = json.loads(self.project(*refresh, example.name))
        self.assertTrue(applied['changed'] and applied['applied'])
        updated = read(example)
        self.assertEqual(region.sub('', updated), region.sub('', custom))
        self.assertIn('定制校对', updated)
        self.assertEqual(updated.count('mount(document);'), 1)
        self.assertEqual(updated.count(read(ROOT/'LICENSE').strip()), 1)
        self.project('check', '--profile', 'offline', '--entry', example.name)

        standalone = self.root/'独立成品'
        (standalone/'资料').mkdir(parents=True)
        (self.app/'资料').mkdir()
        sub = '资料/详情.html'
        (self.app/sub).write_text(self.project('inline', '--entry', sub), encoding='utf-8')
        (self.app/'cover.svg').write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="8"/></svg>')
        shutil.copyfile(self.app/'cover.svg', self.app/'unused.svg')
        self.settings(tokens={'button-height': '46px'},
                      assets={'cover': {'path': '../cover.svg'}, 'unused': {'path': '../unused.svg'}})
        self.project('build')
        self.project(*refresh, sub)
        root_page = self.project('inline', '--entry', entry.name)
        self.assertIn('--pds-button-height:46px', root_page)
        entry.write_text(root_page.replace('</body>', '<button class="pds-button">保存</button></body>'), encoding='utf-8')
        image = "const cover = new Image(); cover.src = assetURL('cover'); document.body.append(cover);"
        for page in (entry, self.app/sub):
            page.write_text(read(page).replace('</script>', image+'</script>'), encoding='utf-8')
            shutil.copyfile(page, standalone/page.relative_to(self.app))
        shutil.copyfile(self.app/'cover.svg', standalone/'cover.svg')
        pages = (*args, '--entry', sub)
        for root in (self.app, standalone):
            result = json.loads(cli(*pages, '--project', root))
            self.assertEqual(result['managed'], root == self.app)
            self.assertEqual(result['dependencies'], {entry.name: ['cover.svg'], sub: ['cover.svg']})
            self.assertNotIn('U32', {item['id'] for item in result['warnings']})
            self.assertIn('U32', {item['id'] for item in result['manual']})
            if root == standalone:
                self.assertNotIn('U32', result['ran'])
        entry.write_text(read(entry).replace('</style>', '.pds-button{height:42px}</style>'), encoding='utf-8')
        self.assertIn('U32', {item['id'] for item in json.loads(self.project(*args))['warnings']})
        (standalone/'cover.svg').unlink()
        cli('check', '--project', standalone, '--profile', 'offline', '--entry', sub, reject='cover.svg')
        self.assert_delivery()
        self.settings(assets={'cover': {'path': '../cover.svg', 'description': '</ScRiPt><script>'}})
        self.project('build')
        before = snapshot(self.app)
        self.project('inline', '--entry', sub, reject='结束标签')
        self.assertEqual(snapshot(self.app), before)

    def test_offline_assets(self):
        self.app.mkdir()
        (self.app/'子页').mkdir()
        (self.app/'main.css').write_bytes(b'@import "palette.css";')
        (self.app/'palette.css').write_bytes(b'main{background:url(cover.svg)}')
        (self.app/'cover.svg').write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"></svg>')
        (self.app/'草稿.html').write_bytes(b'<img src="missing.jpg">')
        page = self.app/'子页/详情.html'
        page.write_text('''<link rel="stylesheet" href="../main.css"><main><button>OK</button>
<p>出处 https://example.invalid</p><a href="https://example.invalid/docs">参考资料</a></main>
<script type="module">// https://example.invalid/notes
const base = new URL("../design/index.js", import.meta.url);</script>''', encoding='utf-8')
        args = ('check', '--profile', 'offline', '--entry', '子页/详情.html')
        before = snapshot(self.app)
        data = json.loads(self.project(*args))
        self.assertEqual(data['dependencies'], {'子页/详情.html': ['cover.svg', 'main.css', 'palette.css']})
        self.assertEqual(snapshot(self.app), before)
        (self.app/'cover.svg').unlink()
        self.project(*args, reject='cover.svg')
        (self.root/'outside.svg').write_bytes(b'<svg></svg>')
        for bad, reason in (('<a href="#gone">跳转</a>', '无此锚点'), ('<label for="gone">名称</label>', '失效控件引用'),
                            ('<img src="https://cdn.invalid/pic.jpg">', '外链'),
                            ('<style>body{background:url(https://cdn.invalid/pic.jpg)}</style>', '外链'),
                            ('<script>fetch("https://cdn.invalid/api")</script>', '外链'),
                            ('<script>new Image().src = new URL("https://cdn.invalid/pic.jpg")</script>', '外链'),
                            ('<img src="//cdn.invalid/pic.jpg">', '相对地址'),
                            ('<img src="../../outside.svg">', '越过项目边界'),
                            ('<script type="module">import "./missing.js"</script>', 'missing.js')):
            with self.subTest(html=bad):
                page.write_text(bad, encoding='utf-8')
                self.project(*args, reject=reason)

    def test_host(self):
        from pds_links import Site

        self.init()
        web = '''<link rel="icon" href="/favicon.ico">
<style>@font-face{font-family:Demo;src:url("https://cdn.invalid/font.woff2")}</style>
<img src="https://cdn.invalid/pic.jpg"><script>fetch("https://cdn.invalid/cover.png")</script>
<form action="/api/orders"><a href="/orders/123">订单</a><a href="#">返回</a></form>'''
        for folder in ('src', 'dist', 'coverage'):
            (self.app/folder).mkdir()
        (self.app/'coverage/index.html').write_bytes(b'<img src="missing.png">')
        self.project('check', '--entry', 'coverage/index.html', reject='missing.png')
        project = self.app/'src/index.html'
        project.write_text('<link rel="stylesheet" href="../design/index.css"><body class="pds" data-pds-project="docs">'
                           +web+'<script type="module" src="../design/index.js"></script>', encoding='utf-8')
        self.project('check', '--entry', 'src/index.html', reject='favicon.ico')
        (self.app/'favicon.ico').write_bytes(b'icon')
        dist = self.app/'dist'
        page = dist/'index.html'
        page.write_text(web+'<div id="app"></div><script type="module" src="/main.js"></script>', encoding='utf-8')
        default = json.loads(self.project('check'))
        self.assertEqual(default['businessPages'], ['src/index.html'])
        project.write_text(read(project)+'<a href="#gone">详情</a>', encoding='utf-8')
        self.project('check', reject='无此锚点')
        script = dist/'main.js'
        script.write_bytes(b'import {render} from "react-dom/client"; import(chunk); new URL("./base.js", import.meta.url);')
        args = ('check', '--profile', 'host', '--web-root', 'dist', '--entry', 'dist/index.html')
        self.project(*args, reject='favicon.ico')
        (dist/'favicon.ico').write_bytes(b'icon')
        data = json.loads(self.project(*args))
        self.assertIn('react-dom/client', str(data['deferred']))
        self.assertEqual(data['businessPages'], ['dist/index.html'])
        for report in (default, data):
            self.assertRegex(report['remaining'], '已配置.*可.*checkGeometry')
        with self.assertRaisesRegex(ValueError, '外链'):
            Site(self.app, profile='project', protected=(page,)).inspect(page)
        script.write_bytes(b'import "./missing.js";')
        self.project(*args, reject='missing.js')
        for src in ('/../design/icons.svg', '/%2e%2e/design/icons.svg', '//cdn.invalid/pic.jpg'):
            page.write_text(f'<img src="{src}">', encoding='utf-8')
            self.project(*args, reject='相对地址' if src.startswith('//') else '越过项目边界')

    def test_case_scope(self):
        self.init('button,field,effect-52')
        field = self.project('render', 'field', '--props', '{"label":"检索","ident":"q"}')
        switch = self.project('render', 'effect-52', '--props', '{"label":"更新资料"}')
        page = self.app/'index.html'
        (self.app/'cover.jpg').write_bytes(b'cover')

        def check(css, body):
            page.write_text(f'''<link rel="stylesheet" href="design/index.css"><style>{css}</style>
<body class="pds" data-pds-project="docs"><main>{body}<img class="hero" src="cover.jpg" alt="封面"></main>
<script type="module">import {{mount}} from "./design/index.js";mount(document);</script></body>''', encoding='utf-8')
            return json.loads(self.project('check'))

        controls = field+switch
        overrides = '.pds-switch-track{width:62px}.pds-search{background:#eee}'
        good = check('', controls+'<template><h2>标题<br>换行</h2></template>')
        self.assertFalse(good['warnings'])
        self.assertIn('U41', {item['id'] for item in good['manual']})
        self.assertNotIn('U52', good['ran'])
        bad = check(overrides, controls+'<h2>标题<br>换行</h2>')
        self.assertTrue(bad['ok'])
        self.assertEqual(bad['status'], 'warning')
        self.assertLessEqual({'U30', 'U33', 'U34'}, {item['id'] for item in bad['warnings']})
        self.assertLessEqual({'U30', 'U33', 'U34'}, set(bad['ran']))
        self.assertEqual(json.loads(self.project('check'))['ran'], bad['ran'])
        self.assertFalse(check('@media(forced-colors:active){'+overrides+'}', controls)['warnings'])

    def test_theme_images(self):
        from pds_review import VISUAL_NOTE
        from pds_session import EDGES

        self.app.mkdir()
        page = self.app/'index.html'
        chart = '<figure><svg class="hills" role="img" aria-label="收支趋势"><path d="M0 5L8 2"/></svg></figure>'

        def check(css, content=chart):
            page.write_text(f'<style>{css}</style><body data-theme="custom">{content}</body>', encoding='utf-8')
            return query('check', '--project', self.app, '--profile', 'offline', '--entry', page.name)

        good = check('[data-theme=custom] .hills{fill:currentColor}')
        self.assertLessEqual({'U41', 'U42'}, {item['id'] for item in good['manual']})
        self.assertFalse({'U24', 'U41', 'U42'} & set(good['ran']))
        self.assertEqual(good['level'], 'static-only')
        self.assertLess(list(good).index('remaining'), list(good).index('manual'))
        # 有手测项不等于本轮在做整页。同一份页面不因加 --page 改写静态检查结果。
        self.assertNotIn('visual', good)
        self.assertEqual(good['remaining'].count('--page'), 1)
        self.assertIn('局部修改', good['remaining'])
        full = query('check', '--project', self.app, '--profile', 'offline', '--entry', page.name, '--page')
        for cue in (VISUAL_NOTE, EDGES):
            self.assertNotIn(cue, good['remaining'])
            self.assertEqual(full['remaining'].count(cue), 1)
        self.assertEqual(full['visual']['independent'], 'unverified')
        for key in ('ran', 'manual', 'warnings'):
            self.assertEqual(full[key], good[key])
        self.assertFalse(good['warnings'])
        filters = {'body[data-pds-theme="dark"] .hills': 'grayscale(1)',
                   'body[data-pds-theme="neutral"] .hills': 'grayscale(1)',
                   '[data-theme=custom] figure': 'grayscale(100%)', 'img': 'grayscale(1.0)',
                   'figure': 'saturate(0%)', 'body': 'saturate(0)', 'html': 'saturate( 0.0% )'}
        result = check(''.join(f'{s}{{filter:{v}}}' for s,v in filters.items()), chart+'<img alt="封面">')
        self.assertTrue(result['ok'])
        self.assertIn('U41', result['ran'])
        self.assertEqual([(w['id'], w['at']) for w in result['warnings']], [('U41', s) for s in filters])
        self.assertFalse(check('[data-theme=custom] .other, .hills:hover{filter:grayscale(1)}'
                               '[data-theme=custom] .hills{filter:saturate(.8)}',
                               chart+'<aside class="other"></aside><svg data-icon="save" style="filter:grayscale(1)"></svg>')['warnings'])
        self.assertFalse(check('body{filter:grayscale(1)}', '<svg class="icon"></svg>'
                               '<svg stroke="currentColor"></svg><svg fill="currentColor"></svg>'
                               '<svg data-icon="save"></svg><img alt="灰度作品">'
                               '<button disabled><svg></svg></button><svg aria-label="黑白作品"></svg>')['warnings'])

    def test_scope_and_css_parser(self):
        from build import scope_css

        selector = '.a:is(.b,.c),/* , */[data-name="a,b"],.tab:has(input,button)'
        rule = '{content:"x,};/* literal */";color:red}'
        animation = '@keyframes pulse{from{opacity:0}to{opacity:1}}'
        scoped = scope_css('@supports (display:grid){@media (width>400px){'+selector+rule+'}}'+animation)
        self.assertEqual(scoped.count(':where(.pds[data-pds-project]'), 3)
        for part in ('.a:is(.b,.c)', '[data-name="a,b"]', '.tab:has(input,button)', rule, animation):
            self.assertIn(part, scoped)
        gate = 'html:not([data-pds-focus=pointer],[data-pds-focus=quiet])'
        self.assertIn(gate+' :where(.pds[data-pds-project]', scope_css(gate+' .pds .pds-input:focus{outline:auto}'))
        self.init('button,field,effect-08')
        css = read(self.app/'design/index.css')
        self.assertIn('.pds[data-pds-project="docs"]', css)
        self.assertNotIn('.pds[data-pds-project]', css)
        self.assertNotRegex(css, r'\.pds-(demo|studio|catalog|reference|anchor-preview|material-reference|layout-sample)\b')

    def test_documents(self):
        system = json.loads(read(DIST/'system.json'))
        catalog = json.loads(read(DIST/'catalog.json'))
        portable = json.loads(read(DIST/'portable.json'))
        self.assertEqual(system['version'], catalog['version'])
        self.assertEqual(set(system['themes']), {'clay', 'dark'})
        self.assertEqual(system['project']['theme'], 'clay')
        self.assertEqual({row['id']: row['portable'] for row in catalog['cases']}, portable)
        self.assertLessEqual({f'effect-{i:02d}' for i in range(1, 74)}, set(portable))
        handbook = read(SYSTEM/'index.html')
        for token, spec in system['tokens'].items():
            self.assertIn(f'data-pds-token-value="{token}">{escape(spec["value"])}</code>', handbook)
        for chapter in catalog['chapters']:
            self.assertIn('动效演示台-v1/index.html#'+chapter['id']+'"', handbook)
        guide = read(SYSTEM/'经验与纠错.md')
        records = json.loads(read(SYSTEM/'source/lessons.json'))['feedbackRecords']
        self.assertEqual({r['id'] for r in records}, set(system['feedback']))
        for row in records:
            key = row['id']
            with self.subTest(case=key):
                self.assertEqual(guide.count('#### '+key+' '), 1)
                self.assertIn('id="'+key+'"', handbook)
                for field in ('problem', 'fix', 'check'):
                    self.assertEqual(system['feedback'][key][field], row[field])
                    self.assertIn(row[field], guide)
        case = json.loads(cli('brief', 'U33'))
        self.assertIn(system['feedback']['U33']['fix'], case['feedback'])
        self.assertIn('effect-09', {r['id'] for r in json.loads(cli('search', '导出'))['results']})
        summary = cli('describe', '--summary', 'field', 'select', '--compact')
        self.assertNotIn('\n', summary.rstrip())
        self.assertEqual([row['id'] for row in json.loads(summary)['materials']], ['field', 'effect-08'])

    def test_site_brand(self):
        from project import project_entries, reference_page
        from pds_markup import icon
        lab = ROOT/'动效演示台-v1'
        for page in (SYSTEM/'index.html', lab/'index.html', lab/'comparison.html',
                     SYSTEM/'design/reference.html', lab/'design/reference.html'):
            text = read(page)
            logo = ('../' if page.parent in (SYSTEM, lab) else '../../')+'首页/common-tone.svg'
            self.assertIn(f'<link rel="icon" href="{logo}"', text, page)
            self.assertIn(logo, text.split('class="pds-site-brand"', 1)[1].split('</a>', 1)[0], page)
        entry = project_entries(SYSTEM/'design/project.json')
        site = json.loads(entry['navigation_bytes'])
        del site['logo']
        entry['navigation_bytes'] = json.dumps(site).encode()
        legacy = reference_page(entry, SYSTEM/'design')
        self.assertIn('<link rel="icon" href="data:,">', legacy)
        self.assertIn('<title>项目基准 · handbook</title>', legacy)
        self.assertIn(icon('layers'), legacy.split('class="pds-site-brand"', 1)[1].split('</a>', 1)[0])
        self.init()
        for name in OUTPUTS:
            self.assertNotIn('common-tone.svg', read(self.app/name), name)

    def test_task_queries(self):
        handbook = read(SYSTEM/'index.html')
        for key,option in [('guide-brief','--compose'), ('guide-list','--list')]:
            command = unescape(handbook.split(f'<pre id="{key}">', 1)[1].split('</pre>', 1)[0])
            self.assertEqual(shlex.split(command), ['python3', '-B', CLI, 'brief', option])
            self.assertIn(f'data-studio-copy="{key}"', handbook)
        for name in ('README.md', 'README.en.md'):
            doc = read(ROOT/name)
            self.assertIn(CLI+' brief "工单列表" --compact', doc)
            self.assertIn(CLI+' build --project ../my-project --add select', doc)
            self.assertIn('个人设计系统/材料采用.md#找回原构建', doc)

        def ids(rows):
            return {row['id'] for row in rows}

        phrase_legacy = '工单列表与批量选择'
        data = query('brief', phrase_legacy)
        self.assertLessEqual({'table', 'effect-53'}, ids(data['materials']))
        self.assertLessEqual({'G02', 'C06'}, data['review'].keys())
        self.assertLessEqual({'U37', 'U47'}, data['retest'].keys())
        self.assertIn('高频办公', data['business'])
        self.assertFalse(data['pages'])
        for phrase in ('工单列表，批量选择', '工单列表 批量选择', '工单列表以及批量选择'):
            variant = query('brief', phrase)
            for key in ('materials', 'review', 'retest', 'business', 'pages'):
                self.assertEqual(variant[key], data[key], (phrase, key))
        for phrase, required, rule in [('工单列表', {'table'}, 'G02'),
                                       ('做一个带筛选的后台工单页面', {'field'}, 'C05'),
                                       ('工单列表和筛选抽屉', {'table', 'effect-01'}, 'G02')]:
            result = query('brief', phrase, '--compact')
            self.assertLessEqual(required, ids(result['materials']), phrase)
            self.assertFalse(result['pages'])
            self.assertIn(rule, result['review'])
            if 'table' in required:
                self.assertIn('U37', result['retest'])
        self.assertLessEqual({'table', 'effect-53'}, ids(query('search', phrase_legacy)['results']))
        for term in ('主次按钮', '只替换主次按钮'):
            local = query('brief', term)
            self.assertIn('button', ids(local['materials']), term)
            self.assertIn('G03', local['review'], term)
            self.assertNotIn('G02', local['review'], term)
            self.assertNotIn('U50', local['retest'], term)
        self.assertIn('U24', query('brief', '首屏')['retest'])
        ledger = query('brief', '个人记账应用 月度收支汇总 支出分类 趋势图')
        self.assertIn('G02', ledger['review'])
        self.assertFalse(ledger['pages'])
        self.assertEqual(set(query('brief', '样板 刻度')['pages']), {'刻度'})
        # 强调与并看都不预选版式。只有明确取用网格时才给出它的实现。
        emphasis = ('突出主要结果', '并列比较', '主次引导', '视觉权重')
        for term in (*emphasis, '概览', '数据概览'):
            result = query('brief', term)
            if term in emphasis:
                self.assertIn('G02', result['review'], term)
                self.assertIn('U50', result['retest'], term)
            self.assertNotIn('effect-12', ids(query('search', term)['results']), term)
            self.assertNotIn('effect-12', ids(result['materials']), term)
        self.assertIn('effect-12', ids(query('brief', '网格')['materials']))
        self.assertEqual(ids(query('brief', '12')['materials']), {'effect-12'})
        self.assertEqual(ids(query('brief', '08')['materials']), {'effect-08'})
        self.assertEqual(ids(query('search', 'drag and drop')['results']), {'effect-55'})
        self.assertFalse(query('search', '工、与、an、stable research')['results'])
        menu = query('describe', 'select', 'dropdown', '--summary')['materials']
        self.assertEqual([r['render'] for r in menu], ['select', 'dropdown'])
        layout, table = query('describe', 'page-layouts', 'table', '--example')
        self.assertNotIn('describe 12', layout['contract']['boundary'])
        self.assertIn('data-pds-sidebar', query('describe', '侧栏')['contract']['boundary'])
        wide = query('brief', '大屏适配')
        self.assertIn('page-layouts', ids(wide['materials']))
        self.assertIn('G02', wide['review'])
        self.assertIn('data-pds-fit=', layout['example'])
        self.assertIn('pds-columns', layout['example'])
        self.assertIn('data-pds-table', table['example'])

    def test_compose(self):
        from pds_session import author_check
        first = json.loads(cli('brief', '--compose'))
        self.assertNotIn(author_check(), str(first))
        self.assertTrue(first['method'].strip())
        self.assertIn('--commission', first['next'])
        self.assertNotIn('page-layouts', str(first))
        self.assertNotIn('data-pds-fit', str(first))
        self.assertEqual(set(first), {'method', 'next'})
        for args in [('--compose', 'A'), ('--compose', '--compose'), ('--compose', '--list'),
                     ('--compose', '--commission'), ('--commission', '--commission'),
                     ('--commission', '--pick', 'button'), ('按钮', '--commission')]:
            with self.subTest(args=args):
                cli('brief', *args, stdin='', reject='invalid-argument')
        for other in (query('brief', '--list'), query('brief', '--pick', 'button'),
                      query('brief', '按钮'), query('describe', 'button'), query('review')):
            self.assertTrue({'method', 'request'}.isdisjoint(other))

    def test_commission(self):
        from pds_session import author_check
        fields = dict(idea='围绕“初稿”与“改稿”的差异组织阅读。\n保留读者定位的那一句。',
                      task='读完 "A&B" 后可以返回原处。\n只读 C:\\资料 甲\\正文.txt，使用 ../工具包，仅写 ../交付。')
        source = json.dumps(fields, ensure_ascii=False)
        result = json.loads(cli('brief', '--commission', stdin=source))
        self.app.mkdir()
        (self.app/'DESIGN.md').write_text('仅保留在项目内的说明', encoding='utf-8')
        self.assertEqual(json.loads(self.project('brief', '--commission', stdin=source)), result)
        for value in fields.values():
            self.assertEqual(result['request'].count(value), 1)
            self.assertNotIn(value, result['next'])
        self.assertLess(result['request'].index(fields['idea']), result['request'].index(fields['task']))
        self.assertLess(result['request'].index(fields['task']), result['request'].index('page-layouts'))
        self.assertIn('data-pds-fit', result['request'])
        check = author_check()
        self.assertEqual(result['request'].count(check), 1)
        self.assertLess(result['request'].index('完整视口'), result['request'].index(check))
        self.assertNotIn('<!-- pds:', result['request'])
        self.assertNotIn(check, result['next'])
        self.assertTrue(result['next'].strip())
        self.assertEqual(set(result), {'request', 'next'})
        for bad in ('', '{', '[]', '{}', '{"task":"原题"}', '{"idea":"构思"}', '{"idea":1,"task":"原题"}',
                    '{"idea":"甲","task":"  "}', '{"idea":"  ","task":"原题"}',
                    '{"idea":"甲","task":"原题","answers":"勿外传"}', '{"idea":"甲","idea":"乙","task":"原题"}'):
            with self.subTest(bad=bad):
                message = cli('brief', '--commission', stdin=bad, reject='invalid-input-or-dependency')
                self.assertIn('--commission', message)

    def test_knowledge_queries(self):
        from pds_knowledge import validate
        from pds_local import marked
        from pds_session import author_check, page_guidance

        # 旧整页入口共用根指引。普通检索和分组取材不能触发整页复核。
        guide = read(ROOT/'AGENTS.md')
        note = marked(marked(guide, 'rules')[1], 'brief')[1]
        before, body, after = marked(note, 'author-check')
        check = author_check()
        self.assertEqual(guide.count(check), 1)
        self.assertEqual(body.strip(), check)
        self.assertNotIn(check, str(query('review')))
        for args in [(), ('整页',), ('样板 刻度',)]:
            rules = query('brief', *args)['rules']
            self.assertEqual(rules, [(before + body + after).strip()])
            self.assertEqual(rules[0].count(check), 1)
            self.assertNotIn('<!-- pds:', rules[0])
        for term in ('按钮', '工单列表', '整页中的按钮'):
            local = query('brief', term)
            self.assertEqual(local['rules'], [])
            self.assertNotIn(check, str(local))

        menu = query('brief', '--list')
        self.assertNotIn('data-pds-fit', str(menu))
        self.assertEqual(menu['visual'], page_guidance())
        self.assertNotIn(check, str(menu))
        self.assertEqual(query('brief', '--list', '整页'), menu)
        for group in ('构图', '创作', '控件'):
            options = query('brief', '--list', group)
            self.assertNotIn('visual', options)
            self.assertNotIn(check, str(options))
        layout, = query('brief', '--pick', 'page-layouts')['picks']
        self.assertIn('data-pds-fit', layout['text'])
        self.assertCountEqual(menu['groups'], ['创作', '任务', '空间动效', '细节', '控件', '组合', '动效'])
        self.assertEqual(menu['options'], query('brief', '--list', '构图')['options'])
        self.assertCountEqual([item['id'] for item in menu['options']],
                              ['结果与依据', '总量与构成', '并列比较', '连续阅读', '多种找法'])
        for item in menu['options']:
            self.assertEqual(set(item), {'id', 'when'})
            self.assertTrue(item['when'].strip())
        request = ['总量与构成', '连续阅读']
        picked = query('brief', '--pick', *request, request[0])
        self.assertEqual([row['id'] for row in picked['picks']], request)
        for row in picked['picks']:
            self.assertTrue(row['text'].strip())
            self.assertNotIn(row['text'], str(menu))
        self.assertNotIn('visual', picked)
        self.assertNotIn(check, str(picked))
        comparison, grid = query('brief', '--pick', '并列比较', '便当盒网格', '12')['picks']
        self.assertNotEqual(comparison.get('material'), 'effect-12')
        self.assertEqual(grid['material'], 'effect-12')
        variants = query('brief', '--pick', 'select', 'dropdown')['picks']
        self.assertEqual([row['render'] for row in variants], ['select', 'dropdown'])
        field, named = query('describe', 'field', '输入与搜索')
        self.assertEqual(named['id'], field['id'])
        self.assertIn('G03', field['review'])
        self.assertIn('U34', field['retest'])
        for key in ('review', 'retest'):
            self.assertEqual(named[key], field[key])
        batch, = query('brief', '--pick', '批量选择')['picks']
        self.assertLessEqual({'U37', 'U47'}, batch['retest'].keys())
        self.assertEqual(set(batch['materials']), {'table', 'effect-53'})
        cli('brief', '--pick', request[0], '不存在的用途', reject='不存在的用途')
        catalog = json.loads(read(DIST/'catalog.json'))
        catalog['knowledge']['构图']['结果与依据']['aliases'] = ['连续阅读']
        with self.assertRaisesRegex(ValueError, '连续阅读'):
            validate(json.loads(read(DIST/'system.json')), catalog)

    def test_motion_queries(self):
        scenes = query('brief', '--list', '动效')
        early = query('brief', '--list', '空间动效')
        self.assertFalse(scenes.get('options') or early.get('options'))
        self.assertEqual(len(scenes['groups']), 8)
        self.assertCountEqual(early['groups'], ['同屏安排', '浏览与切换', '对照', '连续展开', '滚动定位'])

        def uses(groups):
            options = query('brief', '--list', ','.join(groups))['options']
            return [item['id'] for item in options]

        all_uses = uses(['动效全部'])
        self.assertCountEqual(all_uses, [f'{i:02}' for i in range(1, 74)] + ['select'])
        self.assertLess(set(all_uses), set(uses(['全部'])))
        self.assertCountEqual(uses(scenes['groups']), all_uses)
        self.assertCountEqual(uses(scenes['groups'] + early['groups']), all_uses)
        picked = query('brief', '--pick', *all_uses)['picks']
        for row in picked:
            self.assertEqual(row['material'], 'effect-' + ('08' if row['id'] == 'select' else row['id']))
            self.assertTrue(row['text'].strip())
        self.assertEqual([row['id'] for row in picked], all_uses)
        early_uses = uses(early['groups'])
        self.assertNotIn('12', early_uses)
        self.assertIn('12', uses(['组织内容']))
        self.assertLess(set(early_uses), set(all_uses))

    def test_offline_kit(self):
        from check_docs import delivery_archive, delivery_entries, delivery_guides, inventory, package_current, target
        from pds_local import marked

        version = json.loads(read(DIST/'release.json'))['version']
        self.assertEqual(target().name, f'Personal-Design-System-{version}.zip')
        entries = delivery_entries(inventory(), delivery_guides())
        package = delivery_archive(entries)
        self.assertTrue(package_current(package, entries))
        with ZipFile(package) as archive:
            self.assertEqual(sorted(archive.namelist()), sorted(entries))
            self.assertEqual({name.split('/')[0] for name in entries}, {'Personal-Design-System'})
            archive.extractall(self.root)
        kit = self.root/'Personal-Design-System'
        self.assertFalse((kit/SYSTEM.name/'build.py').exists())
        self.assertFalse((kit/SYSTEM.name/'source').exists())
        for suffix in ('.md', '.en.md'):
            name, tutorial = 'README'+suffix, 'TUTORIAL'+suffix
            with self.subTest(guide=name):
                guide, lessons = read(kit/name), read(kit/tutorial)
                self.assertIn('py -3', guide)
                self.assertIn('python3 -B '+CLI+' brief --compose', guide)
                self.assertIn('](AGENTS.md)', guide)
                self.assertIn(f']({tutorial})', guide)
                self.assertIn(f']({tutorial}#', guide)
                self.assertIn(f']({name})', lessons)
                for example in ('example ledger', '<details>', 'brief "工单列表" --compact',
                                'build --project ../my-project --add select', 'inline --project ../my-project'):
                    self.assertNotIn(example, guide)
                    self.assertIn(example, lessons)
                # Keep every localized project example without bringing source-only sections along.
                original = marked(read(ROOT/name), 'tutorial')[1]
                self.assertEqual(re.findall(r'<summary>.*?</summary>', lessons),
                                 re.findall(r'<summary>.*?</summary>', original))
        for args in [('U33',), ('整页',), ('--compose',),
                     ('--list',), ('--list', '构图'), ('--pick', '总量与构成', 'select', '批量选择')]:
            self.assertEqual(cli('brief', *args, library=kit, script=WORKBUDDY), cli('brief', *args))
        source = json.dumps(dict(idea='让通读与对照发生在同一位置', task='只读原稿，写入新目录'), ensure_ascii=False)
        self.assertEqual(cli('brief', '--commission', library=kit, script=WORKBUDDY, stdin=source),
                         cli('brief', '--commission', stdin=source))
        self.init('button', library=kit)
        self.assert_delivery()
        examples = json.loads(cli('example', library=kit))['examples']
        self.assertEqual(set(examples), {'approval', 'ledger', 'proofread', 'reorder'})
        for key, title in examples.items():
            with self.subTest(example=key):
                dest = self.root/title
                cli('example', key, dest, library=kit)
                self.assertIn(read(ROOT/'LICENSE').strip(), read(dest/'index.html'))
                check = cli('check', '--project', dest, '--profile', 'offline', '--entry', 'index.html', library=kit)
                self.assertFalse(json.loads(check)['warnings'])

        # 损坏的包不能把新配置写进已有项目，也不能悄悄重建自己的文件。
        runtime = kit/SYSTEM.name/'dist/runtime.js'
        runtime.write_bytes(b'// damaged')
        self.settings(materials=['button', 'table'])
        before = snapshot(self.app)
        self.project('build', library=kit, reject='dist/runtime.js')
        self.assertEqual(runtime.read_bytes(), b'// damaged')
        self.assertEqual(snapshot(self.app), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
