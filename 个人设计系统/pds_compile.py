"""Shared compiler for business projects, embedded pages and the library's linked previews."""
from graphlib import TopologicalSorter
from pathlib import Path
import json
import os
import re

from pds_local import inside
from pds_markup import theme_picker
from pds_review import stamp

CORE_CSS = ('tokens.css', 'primitives.css', 'sidebar.css')

# Studio previews import the library modules. Projects and standalone pages embed their bodies.
RUNTIME_IMPORT = 'import { PersonalDesign } from "./runtime.js";\n'
RUNTIME_EXPORT = '\nexport { PersonalDesign };\n'


def script_body(name, text):
    if name == 'runtime.js':
        return text.removesuffix(RUNTIME_EXPORT)
    return text.removeprefix(RUNTIME_IMPORT)


def effect_names(entry):
    """Public renderer first. The callable name and registered variants work offline too."""
    name = entry['factory'].rsplit('.', 1)[-1]
    variants = entry.get('variants',{})
    return list(dict.fromkeys([entry.get('alias',name), name, *entry.get('aliases',()), *variants,
                               *(v['factory'].rsplit('.',1)[-1] for v in variants.values())]))


def material_selection(system, materials):
    """Index by implementation ID, retaining the first spelling and project order."""
    effects = {f['id']: f['effect'] for f in system['foundations'] if f.get('effect')}
    selected = {}
    for name in materials:
        selected.setdefault(effects.get(name, name), name)
    return selected


FOUNDATION_FILES = {
    'page-layouts': {'css': ['layouts.css'], 'js': ['fit.js']},
    'selection': {'css': ['choice.css']},
    'disclosure': {'css': ['choice.css']},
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


# Keep palette entries to literal colors, role references and registered button surfaces.
_HEX = r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})'
_NUMBER = r'[+-]?(?:[0-9]*\.)?[0-9]+'
_CHANNEL = _NUMBER + r'%?'
_REFERENCE = re.compile(r'var\(--pds-([a-z][a-z0-9-]*)\)')
_COLOR = (rf'(?:transparent|{_HEX}|{_REFERENCE.pattern}'
          rf'|(?:rgba?\( *{_CHANNEL}|hsla?\( *{_NUMBER}(?:deg|rad|grad|turn)?)'
          rf'(?:(?: *, *{_CHANNEL}){{2,3}}|(?: +{_CHANNEL}){{2}}(?: */ *{_CHANNEL})?) *\))')
_STOP = rf'{_COLOR}(?: +{_NUMBER}%)?'
_GRADIENT = re.compile(rf'linear-gradient\( *(?:{_NUMBER}deg *, *)?{_STOP}(?: *, *{_STOP})+ *\)')


def palette_values(system, theme, palette):
    """A registered role may inherit a mode. Business colors have no fallback."""
    modes = system['themes'].keys()
    reserved = {re.sub(r'([a-z])([A-Z])', r'\1-\2', name).lower() for name in system.get('motion', {})}
    result = {}
    for key, colors in palette.items():
        if (not isinstance(key, str) or not re.fullmatch('[a-z][a-z0-9]*(?:-[a-z0-9]+)*', key)
                or key.startswith('pds-')):
            raise ValueError('色板用途须为小写字母开头的英文短名，不带 --pds- 前缀：'+str(key))
        if key in reserved or key == 'swatch':
            raise ValueError('业务色与材料内部变量重名：'+key)
        token = system['tokens'].get(key)
        if token and token['kind'] not in ('color', 'surface'):
            raise ValueError('色板只能覆盖颜色与表面参数：'+key)
        if not isinstance(colors, dict) or not colors or colors.keys() - modes:
            raise ValueError('色板须按主题指定颜色：'+key)
        if not token and colors.keys() != modes:
            raise ValueError('新增业务色须指定全部主题的颜色：'+key)
        surface = token and token['kind'] == 'surface'
        for mode, value in colors.items():
            if not isinstance(value, str) or not (re.fullmatch(_COLOR, value)
                    or surface and (value == 'none' or _GRADIENT.fullmatch(value))):
                raise ValueError(f'色板参数格式无效：{key}.{mode}')
        if theme in colors:
            result[key] = colors[theme]
    return result


def resolve_color(system, values, key):
    """A picker must show each mode's own accent, even when the other mode is active."""
    seen = set()
    while True:
        if key not in values or system['tokens'].get(key, {}).get('kind', 'color') != 'color':
            raise ValueError('色板引用的颜色不存在：'+key)
        if key in seen:
            raise ValueError('色板循环引用：'+key)
        seen.add(key)
        reference = _REFERENCE.fullmatch(values[key])
        if not reference:
            return values[key]
        key = reference[1]


def theme_values(system, theme, density, overrides, palette=None):
    palettes = system['themes']
    if not isinstance(theme, str) or theme not in palettes:
        raise ValueError('未知主题：' + str(theme))
    values = {k: v['value'] for k, v in system['tokens'].items() if 'heightRatio' not in v}
    changes = palettes[theme]['tokens']
    if set(changes) - values.keys() or any(system['tokens'][k]['kind'] not in ('color', 'surface', 'shadow') for k in changes):
        raise ValueError('主题只接受已登记的颜色、表面与阴影参数。')
    if not isinstance(overrides, dict) or set(overrides) - system['tokens'].keys():
        raise ValueError('存在未登记的公开参数。')
    values.update(changes)
    values.update(system['project']['densities'][density])
    values.update(overrides)
    if palette is not None:
        if not isinstance(palette, dict):
            raise ValueError('palette 须按用途登记。')
        values.update(palette_values(system, theme, palette))
    for key, value in control_geometry(system, values['button-height']).items():
        if key in overrides and overrides[key] != value:
            raise ValueError(f'{key} 随 button-height 自动计算，请统一调整项目控件高度。')
        values[key] = value
    for key, value in values.items():
        if not isinstance(value, str) or not value.strip() or re.search(r'[;{}<>@\n\r]|/\*|url\(', value, re.I):
            raise ValueError('无效参数值：' + key)
        kind = system['tokens'][key]['kind'] if key in system['tokens'] else 'color'
        if kind in {'layout', 'space'} and not re.fullmatch(r'(?:\d+(?:\.\d+)?(?:px|rem|em|%|vw)|0)', value):
            raise ValueError('尺寸参数需为非负长度：' + key)
        if kind == 'type' and not re.fullmatch(r'\d+(?:\.\d+)?(?:px|rem|em|%)?', value):
            raise ValueError('排版参数需为数值或长度：' + key)
        if kind == 'color' and not re.fullmatch(_COLOR, value):
            raise ValueError('颜色参数格式无效：' + key)
    for colors in (palette or {}).values():
        for target in _REFERENCE.findall(colors.get(theme, '')):
            resolve_color(system, values, target)
    return values


def declarations(scope, values):
    lines = [scope + '{']
    for key, value in values.items():
        value = re.sub(r'var\(--(?!pds-)([\w-]+)\)', r'var(--pds-\1)', value)
        lines.append(f'  --pds-{key}:{value};')
    return '\n'.join(lines + ['}'])


def theme_css(scope, system, default, density='comfortable', overrides=None, palette=None):
    """Emit only differences from the configured mode, including business colors."""
    css = []
    for name, mode in system['themes'].items():
        if not re.fullmatch(r'[a-z][a-z0-9-]*', name) or not re.fullmatch(r'#[a-fA-F0-9]{6}', mode['swatch']):
            raise ValueError('主题标识或色样无效。')
        values = theme_values(system, name, density, overrides or {}, palette)
        delta = {k:v for k,v in values.items() if v != default[k]}
        if delta:
            css.append(declarations(f'{scope}[data-pds-theme="{name}"]', delta))
        swatch = mode['swatch']
        if name in (palette or {}).get('accent', {}):
            swatch = resolve_color(system, values, 'accent')
        css.append(f'{scope} [data-pds-theme-picker] [data-value="{name}"]' +
                   '{--pds-swatch:' + swatch + ';}')
    return '\n'.join(css)


def project_palette(scope, system, values, density, overrides, palette=None):
    delta = {k:v for k,v in values.items() if k not in system['tokens'] or v!=system['tokens'][k]['value']}
    custom = declarations(scope,delta)+'\n' if delta else ''
    return custom + theme_css(scope,system,values,density,overrides,palette)


def compile_materials(base, system, portable, config, *, relative=None):
    """Build the shared style and script bodies. Each host adds its own entry points."""
    name = config.get('id', '')
    if not re.fullmatch(r'[a-z][a-z0-9-]*', name):
        raise ValueError('项目id使用小写字母、数字和连字符。')
    density = config.get('density', 'comfortable')
    if not isinstance(density, str) or density not in system['project']['densities']:
        raise ValueError('未知密度：' + str(density))
    overrides = config.get('tokens', {})
    palette = config.get('palette', {})
    if palette is None:
        raise ValueError('palette 须按用途登记。')
    theme = config.get('theme', system['project']['theme'])
    values = theme_values(system, theme, density, overrides, palette)
    materials = config.get('materials', [])
    if not isinstance(materials, list) or not all(isinstance(i, str) for i in materials):
        raise ValueError('materials须为材料ID列表。')
    selected = material_selection(system, materials)
    available = {f['id'] for f in system['foundations'] if not f.get('effect')} | set(portable)
    for ident, original in selected.items():
        if ident not in available:
            raise ValueError('当前库未包含材料：'+original)
    styles, scripts = entry_dependencies(portable, selected)
    for file in (*styles, *scripts, 'icons.svg'):
        if not inside(base, base/file).is_file():
            raise ValueError('缺少项目基准文件：'+str(base/file))
    scope = f'.pds[data-pds-project="{name}"]'
    if relative is None:
        # Bind the root emitted by scope_css and tokens.css without changing :where() specificity.
        css = [(base/file).read_text(encoding='utf-8').replace('.pds[data-pds-project]', scope) for file in styles]
        js = [script_body(file,(base/file).read_text(encoding='utf-8')).rstrip() for file in scripts]
    else:
        def url(file):
            return json.dumps(relative + '/' + file, ensure_ascii=False)
        css = ['@import url(' + url(file) + ');' for file in styles]
        js = ['import { PersonalDesign } from '+url(scripts[0])+';']
        js.extend('import '+url(file)+';' for file in scripts[1:])
    custom = palette.keys() - system['tokens'].keys()
    if custom:
        # Respect private variables used by the selected materials, including motion.
        sources = (*css, *js) if relative is None else (
            (base/file).read_text(encoding='utf-8') for file in (*styles, *scripts))
        for source in sources:
            clashes = custom.intersection(re.findall(r'--pds-([a-z0-9-]+)', source))
            if clashes:
                raise ValueError('业务色与材料内部变量重名：'+'、'.join(sorted(clashes)))
    css.append(project_palette(scope,system,values,density,overrides,palette))
    if theme == 'dark':
        # A page without a picker may never set the runtime theme attribute.
        css.append(scope + ':not([data-pds-theme]){color-scheme:dark}')
    return dict(css='\n'.join(css), js=js, values=values, theme=theme, materials=list(selected.values()))


PROJECT_DATA = re.compile(r'^export const project = Object\.freeze\((\{[^\r\n]*\})\);\r?$', re.M)


def inline_entries(entry, design, page):
    """The embedded module resolves asset paths relative to the page itself."""
    js = entry['js']
    if entry['config'].get('assets') and page.parent != design:
        match = PROJECT_DATA.search(js)
        if not match:
            raise ValueError('未找到项目入口的素材配置。')
        data = json.loads(match[1])
        for asset in data['assets'].values():
            asset['path'] = Path(os.path.relpath(design/asset['path'], page.parent)).as_posix()
        js = js[:match.start(1)] + json.dumps(data, ensure_ascii=False) + js[match.end(1):]
    return {'id':entry['config']['id'], 'style':entry['css'], 'script':js, 'original':entry['js']}


def inline_body(text):
    """Only surrounding blank lines and line-ending conventions are insignificant."""
    return re.sub(r'\A(?:[ \t]*\n)+|(?:\n[ \t]*)+\Z', '', text.replace('\r\n', '\n'))


def inline_header(owner, kind, body):
    return f'/* pds:{kind} {owner} {stamp([owner, kind, body])} */'


def inline_blocks(parts):
    blocks = {}
    for tag, kind in (('style', 'css'), ('script', 'js')):
        body = inline_body(parts[tag])
        if re.search(r'</(?:script|style)\b', body, re.I):
            raise ValueError('内嵌内容含结束标签，请核对项目配置。')
        blocks[tag] = inline_header(parts['id'], kind, body) + f'\n{body}\n/* /pds:{kind} */'
    return blocks


def entry_sources(shared, config, system, license, extra_js=''):
    name, theme, materials = config['id'], shared['theme'], shared['materials']
    css = '/* Generated project baseline. Edit project.json, not this file. */\n'+shared['css']+'\n'
    js = '/* Generated project entry. */\n'
    if license:
        js += '/*!\n'+license.rstrip()+'\n*/\n'
    js += '\n'.join(shared['js']) + RUNTIME_EXPORT
    js += extra_js
    js += 'export const project = Object.freeze(' + json.dumps(
        {'id': name, 'version': config['baseline']['version'], 'release': config['baseline']['version'],
         'theme': theme, 'themes': list(system['themes']), 'materials': materials, 'assets': config['assets']}, ensure_ascii=False) + ');\n'
    js += ('export function assetURL(role){const asset=project.assets[role];'
           'if(!asset)throw new Error("未登记素材角色："+role);return new URL(asset.path,import.meta.url).href;}\n')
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
    return css, js


def delivery_files(entry):
    base = entry['base']
    return {
        'design/index.css': entry['css'].encode(),
        'design/index.js': entry['js'].encode(),
        'design/index.d.ts': inside(base, base/'index.d.ts').read_bytes(),
        'design/icons.svg': inside(base, base/'icons.svg').read_bytes(),
        'design/LICENSE': entry['license'].encode(),
    }
