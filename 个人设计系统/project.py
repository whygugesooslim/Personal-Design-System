#!/usr/bin/env python3
"""Generate a scoped project entry from a fixed foundation."""
from pathlib import Path
from graphlib import TopologicalSorter
import argparse, json, os, re, importlib.util, html, hashlib, inspect

import sys
sys.dont_write_bytecode = True
from pds_local import absolute, apply_files, boundary, file_bytes, inside, local_file, local_url
import pds_markup
from pds_markup import theme_picker

ROOT = Path(__file__).resolve().parent

CORE_CSS = ('tokens.css', 'primitives.css', 'layouts.css', 'choice.css')
CORE_FILES = (*CORE_CSS, 'runtime.js', 'icons.svg', 'system.json', 'release.json', 'portable.json')
PREVIEW_FILES = ('check-geometry.js', 'foundation-preview.css', 'foundation-preview.js', 'feedback-preview.js')
TOOLS = ('project.py', 'pds_markup.py', 'foundation_examples.py', 'pds_local.py', 'pds_links.py',
         'pds_review.py', 'pds_check.py', 'pds_motion.py', 'pds_intent.py')


# Static imports give every material its own copy's registry. Standalone HTML
# and the one-file runtime use the same bodies in a common lexical scope.
RUNTIME_IMPORT = 'import { PersonalDesign } from "./runtime.js";\n'
RUNTIME_EXPORT = '\nexport { PersonalDesign };\n'


def script_body(name, text):
    if name == 'runtime.js':
        return text.removesuffix(RUNTIME_EXPORT)
    return text.removeprefix(RUNTIME_IMPORT)


def preview_dir(base, folder):
    # The two studios use dist directly. Standalone projects keep all preview assets outside system/.
    return base if base == ROOT/'dist' else folder/'preview'


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


LOCK = 'design/pds.lock.json'
CONFIG = 'design/project.json'
REFERENCE = 'design/reference.html'
RUNTIME_FILES = ('design/index.css','design/index.js','design/icons.svg','design/LICENSE')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode('utf-8')


def lock_bytes(config_path, config, release, files, *, previous=None, upgrade=False):
    """Keep the provenance of an unchanged delivery. Only upgrade migrates a v1 lock."""
    mode=project_mode(config)
    record=dict(format=1,mode=mode,version=release['version'],revision=release['revision'],
                files=dict(sorted(files.items())))
    if mode=='runtime' and (not previous or previous['format']==2 or upgrade):
        materials=list(config['materials'])
        inputs=runtime_inputs(config_path,materials,release['version'],
                              prior=previous['inputs'] if previous and not upgrade else None)
        record.update(format=2,materials=materials,inputs=inputs)
        if previous and record=={**previous,'revision':record['revision']}:
            record['revision']=previous['revision']
    return json_bytes(record)


def project_mode(config):
    baseline=config.get('baseline') if isinstance(config,dict) else None
    if isinstance(baseline,dict) and isinstance(baseline.get('version'),str) and baseline['version']:
        if set(baseline)=={'mode','version'} and baseline['mode']=='runtime':
            return 'runtime'
        if set(baseline)=={'path','version'} and isinstance(baseline['path'],str):
            return 'full'
    raise ValueError('baseline 须指定版本和固定目录或 runtime 模式。')


def validate_config(config):
    allowed = {'schemaVersion', 'id', 'baseline', 'density', 'theme', 'tokens', 'materials', 'assets', 'navigation'}
    if not isinstance(config,dict) or set(config)-allowed or config.get('schemaVersion')!=1:
        raise ValueError('项目配置字段或schemaVersion无效。')
    if not isinstance(config.get('id'),str) or not re.fullmatch(r'[a-z][a-z0-9-]*',config['id']):
        raise ValueError('项目id使用小写字母、数字和连字符。')
    if not isinstance(config.get('materials'),list) or not all(isinstance(key,str) for key in config['materials']):
        raise ValueError('materials须为材料ID列表。')


def read_lock(raw,mode):
    if raw is None:
        if mode=='runtime':
            raise ValueError('轻量项目缺少 design/pds.lock.json，请从项目历史恢复原清单。')
        return None
    record=json.loads(raw)
    def hashes(values):
        return isinstance(values,dict) and values and all(
            isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) for v in values.values())
    if (not isinstance(record,dict) or type(record.get('format')) is not int or record['format'] not in (1,2)
            or record.get('mode')!=mode or not hashes(record.get('files'))
            or not all(isinstance(record.get(k),str) and record[k] for k in ('version','revision'))):
        raise ValueError('design/pds.lock.json 格式或交付方式不符。')
    if mode=='full' and not {'design/index.css','design/index.js','system/release.json','system/portable.json'} <= record['files'].keys():
        raise ValueError('完整副本清单缺少受管文件，请从项目历史恢复原清单。')
    if mode=='runtime' and set(record['files'])!=set(RUNTIME_FILES):
        raise ValueError('轻量交付清单的受管文件不符，请从项目历史恢复原清单。')
    if record['format']==2 and (mode!='runtime' or not hashes(record.get('inputs'))
            or not isinstance(record.get('materials'),list) or not all(isinstance(i,str) for i in record['materials'])):
        raise ValueError('轻量清单缺少取用记录，请从项目历史恢复原清单。')
    return record


def baseline_root(root,folder,config):
    if project_mode(config)=='runtime':
        return inside(ROOT,ROOT/'dist')
    return local_file(root,folder,config['baseline']['path'])


def effect_names(entry):
    """Public renderer first. The callable name and registered variants work offline too."""
    name = entry['factory'].rsplit('.', 1)[-1]
    variants = entry.get('variants',{})
    return list(dict.fromkeys([entry.get('alias',name), name, *entry.get('aliases',()), *variants,
                               *(v['factory'].rsplit('.',1)[-1] for v in variants.values())]))


# Public layout samples are optional foundations, not part of every project's CSS.
FOUNDATION_FILES = {'specimen': {'css':['specimen.css']}, 'table': {'js':['table.js']}}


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
    return (*CORE_CSS, *css), ('runtime.js', *js)


def project_config(config_path):
    config_path = absolute(config_path)
    if config_path.name != 'project.json' or config_path.parent.name != 'design':
        raise ValueError('只接受项目 design/project.json。')
    root = boundary(config_path.parents[1])
    return inside(root, root/'design/project.json')


def project_root(config_path):
    root = project_config(config_path).parents[1]
    # Only these two in-repository previews share the library directory.
    if ROOT.name == '个人设计系统' and root in (ROOT, ROOT.parent/'动效演示台-v1'):
        return ROOT.parent
    return root


class VersionMismatch(ValueError):
    pass


class Project:
    """One snapshot of the installed declaration and provenance. No compilation or writes."""
    def __init__(self,config_path):
        self.path=project_config(config_path)
        self.root=root=self.path.parents[1]
        self.scope=project_root(self.path)
        self.before={CONFIG:file_bytes(root,CONFIG)}
        if not self.before[CONFIG]:
            raise ValueError('找不到 design/project.json。')
        self.config=config=json.loads(self.before[CONFIG])
        validate_config(config)
        self.mode=project_mode(config)
        self.base=baseline_root(self.scope,self.path.parent,config)
        self.before[LOCK]=file_bytes(root,LOCK)
        self.lock=lock=read_lock(self.before[LOCK],self.mode)
        pinned={key:lock[key] for key in ('version','revision')} if lock else None
        if self.mode=='runtime':
            self.release=pinned
        elif not lock:
            self.release=load_json(inside(self.scope,self.base/'release.json'))
        else:
            if self.base!=root/'system':
                raise ValueError('受管完整副本的固定包须为项目内 system 目录。')
            raw=self.before['system/release.json']=file_bytes(root,'system/release.json')
            # Only upgrade can restore the missing file. A conflicting file is never replaced.
            self.release=pinned if raw is None else json.loads(raw)
            if not isinstance(self.release,dict) or any(self.release.get(k)!=v for k,v in pinned.items()):
                raise VersionMismatch('项目清单与本地固定包构建不符，请从项目历史核对清单和 system/release.json。')
        if not isinstance(self.release,dict) or config['baseline']['version']!=self.release.get('version'):
            raise VersionMismatch('项目声明与固定包版本不符，请核对 design/project.json 和原交付版本。')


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
    if density not in system['project']['densities']:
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
            raise ValueError('本项目固定包未包含材料：'+str(ident))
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


def _compile_entries(config_path, *, candidate=None, project=None):
    config_path = project_config(config_path)
    root = project_root(config_path)
    folder = config_path.parent
    # Candidate builds read the target library without writing to the installed copy.
    if candidate is None:
        config,location,base = project.config,project.base,project.base
        if project.before.get('system/release.json',True) is None:
            raise ValueError('缺少 system/release.json，请从取用源预演 upgrade。')
    else:
        config = candidate
        validate_config(config)
        location = baseline_root(root,folder,config)
        base = inside(ROOT,ROOT/'dist')
    baseline = config['baseline']
    runtime = project_mode(config)=='runtime'
    for file in ('system.json', 'release.json', 'portable.json', 'catalog.json'):
        inside(base, base/file)
    release = project.release if candidate is None and not runtime else load_json(base/'release.json')
    system = load_json(base/'system.json')
    if release['version'] != baseline['version']:
        raise ValueError('固定基线版本不符；请明确选择要采用的版本。')
    portable = load_json(base/'portable.json')
    relative = None if runtime else Path(os.path.relpath(location, folder)).as_posix()
    shared = compile_materials(base,system,portable,config,relative=relative)
    name, theme, materials = config['id'], shared['theme'], shared['materials']
    assets = config.get('assets', {})
    if not isinstance(assets, dict):
        raise ValueError('assets须按角色登记。')
    for role, entry in assets.items():
        if not isinstance(entry, dict) or set(entry) - {'path', 'crop', 'description'} or not entry.get('path'):
            raise ValueError('素材角色缺少本地path：' + role)
        file = local_file(root, folder, entry['path'])
        if not file.is_file():
            raise ValueError('素材不存在：' + role)
    css = '/* Generated project baseline. Edit project.json, not this file. */\n'+shared['css']+'\n'
    navigation=config.get('navigation')
    navigation_bytes=b''
    if navigation:
        if set(navigation)!={'source','prefix'}:raise ValueError('navigation需要source与prefix')
        navigation_bytes=local_file(root, folder, navigation['source']).read_bytes()
        site=json.loads(navigation_bytes)
        for link in [site['home'], *(item['href'] for item in site['items'])]:
            url_path = local_url(navigation['prefix'] + local_url(link))
            inside(root, folder/url_path.split('#')[0].split('?')[0])
    js = '/* Generated project entry. */\n'+'\n'.join(shared['js'])+'\n'
    dev = preview_dir(location, folder)
    checker = None
    if runtime:
        js += RUNTIME_EXPORT
    else:
        js += 'export { PersonalDesign };\n'
        # Single-page clients may still use the first installed global alias.
        js += 'if (typeof window !== "undefined") window.PersonalDesign ??= PersonalDesign;\n'
        # Keep the optional inspector outside the bundle graph. Do not hold up mount().
        checker = Path(os.path.relpath(dev/'check-geometry.js', folder)).as_posix()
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
            'preview_dir':dev, 'preview_source':base if candidate is not None else dev}


def markup_contracts(entry, prior=None):
    """Keep 01 and 08 stable across copy edits. Extend the v2 form probe on explicit upgrade."""
    def sample(spec,props):
        name=spec['factory'].rsplit('.',1)[-1]
        fn=getattr(pds_markup,name)
        return [name,str(inspect.signature(fn)),fn(**props)]
    selected=set(entry['config']['materials'])
    for item in entry['system']['foundations']:
        if item['id'] not in selected:
            continue
        samples=[]
        if 'sampleProps' in item:
            samples.append(sample({'factory':item['id']},item['sampleProps']))
        for control in item.get('controls',[]):
            if 'render' in control:
                spec={'factory':control.get('factory',control['render'])}
                samples.append([control['render'],control.get('aliases',[]),sample(spec,control['props'])])
        if samples:
            yield item['id'],samples
    base=entry['base']
    for row in load_json(inside(base,base/'catalog.json'))['cases']:
        key=row['id']
        spec=entry['portable'][key]
        if key in selected or not any(material_files(entry['portable'],[key])):
            variants=spec.get('variants',{})
            # Reproduce 1.0.0 calls even when the corresponding gallery examples are reworded.
            if key=='effect-01':
                props=dict(label='筛选资料',content='按分类和日期筛选资料。',ident='sample-01')
                yield key,[effect_names(spec),sample(spec,props),*[sample(v,v['props']) for v in variants.values()]]
            elif key=='effect-08' and 'select' in variants:
                menu=dict(label='资料操作',ident='sample-08',items=[
                    dict(value='rename',label='重命名'),dict(value='share',label='分享资料')])
                field=dict(label='进度',name='status',options=['未发放','进行中','已收回'])
                yield key,[effect_names(spec),sample(spec,menu),sample(variants['select'],field),
                           *[sample(v,v['props']) for k,v in variants.items() if k!='select']]
                if prior and 'render/effect-08' in prior and 'render/effect-08/form' not in prior:
                    continue
                choices=[dict(label='甲',value='a'),dict(label='乙',value='b',disabled=True),
                         dict(label='丙',value='c')]
                form=dict(label='进度',name='status',ident='state',selected='c',options=choices)
                yield key+'/form',[sample(spec,dict(menu,items=choices)),sample(variants['select'],form),
                                   sample(variants['select'],dict(form,disabled=True))]
            else:
                yield key,[effect_names(spec),sample(spec,row['props']),
                           *[sample(v,v['props']) for v in variants.values()]]


def runtime_inputs(config_path, materials, version, *, prior=None):
    """Compare the old selection in a fixed project, independent of host edits and paths."""
    entry=_compile_entries(config_path,candidate=dict(schemaVersion=1,id='runtime',materials=materials,
                            baseline=dict(mode='runtime',version=version)))
    system,base=entry['system'],entry['base']
    css,js=material_files(entry['portable'],materials)
    inputs={}
    for name in (*CORE_CSS,*css,'runtime.js',*js,'icons.svg'):
        text=inside(base,base/name).read_text(encoding='utf-8')
        inputs[name]=digest(text.encode())
    # Test both entry generators, plus parameters which only affect non-default choices.
    inputs['entry']=digest(json_bytes([css,js,entry['css'],entry['js']]))
    inputs['theme']=digest(json_bytes([system['project'],system['themes'],
        {k:[t['kind'],t['value'],t.get('heightRatio')] for k,t in system['tokens'].items()}]))
    for key,samples in markup_contracts(entry,prior):
        inputs['render/'+key]=digest(json_bytes(samples))
    return inputs


def compatibility(config_path, lock, origin, target):
    """Source identity, dependency compatibility and local edits are independent."""
    same=bool(origin.get('revision')) and origin==target
    if origin['version']!=target['version']:
        affected=['version']
    elif lock and lock['format']==2:
        expected=lock['inputs']
        actual=runtime_inputs(config_path,lock['materials'],target['version'],prior=expected)
        changed={k for k in expected.keys()|actual.keys() if expected.get(k)!=actual.get(k)}
        # File changes also change the compiled entry. Keep the more specific evidence.
        if len(changed)>1:
            changed.discard('entry')
        affected=sorted(changed)
    else:
        affected=[] if same else ['revision']
    return dict(sameSource=same,compatible=not affected,affected=affected)


def require_compatible(state):
    if not state['compatible']:
        raise ValueError('取用源与项目不兼容，先预演 upgrade。变化项：'+'、'.join(state['affected']))


def project_entries(config_path, *, candidate=None, project=None):
    if candidate is None:
        project=project or Project(config_path)
        if project.mode=='runtime':
            target=load_json(inside(project.base,project.base/'release.json'))
            require_compatible(compatibility(project.path,project.lock,project.release,target))
    return _compile_entries(config_path,candidate=candidate,project=project)


def reference_page(entry, folder):
    config = entry['config']
    name, materials = config['id'], config.get('materials', [])
    release, system = entry['release'], entry['system']
    values, portable = entry['values'], entry['portable']
    density = config.get('density', 'comfortable')
    navigation, navigation_bytes = entry['navigation'], entry['navigation_bytes']
    dev = entry['preview_dir']
    relative = Path(os.path.relpath(dev, folder)).as_posix()
    if not relative.startswith('.'):
        relative = './'+relative
    for file in PREVIEW_FILES:
        source=entry['preview_source']
        if not inside(entry['base'] if source==entry['base'] else folder.parent,source/file).is_file():
            raise ValueError('缺少预览文件：'+file)

    def url(file):
        return json.dumps(relative+'/'+file, ensure_ascii=False)
    spec=importlib.util.spec_from_file_location('pds_foundation_examples',ROOT/'foundation_examples.py')
    preview=importlib.util.module_from_spec(spec);spec.loader.exec_module(preview)
    effective=dict(system)
    effective['tokens']={key:{**token,'value':values[key]} for key,token in system['tokens'].items()}
    selected_effects=sum(ident in portable for ident in materials)
    links=[{'label':'基础材料','href':'#foundations'},{'label':'页面与阅读','href':'#page-baseline'}]
    if selected_effects:links.append({'label':'采用效果','href':'#project-materials'})
    links.append({'label':'版本与来源','href':'#project-source'})
    catalog = load_json(entry['base']/'catalog.json') if selected_effects else None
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



def project_outputs(config_path, *, preview=False, candidate=None, project=None):
    config_path = project_config(config_path)
    root = project_root(config_path)
    folder = config_path.parent
    entry = project_entries(config_path,candidate=candidate,project=project)
    runtime = project_mode(entry['config'])=='runtime'
    if runtime and preview:
        raise ValueError('轻量项目只生成生产入口。请用宿主开发服务预览。')
    # Keep a preview current once the project has opted into it.
    reference = inside(root, folder/'reference.html')
    markup = reference_page(entry, folder) if not runtime and (preview or reference.is_file()) else None
    outputs = {'index.css': entry['css'], 'index.js': entry['js']}
    if markup is not None:
        outputs['reference.html'] = markup
    for name in outputs:
        inside(root, folder/name)
    return entry, {folder/name:text for name,text in outputs.items()}


def working_files(root,before,expected,paths=()):
    """Read only declared paths. A missing file is repairable, an occupied path is a conflict."""
    missing,conflicts=[],[]
    for key in sorted(expected.keys() | set(paths)):
        if inside(root,root/key).is_dir():
            conflicts.append(key)
            continue
        if key not in before:
            before[key]=file_bytes(root,key)
        data=before[key]
        if data is None:
            if key in expected:
                missing.append(key)
        elif key not in expected or digest(data)!=expected[key]:
            conflicts.append(key)
    return missing,conflicts


def status_outputs(project,*,external):
    """Compare only generated entry bytes, using the same compiler as build or delivery."""
    expected=project.lock['files']
    entry,outputs=project_outputs(project.path,candidate=project.config if external else None,project=project)
    changed=any(digest(text.encode())!=expected[key] for path,text in outputs.items()
                if (key:=path.relative_to(project.root).as_posix()) in expected)
    if project.mode=='runtime':
        return changed,set(),set()
    selected=project.config['materials']
    css,js=material_files(entry['portable'],selected)
    return changed,set(selected).intersection(entry['portable']),{'system/'+name for name in (*css,*js)}


def project_status(project,target,*,allowed=None,entries=()):
    root,lock,mode=project.root,project.lock,project.mode
    release=project.release
    state=compatibility(project.path,lock,release,target)
    result=dict(project=str(root),mode=mode,version=release['version'],revision=release.get('revision'),
                managed=bool(lock),needsUpgrade=not state['compatible'],**state)
    upgrade='upgrade 项目目录'
    if not lock:
        if not release.get('revision'):
            result['notice']='旧副本缺少 revision，无法仅按版本号确定取用源。'
        if project.base!=root/'system':
            result['next']='build --project 项目目录'
        else:
            result['next']=upgrade if state['sameSource'] else upgrade+' --from 可信旧取用源'
        return result

    external=allowed is not None
    expected=lock['files']
    unknown=expected.keys()-allowed if external else set()
    before=project.before.copy()
    known={key:value for key,value in expected.items() if key not in unknown}
    missing,conflicts=working_files(root,before,known,[REFERENCE] if mode=='full' else ())
    # An omitted reference page and its development assets are optional in a stripped copy.
    optional=[key for key in missing if key==REFERENCE or
              (key.startswith('design/preview/') and before.get(REFERENCE) is None)]
    required=set(missing)-set(optional)

    # A different compiler can't establish whether the original project settings changed.
    changed=None
    install=False
    if state['compatible'] and not unknown and (external or not (required or conflicts)):
        changed,selected,paths=status_outputs(project,external=external)
        if mode=='full':
            new=paths-expected.keys()
            if new:
                _,occupied=working_files(root,before,{},new)
                conflicts.extend(occupied)
                install=True
            if 'system/portable.json' not in required and 'system/portable.json' not in conflicts:
                install=install or not selected.issubset(json.loads(before['system/portable.json']))
    if 'materials' in lock and lock['materials']!=project.config['materials']:
        changed=True
    result.update(lockFormat=lock['format'],missingFiles=missing,changedFiles=conflicts,configChanged=changed)
    if optional:
        result['optionalMissing']=optional
    if unknown:
        result['unknownFiles']=sorted(unknown)
    legacy=mode=='runtime' and lock['format']==1
    if legacy:
        result['notice']='旧轻量清单只认原构建。预演 upgrade 后用 --apply 写入兼容记录。'

    if conflicts:
        action='先核对受管文件的本地改动或同名文件。'
    elif unknown:
        action=upgrade+' --from 可信旧取用源'
    elif not state['compatible'] or legacy or install:
        action=upgrade
    elif required and required<=set(entries):
        action='connect 项目目录'
    elif required-{'design/index.css','design/index.js'}:
        action=upgrade
    elif changed or required:
        action='build --project 项目目录'
    elif optional==[REFERENCE]:
        action='preview --project 项目目录'
    else:
        action='check --project 项目目录'
    result['next']=action
    return result


def build(config_path, *, preview=False, project=None):
    project=project or Project(config_path)
    entry,outputs=project_outputs(project.path,preview=preview,project=project)
    root,mode,lock=project.scope,project.mode,project.lock
    release=entry['release']
    updates={path.relative_to(root).as_posix():text.encode('utf-8') for path,text in outputs.items()}
    # In-repository previews share one parent and never have a project lock.
    before=project.before.copy() if root==project.root else {}
    if lock:
        hashes=lock['files'].copy()
        expected={key:hashes[key] for key in updates if key in hashes}
        _,conflicts=working_files(root,before,expected,updates)
        if conflicts:
            raise ValueError('已有本地改动，未覆盖：'+'、'.join(conflicts))
        hashes.update({key:digest(data) for key,data in updates.items()})
        updates[LOCK]=lock_bytes(project.path,project.config,release,hashes,previous=lock)
    else:
        before.update({key:file_bytes(root,key) for key in updates})
    apply_files(root,before,updates)
    return {'version':release['version'],'baselinePath':entry['config']['baseline'].get('path'),
            'mode':mode,'materials':entry['config'].get('materials',[]),
            'preview':any(p.name=='reference.html' for p in outputs)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    try:
        result = build(args.config, preview=args.preview)
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error))
    print('Built project', result['version'], result['baselinePath'])
