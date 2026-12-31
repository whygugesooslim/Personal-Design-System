"""Verify sources, manage installed projects and assemble the two library previews."""
from pathlib import Path
import hashlib
import html
import json
import os
import re

from pds_local import absolute, apply_files, boundary, file_bytes, inside, local_file, local_url
from pds_compile import (CORE_CSS, RUNTIME_IMPORT, RUNTIME_EXPORT, compile_materials, control_geometry,
                         delivery_files, effect_names, entry_dependencies, entry_sources, inline_entries,
                         material_files, material_selection, script_body, theme_values)

ROOT = Path(__file__).resolve().parent
DIST = ROOT/'dist'
CONFIG = 'design/project.json'
RUNTIME_FILES = ('design/index.css', 'design/index.js', 'design/index.d.ts', 'design/icons.svg', 'design/LICENSE')
CORE_FILES = (*CORE_CSS, 'runtime.js', 'index.d.ts', 'icons.svg', 'system.json', 'release.json', 'portable.json')
PREVIEW_FILES = ('check-geometry.js', 'foundation-preview.css', 'foundation-preview.js', 'feedback-preview.js')
GENERATORS = ('pds_compile.py', 'pds_markup.py')
TOOLS = ('project.py', *GENERATORS, 'foundation_examples.py', 'pds_local.py', 'pds_links.py',
         'pds_review.py', 'pds_check.py', 'pds_intent.py', 'pds_knowledge.py', 'pds_discovery.py',
         'pds_session.py')
CONFLICT_HINT = ('先备份冲突文件或同名目录，把定制迁入业务代码或配置，勿改 files 散列。'
                 '优先从项目历史恢复原文件。没有原文件时，确认版本和指纹匹配的库能补回后，才移出冲突项。')
BUILD_CONFLICT_HINT = CONFLICT_HINT+'在项目原库重试 build，保留原有的 --add 参数。'


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode('utf-8')


class VersionMismatch(ValueError):
    code = 'version-mismatch'


def valid_release(record):
    return (isinstance(record, dict) and set(record)=={'version', 'revision'}
            and all(isinstance(v, str) and v.strip() for v in record.values()))


def library_release():
    release = load_json(inside(ROOT, DIST/'release.json'))
    if not valid_release(release):
        raise ValueError('dist/release.json 缺少有效的版本或构建标识。')
    return release


def implementation_revision(system, portable):
    """Fingerprint the complete set of adoptable materials and their generators."""
    from pds_review import stamp

    effects = {key: (item['css'], item['js'], item['factory'], effect_names(item),
                     {alias: v['factory'] for alias, v in item.get('variants', {}).items()})
               for key, item in portable.items()}
    foundations = {item['id']: (item.get('effect'), 'sampleProps' in item,
                   [(c['render'], c.get('factory'), c.get('aliases', []))
                    for c in item.get('controls', []) if 'render' in c]) for item in system['foundations']}
    return stamp(dict(
        assets={k:v for k,v in system['fingerprints'].items() if k not in PREVIEW_FILES},
        license=license_text(), defaults=load_json(inside(ROOT, ROOT/'templates/project.json')),
        themes=list(system['themes'].items()), project=system['project'],
        tokens={k:(t['value'], t['kind'], t.get('heightRatio')) for k,t in system['tokens'].items()},
        effects=effects, foundations=foundations,
        generators={name:inside(ROOT, ROOT/name).read_text(encoding='utf-8') for name in GENERATORS}))


def check_toolkit(release):
    from pds_review import stamp
    system = load_json(DIST/'system.json')
    catalog = load_json(DIST/'catalog.json')
    if not release['version'] == system['version'] == catalog['version']:
        raise ValueError('工具包版本不一致')
    portable = load_json(DIST/'portable.json')
    css, js = material_files(portable)
    for name in (*CORE_FILES, *PREVIEW_FILES, *css, *js):
        if name.endswith('.json'):
            continue
        text = inside(DIST, DIST/name).read_text(encoding='utf-8')
        if stamp(text) != system['fingerprints'].get(name):
            raise ValueError('工具包文件与构建指纹不符：dist/'+name)
    if ({c['id']:c['portable'] for c in catalog['cases']} != portable or
            implementation_revision(system, portable) != release['revision']):
        raise ValueError('工具包与业务实现指纹不符')


def ensure_current():
    """Source checkouts must be rebuilt explicitly. Extracted toolkits have no build.py."""
    source = inside(ROOT, ROOT/'build.py').is_file()
    hint = ('请在库根运行 python3 -B 工具/check_docs.py --rebuild。' if source
            else '请重新解压完整的开发工具包。')
    try:
        for name in (*CORE_FILES, 'catalog.json'):
            if not inside(ROOT, DIST/name).is_file():
                raise ValueError('缺少 dist/'+name)
        release = library_release()
        if source:
            from build import query_snapshot
            _, stale = query_snapshot()
            if stale:
                raise ValueError('生成文件已过期：'+'、'.join(map(str, stale[:4])))
        else:
            check_toolkit(release)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError) as error:
        raise ValueError(f'{error}。{hint}') from error
    return release


def project_config(config_path):
    path = absolute(config_path)
    if path.name != 'project.json' or path.parent.name != 'design':
        raise ValueError('只接受项目 design/project.json。')
    root = boundary(path.parents[1])
    return inside(root, root/CONFIG)


def validate_config(config, *, preview=False):
    fields = {'id', 'baseline', 'density', 'theme', 'tokens', 'materials', 'assets'}
    optional = 'navigation' if preview else 'files'
    if not isinstance(config, dict) or config.keys()-fields-{optional, 'palette'}:
        raise ValueError('design/project.json 包含不支持的字段，请核对项目版本。')
    if missing := fields - config.keys():
        raise ValueError('design/project.json 缺少字段：'+'、'.join(sorted(missing)))
    if not isinstance(config.get('id'), str) or not re.fullmatch(r'[a-z][a-z0-9-]*', config['id']):
        raise ValueError('项目 id 使用小写字母、数字和连字符。')
    if not isinstance(config.get('materials'), list) or not all(isinstance(i, str) for i in config['materials']):
        raise ValueError('materials 须为材料 ID 列表。')
    if not isinstance(config['tokens'], dict):
        raise ValueError('项目的 tokens 须为 JSON 对象。')
    palette = config.get('palette', {})
    if not isinstance(palette, dict) or not all(isinstance(row, dict) for row in palette.values()):
        raise ValueError('palette 须按颜色用途登记浅色与深色值。')
    baseline = config.get('baseline')
    if preview:
        if not isinstance(baseline, dict) or set(baseline) != {'version'}:
            raise ValueError('库内预览只需指定 baseline.version。')
    elif not valid_release(baseline):
        raise ValueError('项目须在 baseline 中固定 version 和 revision。')


def installed_config(path):
    raw = file_bytes(path.parents[1], CONFIG)
    if not raw:
        raise ValueError('找不到有效的 design/project.json。')
    config = json.loads(raw)
    validate_config(config)
    files = config.get('files')
    if (not isinstance(files, dict) or set(files) != set(RUNTIME_FILES)
            or not all(isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) for v in files.values())):
        raise ValueError('design/project.json 的 files 路径或摘要无效，请从项目历史核对原配置。')
    return config, raw


def source_hint(baseline):
    return (f"可继续查询和检查。生成前先查本地库、缓存和 output/delivery/Personal-Design-System-{baseline['version']}.zip，"
            "核对 version 和 revision。缺少原库时见 个人设计系统/材料采用.md#找回原构建。"
            "若要换版，用 upgrade --project 项目目录 预演。")


def require_release(config, release):
    baseline = config['baseline']
    if not valid_release(baseline):
        raise ValueError('项目须在 baseline 中固定 version 和 revision。')
    if baseline != release:
        raise VersionMismatch(f"项目 {baseline['version']}（{baseline['revision']}），"
                              f"当前库 {release['version']}（{release['revision']}），来源不符。"+source_hint(baseline))


class Project:
    """Keep the project's recorded source separate from the current library."""
    def __init__(self, config_path):
        self.path = project_config(config_path)
        self.root = self.scope = self.path.parents[1]
        self.base = DIST
        self.config, self.raw = installed_config(self.path)
        self.release = ensure_current()
        self.system = load_json(inside(self.base, self.base/'system.json'))

    @property
    def selected(self):
        return material_selection(self.system, self.config['materials'])

    @property
    def same_source(self):
        return self.config['baseline'] == self.release

    def notice(self):
        if self.same_source:
            return {}
        return dict(baseline=self.config['baseline'], library=self.release,
                    notice='当前库与项目固定的来源不同。材料说明和检查规则来自当前库，项目来源未变。')


def license_text():
    return inside(ROOT.parent, ROOT.parent/'LICENSE').read_text(encoding='utf-8')


def validate_assets(root, folder, assets):
    if not isinstance(assets, dict):
        raise ValueError('assets须按角色登记。')
    for role, entry in assets.items():
        if not isinstance(entry, dict) or not entry.get('path'):
            raise ValueError('素材角色缺少本地path：' + role)
        extra = sorted(set(entry) - {'path', 'crop', 'description'})
        if extra:
            raise ValueError(f'素材角色 {role} 含未支持字段：{"、".join(extra)}（仅支持 path、crop、description）')
        if not local_file(root, folder, entry['path']).is_file():
            raise ValueError('素材不存在：' + role)


def project_entries(config_path, *, candidate=None, project=None):
    path = project_config(config_path)
    folder = path.parent
    root = folder.parent
    preview = candidate is None and project is None and root in (ROOT, ROOT.parent/'动效演示台-v1')
    if preview:
        config = load_json(path)
        validate_config(config, preview=True)
        release = library_release()
        if config['baseline']['version'] != release['version']:
            raise VersionMismatch('库内预览版本与当前构建不符。')
        root = ROOT.parent
    elif candidate is not None:
        config = candidate
        validate_config(config)
        release = library_release()
        require_release(config, release)
    else:
        project = project or Project(path)
        if project.path != path:
            raise ValueError('项目路径与配置不符。')
        config, release = project.config, project.release
        require_release(config, library_release())
    base = inside(ROOT, DIST)
    system = project.system if project else load_json(inside(base, base/'system.json'))
    portable = load_json(inside(base, base/'portable.json'))
    relative = Path(os.path.relpath(base, folder)).as_posix() if preview else None
    shared = compile_materials(base,system,portable,config,relative=relative)
    validate_assets(root, folder, config['assets'])
    license = '' if preview else license_text()
    navigation, navigation_bytes, checker, script = None, b'', None, ''
    if preview:
        navigation, navigation_bytes, checker, script = preview_extras(config, root, folder, base)
    else:
        config = dict(config, materials=shared['materials'])
    css, js = entry_sources(shared, config, system, license, script)
    return {'config': config, 'base': base, 'release': release, 'system': system, 'values': shared['values'],
            'portable': portable, 'css': css, 'js': js,
            'navigation': navigation, 'navigation_bytes': navigation_bytes, 'inspector': checker,
            'license': license}


def preview_extras(config, root, folder, base):
    navigation=config.get('navigation')
    navigation_bytes=b''
    if navigation:
        if set(navigation)!={'source','prefix'}:raise ValueError('navigation需要source与prefix')
        navigation_bytes=local_file(root, folder, navigation['source']).read_bytes()
        site=json.loads(navigation_bytes)
        links=[site['home'], *(item['href'] for item in site['items'])]
        if site.get('logo'):
            links.append(site['logo'])
        for link in links:
            url_path = local_url(navigation['prefix'] + local_url(link))
            inside(root, folder/url_path.split('#')[0].split('?')[0])
    # Single-page clients may still use the first installed global alias.
    js = 'if (typeof window !== "undefined") window.PersonalDesign ??= PersonalDesign;\n'
    # Keep the optional inspector outside the bundle graph. Do not hold up mount().
    checker = Path(os.path.relpath(base/'check-geometry.js', folder)).as_posix()
    if not checker.startswith('.'):
        checker = './'+checker
    js += """if (typeof window !== 'undefined') {
  const { hostname, pathname, search } = window.location;
  const inspect = new URLSearchParams(search).get('pds-check');
  if (inspect === '1' || (inspect === null && (
      ['localhost', '127.0.0.1', '[::1]'].includes(hostname) || pathname.endsWith('/design/reference.html')))) {
    const inspector = """ + json.dumps(checker,ensure_ascii=False) + """;
    PersonalDesign.checkReady = import(/* @vite-ignore */ /* webpackIgnore: true */ inspector)
      .then(({installGeometry}) => installGeometry(PersonalDesign),
            error => { console.warn('本地几何自检未加载', error); return false; });
  }
}
"""
    return navigation, navigation_bytes, checker, js


def reference_page(entry, folder):
    config = entry['config']
    name, materials = config['id'], config.get('materials', [])
    release, system = entry['release'], entry['system']
    values, portable = entry['values'], entry['portable']
    density = config.get('density', 'comfortable')
    navigation, navigation_bytes = entry['navigation'], entry['navigation_bytes']
    dev = entry['base']
    relative = Path(os.path.relpath(dev, folder)).as_posix()
    for file in PREVIEW_FILES:
        if not inside(dev, dev/file).is_file():
            raise ValueError('缺少预览文件：'+file)

    def url(file):
        return json.dumps(relative+'/'+file, ensure_ascii=False)
    import foundation_examples as preview
    import pds_markup as ui
    effective=dict(system)
    effective['tokens']={key:{**token,'value':values[key]} for key,token in system['tokens'].items()}
    for key in config.get('palette', {}):
        if key not in effective['tokens']:
            effective['tokens'][key] = dict(kind='color', role=key, value=values[key])
    selected_effects=sum(ident in portable for ident in materials)
    links=[{'label':'基础材料','href':'#foundations'},{'label':'页面与阅读','href':'#page-baseline'}]
    if selected_effects:links.append({'label':'采用效果','href':'#project-materials'})
    links.append({'label':'版本与来源','href':'#project-source'})
    catalog = load_json(inside(dev, dev/'catalog.json')) if selected_effects else None
    search=preview.studio_search('搜索项目基准','搜索颜色、尺寸或控件，如「按钮」')
    if navigation:
        site=json.loads(navigation_bytes)
        nav=preview.site_header(site,prefix=navigation['prefix'],current='项目基准',search=search)
        title=site['brand'] if site.get('logo') else name
        favicon=preview.site_favicon(site,navigation['prefix'])
    else:
        nav=ui.page_header(links,home='#foundations',brand='项目设计基准',search=search)
        title=name
        favicon='<link rel="icon" href="data:,">'
    rail,content=preview.render(effective,catalog=catalog,materials=materials)
    version=html.escape(release['version'])
    metadata=[('项目标识',name),('固定版本',release['version']),('界面密度',density),('采用动效',str(selected_effects)+' 项')]
    rows=''.join(f'<dt>{key}</dt><dd><code>{html.escape(value)}</code></dd>' for key,value in metadata)
    provenance=f'''<section data-studio-view hidden id="project-source">{preview.reference_bar("版本与来源")}
     <dl class="reference-meta">{rows}</dl>
     <a class="studio-inline" href="project.json">查看项目配置{ui.icon("external")}</a></section>'''
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1"><title>项目基准 · {html.escape(title)}</title>
      {favicon}<link rel="stylesheet" href="index.css?v={version}">
      <link rel="stylesheet" href="{html.escape(relative,quote=True)}/foundation-preview.css?v={version}"></head>
      <body class="pds pds-reference-page pds-studio" data-pds-project="{html.escape(name)}">{nav}
       <div class="studio-shell">{rail}<main class="studio-main pds-scroll-region" tabindex="-1">{content}{provenance}</main></div>
       <script type="module">import {{mount}} from "./index.js?v={version}"; import {{mountPreview}} from {url('foundation-preview.js')}; mountPreview(mount);</script>
      </body></html>'''



def compiled_project(path, config, *, project=None):
    """Prepare the exact declaration and outputs together, without touching the host."""
    entry = project_entries(path, candidate=config, project=project)
    files = delivery_files(entry)
    return dict(entry['config'], files=file_hashes(files)), files


def file_hashes(files):
    return {key: digest(data) for key, data in files.items()}


def working_files(root, expected):
    """Missing files can be restored. Preserve edited files and occupied paths."""
    before, missing, conflicts = {}, [], []
    for key in RUNTIME_FILES:
        if inside(root, root/key).is_dir():
            conflicts.append(key)
            continue
        data = before[key] = file_bytes(root, key)
        if data is None:
            missing.append(key)
        elif digest(data) != expected[key]:
            conflicts.append(key)
    return before, missing, conflicts


def project_files(project, candidate):
    config, files = compiled_project(project.path, candidate, project=project)
    if config != project.config:
        files[CONFIG] = json_bytes(config)
    return files


def project_status(root):
    project = Project(boundary(root)/CONFIG)
    config = project.config
    _, missing, conflicts = working_files(project.root, config['files'])
    if conflicts:
        action = BUILD_CONFLICT_HINT
    elif not project.same_source:
        action = source_hint(config['baseline'])
    else:
        command = 'build' if missing or CONFIG in project_files(project, config) else 'check'
        action = f'{command} --project "{project.root}"'
    return dict(project=str(project.root), projectId=config['id'], baseline=config['baseline'],
                library=project.release, changedFiles=conflicts, missingFiles=missing, next=action)


def update_project(project, candidate, *, apply):
    """Build and upgrade use the same preflight, conflict rules and rollback."""
    root, config = project.root, project.config
    before, missing, conflicts = working_files(root, config['files'])
    before[CONFIG] = project.raw
    files = project_files(project, candidate)
    replace = [key for key in files if key not in conflicts and before[key] is not None
               and before[key] != files[key]]
    changed = bool(missing or replace)
    applied = apply and changed and not conflicts
    if applied:
        apply_files(root, before, files)
        if CONFIG in files:
            project.raw = files[CONFIG]
            project.config = json.loads(project.raw)
    return dict(project=str(root), source=config['baseline'], target=project.release, create=missing,
                replace=replace, conflicts=conflicts, changed=changed, applied=applied)


def build(config_path, *, preview=False, project=None, add=()):
    path = project_config(config_path)
    if preview:
        root = path.parents[1]
        if root not in (ROOT, ROOT.parent/'动效演示台-v1'):
            raise ValueError('预览仅供库内手册和演示台使用。')
        entry = project_entries(path)
        files = {'design/index.css': entry['css'].encode(), 'design/index.js': entry['js'].encode(),
                 'design/reference.html': reference_page(entry, path.parent).encode()}
        apply_files(root, {name: file_bytes(root, name) for name in files}, files)
        return entry['release']

    project = project or Project(path)
    if project.path != path:
        raise ValueError('项目路径与配置不符。')
    candidate = project.config
    if add:
        candidate = dict(candidate, materials=[*candidate['materials'], *add])
    report = update_project(project, candidate, apply=True)
    if report['conflicts']:
        raise ValueError('已有本地改动，未覆盖：'+'、'.join(report['conflicts'])+'。'+BUILD_CONFLICT_HINT)
    return dict(project=str(project.root), **candidate['baseline'], materials=project.config['materials'],
                changed=report['changed'])
