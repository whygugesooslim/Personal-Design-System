"""Compile project files and the library's two development previews."""
from graphlib import TopologicalSorter
from pathlib import Path
import hashlib
import html
import json
import os
import re

from pds_local import absolute, apply_files, boundary, file_bytes, inside, local_file, local_url
from pds_markup import theme_picker

ROOT = Path(__file__).resolve().parent
DIST = ROOT/'dist'
CONFIG = 'design/project.json'
RUNTIME_FILES = ('design/index.css', 'design/index.js', 'design/index.d.ts', 'design/icons.svg', 'design/LICENSE')
CORE_CSS = ('tokens.css', 'primitives.css', 'sidebar.css')
CORE_FILES = (*CORE_CSS, 'runtime.js', 'index.d.ts', 'icons.svg', 'system.json', 'release.json', 'portable.json')
PREVIEW_FILES = ('check-geometry.js', 'foundation-preview.css', 'foundation-preview.js', 'feedback-preview.js')
TOOLS = ('project.py', 'pds_markup.py', 'foundation_examples.py', 'pds_local.py', 'pds_links.py',
         'pds_review.py', 'pds_check.py', 'pds_intent.py')

# Studio previews import the library modules. Projects and standalone pages embed their bodies.
RUNTIME_IMPORT = 'import { PersonalDesign } from "./runtime.js";\n'
RUNTIME_EXPORT = '\nexport { PersonalDesign };\n'


def script_body(name, text):
    if name == 'runtime.js':
        return text.removesuffix(RUNTIME_EXPORT)
    return text.removeprefix(RUNTIME_IMPORT)


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode('utf-8')


class VersionMismatch(ValueError):
    code = 'version-mismatch'

    def __init__(self, reason, baseline=None, library=None):
        self.next = reason
        if valid_release(baseline):
            self.next += ('可继续查询和检查。要生成文件，请按 个人设计系统/材料采用.md#找回原构建 取回原库，'
                          '或用 upgrade --project 项目目录 预演换版。')
            reason = (f"项目 {baseline['version']}（{baseline['revision']}），"
                      f"当前库 {library['version']}（{library['revision']}）。"+self.next)
        super().__init__(reason)


def valid_release(record):
    return (isinstance(record, dict) and set(record)=={'version', 'revision'}
            and all(isinstance(v, str) and v.strip() for v in record.values()))


def library_release():
    release = load_json(inside(ROOT, DIST/'release.json'))
    if not valid_release(release):
        raise ValueError('dist/release.json 缺少有效的版本或构建标识。')
    return release


def check_toolkit(release):
    from pds_review import stamp
    system = load_json(DIST/'system.json')
    if not release['version'] == system['version'] == load_json(DIST/'catalog.json')['version']:
        raise ValueError('工具包版本不一致')
    css, js = material_files(load_json(DIST/'portable.json'))
    for name in (*CORE_FILES, *PREVIEW_FILES, *css, *js):
        if name.endswith('.json'):
            continue
        text = inside(DIST, DIST/name).read_text(encoding='utf-8')
        if stamp(text) != system['fingerprints'].get(name):
            raise ValueError('工具包文件与构建指纹不符：dist/'+name)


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


def effect_names(entry):
    """Public renderer first. The callable name and registered variants work offline too."""
    name = entry['factory'].rsplit('.', 1)[-1]
    variants = entry.get('variants',{})
    return list(dict.fromkeys([entry.get('alias',name), name, *entry.get('aliases',()), *variants,
                               *(v['factory'].rsplit('.',1)[-1] for v in variants.values())]))


FOUNDATION_FILES = {
    'page-layouts': {'css': ['layouts.css']},
    'selection': {'css': ['choice.css']},
    'disclosure': {'css': ['choice.css']},
    'switch': {'css': ['choice.css']},
    'specimen': {'css': ['specimen.css']},
    'table': {'js': ['table.js']},
}


def material_files(portable, materials=None):
    """Each material lists its dependencies first, even when others use the same files."""
    registry = {**FOUNDATION_FILES, **portable}
    selected = sorted(registry if materials is None else set(materials).intersection(registry))
    def ordered(kind,core):
        graph=TopologicalSorter()
        for ident in selected:
            previous=[]
            for name in registry[ident].get(kind,[]):
                if not re.fullmatch(r'[a-z][\w.-]*\.'+kind,name):
                    raise ValueError('材料依赖名称无效：'+name)
                if name not in core:
                    graph.add(name,*previous)
                    previous=[name]
        return list(graph.static_order())
    return ordered('css',CORE_CSS),ordered('js',{'runtime.js'})


def entry_dependencies(portable, materials):
    """The ordered CSS and scripts needed by a working project, including shared files."""
    css, js = material_files(portable, materials)
    # Preserve the original cascade when optional foundations are present.
    priority = {'layouts.css': 0, 'choice.css': 1}
    css.sort(key=lambda name: priority.get(name, 2))
    return (*CORE_CSS, *css), ('runtime.js', *js)


def project_config(config_path):
    path = absolute(config_path)
    if path.name != 'project.json' or path.parent.name != 'design':
        raise ValueError('只接受项目 design/project.json。')
    root = boundary(path.parents[1])
    return inside(root, root/CONFIG)


def validate_config(config, *, preview=False):
    fields = {'id', 'baseline', 'density', 'theme', 'tokens', 'materials', 'assets'}
    optional = 'navigation' if preview else 'files'
    if not isinstance(config, dict) or config.keys()-fields-{optional}:
        raise ValueError('design/project.json 包含不支持的字段，请核对项目版本。')
    if missing := fields - config.keys():
        raise ValueError('design/project.json 缺少字段：'+'、'.join(sorted(missing)))
    if not isinstance(config.get('id'), str) or not re.fullmatch(r'[a-z][a-z0-9-]*', config['id']):
        raise ValueError('项目 id 使用小写字母、数字和连字符。')
    if not isinstance(config.get('materials'), list) or not all(isinstance(i, str) for i in config['materials']):
        raise ValueError('materials 须为材料 ID 列表。')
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


def require_release(config, release):
    if config['baseline'] != release:
        raise VersionMismatch('此操作要求版本和构建标识都匹配。', config['baseline'], release)


class Project:
    """Keep the project's recorded source separate from the current library."""
    def __init__(self, config_path):
        self.path = project_config(config_path)
        self.root = self.scope = self.path.parents[1]
        self.base = DIST
        self.config, self.raw = installed_config(self.path)
        self.release = ensure_current()

    @property
    def same_source(self):
        return self.config['baseline'] == self.release

    def notice(self):
        if self.same_source:
            return {}
        return dict(baseline=self.config['baseline'], library=self.release,
                    notice='当前库与项目固定的来源不同。材料说明和检查规则来自当前库，项目来源未变。')

    def require_generation(self):
        """Only a different build needs proof. Return its verified bytes for missing-file repairs."""
        if self.same_source:
            return
        baseline = self.config['baseline']
        if baseline['version'] != self.release['version']:
            raise VersionMismatch('项目与当前库的版本不同。', baseline, self.release)
        # Compare against the recorded delivery, independently of missing or locally edited files.
        reason = '无法区分项目配置改动和库差异。'
        try:
            files = runtime_files(self.path, dict(self.config, baseline=self.release))
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise VersionMismatch(f'当前库无法重现项目文件（{error}）。'+reason, baseline, self.release) from error
        if file_hashes(files) != self.config['files']:
            raise VersionMismatch('生成的文件与项目登记的散列不符。'+reason, baseline, self.release)
        return files


def control_geometry(system, height):
    """Derive outer boxes and the inset of a segmented control from one project height."""
    match = isinstance(height, str) and re.fullmatch(r'(\d+(?:\.\d+)?)(px|rem|vw)', height)
    if not match or float(match[1]) <= 0:
        raise ValueError('button-height 须为正长度，单位为 px、rem 或 vw。')
    result = {}
    for key, token in system['tokens'].items():
        if 'heightRatio' in token:
            numerator, denominator = token['heightRatio']
            number = float(match[1]) * numerator / denominator
            result[key] = f'{number:.5f}'.rstrip('0').rstrip('.') + match[2]
    return result


def theme_values(system, theme, density, overrides):
    palettes = system['themes']
    if not isinstance(theme, str) or theme not in palettes:
        raise ValueError('未知主题：' + str(theme))
    values = {k: v['value'] for k, v in system['tokens'].items() if 'heightRatio' not in v}
    changes = palettes[theme]['tokens']
    if set(changes) - values.keys() or any(system['tokens'][k]['kind'] not in ('color', 'surface') for k in changes):
        raise ValueError('主题只接受已登记的颜色与表面参数。')
    values.update(changes)
    values.update(system['project']['densities'][density])
    values.update(overrides)
    for key, value in control_geometry(system, values['button-height']).items():
        if key in overrides and overrides[key] != value:
            raise ValueError(f'{key} 随 button-height 自动计算，请统一调整项目控件高度。')
        values[key] = value
    for key, value in values.items():
        if not isinstance(value, str) or not value.strip() or re.search(r'[;{}<>@\n\r]|/\*|url\(', value, re.I):
            raise ValueError('无效参数值：' + key)
        kind = system['tokens'][key]['kind']
        if kind in {'layout', 'space'} and not re.fullmatch(r'(?:\d+(?:\.\d+)?(?:px|rem|em|%|vw)|0)', value):
            raise ValueError('尺寸参数需为非负长度：' + key)
        if kind == 'type' and not re.fullmatch(r'\d+(?:\.\d+)?(?:px|rem|em|%)?', value):
            raise ValueError('排版参数需为数值或长度：' + key)
        if kind == 'color' and not re.fullmatch(r'#[0-9a-fA-F]{3,8}|(?:rgb|hsl)a?\([^()]+\)|var\(--pds-[\w-]+\)', value):
            raise ValueError('颜色参数格式无效：' + key)
    return values


def declarations(scope, values):
    lines = [scope + '{']
    for key, value in values.items():
        value = re.sub(r'var\(--(?!pds-)([\w-]+)\)', r'var(--pds-\1)', value)
        lines.append(f'  --pds-{key}:{value};')
    return '\n'.join(lines + ['}'])


def theme_css(scope, system, default, density='comfortable', overrides=None):
    """Emit only differences from the configured theme, including a return to neutral."""
    css = []
    for name, palette in system['themes'].items():
        if not re.fullmatch(r'[a-z][a-z0-9-]*', name) or not re.fullmatch(r'#[a-fA-F0-9]{6}', palette['swatch']):
            raise ValueError('主题标识或色样无效。')
        values = theme_values(system, name, density, overrides or {})
        delta = {k:v for k,v in values.items() if v != default[k]}
        if delta:
            css.append(declarations(f'{scope}[data-pds-theme="{name}"]', delta))
        css.append(f'{scope} [data-pds-theme-picker] [data-value="{name}"]' +
                   '{--pds-swatch:' + palette['swatch'] + ';}')
    return '\n'.join(css)


def project_palette(scope, system, values, density, overrides):
    delta = {k:v for k,v in values.items() if v!=system['tokens'][k]['value']}
    custom = declarations(scope,delta)+'\n' if delta else ''
    return custom + theme_css(scope,system,values,density,overrides)


def compile_materials(base, system, portable, config, *, relative=None):
    """Build the shared style and script bodies. Each host adds its own entry points."""
    name = config.get('id', '')
    if not re.fullmatch(r'[a-z][a-z0-9-]*', name):
        raise ValueError('项目id使用小写字母、数字和连字符。')
    density = config.get('density', 'comfortable')
    if not isinstance(density, str) or density not in system['project']['densities']:
        raise ValueError('未知密度：' + str(density))
    overrides = config.get('tokens', {})
    if not isinstance(overrides, dict) or set(overrides) - system['tokens'].keys():
        raise ValueError('存在未登记的公开参数。')
    theme = config.get('theme', system['project']['theme'])
    values = theme_values(system, theme, density, overrides)
    materials = config.get('materials', [])
    available = {f['id'] for f in system['foundations']} | set(portable)
    if not isinstance(materials, list):
        raise ValueError('materials须为材料ID列表。')
    for ident in materials:
        if not isinstance(ident, str) or ident not in available:
            raise ValueError('当前库未包含材料：'+str(ident))
    styles, scripts = entry_dependencies(portable, materials)
    for file in (*styles, *scripts, 'icons.svg'):
        if not inside(base, base/file).is_file():
            raise ValueError('缺少项目基准文件：'+str(base/file))
    if relative is None:
        css = [(base/file).read_text(encoding='utf-8') for file in styles]
        js = [script_body(file,(base/file).read_text(encoding='utf-8')).rstrip() for file in scripts]
    else:
        def url(file):
            return json.dumps(relative + '/' + file, ensure_ascii=False)
        css = ['@import url(' + url(file) + ');' for file in styles]
        js = ['import { PersonalDesign } from '+url(scripts[0])+';']
        js.extend('import '+url(file)+';' for file in scripts[1:])
    scope = f'.pds[data-pds-project="{name}"]'
    css.append(project_palette(scope,system,values,density,overrides))
    return dict(css='\n'.join(css), js=js, values=values, theme=theme, materials=materials)


def asset_helper(base='import.meta.url'):
    return ('export function assetURL(role){const asset=project.assets[role];'
            'if(!asset)throw new Error("未登记素材角色："+role);return new URL(asset.path,'+base+').href;}\n')


def inline_entries(entry, design, page):
    """Keep the linked module's asset base when import.meta.url becomes the HTML URL."""
    js = entry['js']
    if entry['config'].get('assets') and page.parent != design:
        module = Path(os.path.relpath(design/'index.js',page.parent)).as_posix()
        helper = asset_helper('new URL('+json.dumps(module)+',import.meta.url)')
        js = js.replace('\n'+asset_helper(), '\n'+helper)
    return {'style':entry['css'], 'script':js, 'original':entry['js']}


def license_text():
    return inside(ROOT.parent, ROOT.parent/'LICENSE').read_text(encoding='utf-8')


def validate_assets(root, folder, assets):
    if not isinstance(assets, dict):
        raise ValueError('assets须按角色登记。')
    for role, entry in assets.items():
        if not isinstance(entry, dict) or set(entry) - {'path', 'crop', 'description'} or not entry.get('path'):
            raise ValueError('素材角色缺少本地path：' + role)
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
    system = load_json(inside(base, base/'system.json'))
    portable = load_json(inside(base, base/'portable.json'))
    relative = Path(os.path.relpath(base, folder)).as_posix() if preview else None
    shared = compile_materials(base,system,portable,config,relative=relative)
    name, theme, materials = config['id'], shared['theme'], shared['materials']
    assets = config.get('assets', {})
    validate_assets(root, folder, assets)
    css = '/* Generated project baseline. Edit project.json, not this file. */\n'+shared['css']+'\n'
    if not preview:
        # Bind only the root emitted by build.scope_css and tokens.css, keeping :where() intact.
        css = css.replace('.pds[data-pds-project]', f'.pds[data-pds-project="{name}"]')
    navigation=config.get('navigation')
    navigation_bytes=b''
    if navigation:
        if set(navigation)!={'source','prefix'}:raise ValueError('navigation需要source与prefix')
        navigation_bytes=local_file(root, folder, navigation['source']).read_bytes()
        site=json.loads(navigation_bytes)
        for link in [site['home'], *(item['href'] for item in site['items'])]:
            url_path = local_url(navigation['prefix'] + local_url(link))
            inside(root, folder/url_path.split('#')[0].split('?')[0])
    license = '' if preview else license_text()
    js = '/* Generated project entry. */\n'
    if license:
        js += '/*!\n'+license.rstrip()+'\n*/\n'
    js += '\n'.join(shared['js']) + RUNTIME_EXPORT
    checker = None
    if preview:
        # Single-page clients may still use the first installed global alias.
        js += 'if (typeof window !== "undefined") window.PersonalDesign ??= PersonalDesign;\n'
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
    js += 'export const project = Object.freeze(' + json.dumps(
        {'id': name, 'version': release['version'], 'release': release['version'],
         'theme': theme, 'themes': list(system['themes']), 'materials': materials, 'assets': assets}, ensure_ascii=False) + ');\n'
    js += asset_helper()
    js += 'const picker = ' + json.dumps(theme_picker(system, theme), ensure_ascii=False) + ';\n'
    js += """const owns = el => el.closest('.pds[data-pds-project]')?.dataset.pdsProject === project.id;
export function mount(root=document){
  const selector = '[data-pds-theme-picker]';
  const slots = root.matches?.(selector) ? [root] : root.querySelectorAll(selector);
  for(const slot of slots){
    if(!slot.children.length && owns(slot)) slot.innerHTML=picker;
  }
  return PersonalDesign.mount(root,owns);
}
export function destroy(root=document){
  PersonalDesign.destroy(root,owns);
}
"""
    return {'config': config, 'base': base, 'release': release, 'system': system, 'values': shared['values'],
            'portable': portable, 'css': css, 'js': js,
            'navigation': navigation, 'navigation_bytes': navigation_bytes, 'inspector': checker,
            'license': license}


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
    effective=dict(system)
    effective['tokens']={key:{**token,'value':values[key]} for key,token in system['tokens'].items()}
    selected_effects=sum(ident in portable for ident in materials)
    links=[{'label':'基础材料','href':'#foundations'},{'label':'页面与阅读','href':'#page-baseline'}]
    if selected_effects:links.append({'label':'采用效果','href':'#project-materials'})
    links.append({'label':'版本与来源','href':'#project-source'})
    catalog = load_json(inside(dev, dev/'catalog.json')) if selected_effects else None
    ui=preview._markup
    search=ui.studio_search('搜索项目基准','搜索颜色、尺寸或控件，如「按钮」')
    if navigation:
        nav=ui.site_header(json.loads(navigation_bytes),prefix=navigation['prefix'],current='项目基准',search=search)
    else:
        nav=ui.page_header(links,home='#foundations',brand='项目设计基准',search=search)
    rail,content=preview.render(effective,catalog=catalog,materials=materials)
    version=html.escape(release['version'])
    metadata=[('项目标识',name),('固定版本',release['version']),('界面密度',density),('采用动效',str(selected_effects)+' 项')]
    rows=''.join(f'<dt>{key}</dt><dd><code>{html.escape(value)}</code></dd>' for key,value in metadata)
    provenance=f'''<section data-studio-view hidden id="project-source">{preview.reference_bar("版本与来源")}
     <dl class="reference-meta">{rows}</dl>
     <a class="studio-inline" href="project.json">查看项目配置{ui.icon("external")}</a></section>'''
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1"><title>项目基准 · {html.escape(name)}</title>
      <link rel="icon" href="data:,"><link rel="stylesheet" href="index.css?v={version}">
      <link rel="stylesheet" href="{html.escape(relative,quote=True)}/foundation-preview.css?v={version}"></head>
      <body class="pds pds-reference-page pds-studio" data-pds-project="{html.escape(name)}">{nav}
       <div class="studio-shell">{rail}<main class="studio-main pds-scroll-region" tabindex="-1">{content}{provenance}</main></div>
       <script type="module">import {{mount}} from "./index.js?v={version}"; import {{mountPreview}} from {url('foundation-preview.js')}; mountPreview(mount);</script>
      </body></html>'''



def runtime_files(path, config):
    """Compile all business outputs from one declaration, without touching the host."""
    entry = project_entries(path, candidate=config)
    return {
        'design/index.css': entry['css'].encode(),
        'design/index.js': entry['js'].encode(),
        'design/index.d.ts': inside(DIST, DIST/'index.d.ts').read_bytes(),
        'design/icons.svg': inside(DIST, DIST/'icons.svg').read_bytes(),
        'design/LICENSE': entry['license'].encode(),
    }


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
    """Only an unchanged declaration can use another build's verified outputs."""
    if candidate == project.config and not project.same_source:
        return project.require_generation()
    files = runtime_files(project.path, candidate)
    config = dict(candidate, files=file_hashes(files))
    if config != project.config:
        files[CONFIG] = json_bytes(config)
    return files


def project_status(root):
    project = Project(boundary(root)/CONFIG)
    config = project.config
    _, missing, conflicts = working_files(project.root, config['files'])
    if conflicts:
        action = '先核对生成文件的本地改动或同名目录。'
    else:
        try:
            files = project_files(project, config)
            command = 'build' if missing or CONFIG in files else 'check'
            action = f'{command} --project "{project.root}"'
        except VersionMismatch as error:
            action = error.next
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
        materials = list(dict.fromkeys([*candidate['materials'], *add]))
        if materials != candidate['materials']:
            require_release(candidate, project.release)
            candidate = dict(candidate, materials=materials)
    report = update_project(project, candidate, apply=True)
    if report['conflicts']:
        raise ValueError('已有本地改动，未覆盖：'+'、'.join(report['conflicts']))
    return dict(project=str(project.root), **candidate['baseline'], materials=candidate['materials'],
                changed=report['changed'], **project.notice())
