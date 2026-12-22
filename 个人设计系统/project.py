#!/usr/bin/env python3
"""Generate a scoped project entry from a fixed foundation."""
from pathlib import Path
import argparse, json, os, re, importlib.util, html

import sys
sys.dont_write_bytecode = True
from pds_local import absolute, boundary, inside, local_file, local_url, write
from pds_markup import theme_picker

ROOT = Path(__file__).resolve().parent

CORE_CSS = ('tokens.css', 'primitives.css', 'layouts.css', 'choice.css')
CORE_FILES = (*CORE_CSS, 'runtime.js', 'icons.svg', 'system.json', 'release.json', 'portable.json',
              'foundation-preview.js', 'feedback-preview.js')


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def material_files(portable, materials):
    css = {file for ident in materials if ident in portable for file in portable[ident].get('css', [])}
    js = {file for ident in materials if ident in portable for file in portable[ident].get('js', [])}
    for file in css | js:
        if not re.fullmatch(r'[a-z][\w.-]*\.(?:css|js)', file):
            raise ValueError('材料依赖名称无效：'+file)
    return sorted(css - set(CORE_CSS)), sorted(js - {'runtime.js'})


def project_root(config_path):
    config_path = absolute(config_path)
    if config_path.name != 'project.json' or config_path.parent.name != 'design':
        raise ValueError('只接受项目 design/project.json。')
    root = boundary(config_path.parents[1])
    inside(root, config_path)
    # Only these two in-repository previews share the library directory.
    if ROOT.name == '个人设计系统' and root in (ROOT, ROOT.parent/'动效演示台-v1'):
        return ROOT.parent
    return root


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


def project_entries(config_path):
    config_path = absolute(config_path)
    root = project_root(config_path)
    folder = config_path.parent
    config = load_json(config_path)
    allowed = {'schemaVersion', 'id', 'baseline', 'density', 'theme', 'tokens', 'materials', 'assets', 'navigation'}
    if set(config) - allowed or config.get('schemaVersion') != 1:
        raise ValueError('项目配置字段或schemaVersion无效。')
    name = config.get('id', '')
    if not re.fullmatch(r'[a-z][a-z0-9-]*', name):
        raise ValueError('项目id使用小写字母、数字和连字符。')
    baseline = config.get('baseline', {})
    if set(baseline) != {'path', 'version'}:
        raise ValueError('baseline须包含path和version。')
    base = local_file(root, folder, baseline['path'])
    for file in ('system.json', 'release.json', 'portable.json', 'catalog.json'):
        inside(base, base/file)
    release = load_json(base/'release.json')
    system = load_json(base/'system.json')
    if release['version'] != baseline['version']:
        raise ValueError('固定基线版本不符；请明确选择要采用的版本。')
    density = config.get('density', 'comfortable')
    if density not in system['project']['densities']:
        raise ValueError('未知密度：' + str(density))
    overrides = config.get('tokens', {})
    if not isinstance(overrides, dict) or set(overrides) - system['tokens'].keys():
        raise ValueError('存在未登记的公开参数。')
    theme = config.get('theme', system['project']['theme'])
    values = theme_values(system, theme, density, overrides)
    materials = config.get('materials', [])
    available = {f['id'] for f in system['foundations']}
    portable = load_json(base/'portable.json')
    available |= set(portable)
    if not isinstance(materials, list):
        raise ValueError('materials须为材料ID列表。')
    for ident in materials:
        if not isinstance(ident, str) or ident not in available:
            raise ValueError('本项目固定包未包含材料：'+str(ident))
    extra_css, extra_js = material_files(portable, materials)
    for name_in_package in (*CORE_CSS, 'runtime.js', 'icons.svg', *extra_css, *extra_js):
        if not inside(base, base/name_in_package).is_file():
            raise ValueError('缺少项目基准文件：'+str(base/name_in_package))
    assets = config.get('assets', {})
    if not isinstance(assets, dict):
        raise ValueError('assets须按角色登记。')
    for role, entry in assets.items():
        if not isinstance(entry, dict) or set(entry) - {'path', 'crop', 'description'} or not entry.get('path'):
            raise ValueError('素材角色缺少本地path：' + role)
        file = local_file(root, folder, entry['path'])
        if not file.is_file():
            raise ValueError('素材不存在：' + role)
    relative = Path(os.path.relpath(base, folder)).as_posix()
    def url(file):
        return json.dumps(relative + '/' + file, ensure_ascii=False)
    scope = f'.pds[data-pds-project="{name}"]'
    css = ['/* Generated project baseline. Edit project.json, not this file. */']
    css.extend('@import url(' + url(file) + ');' for file in CORE_CSS)
    css.extend([declarations(scope, values), theme_css(scope, system, values, density, overrides)])
    navigation=config.get('navigation')
    navigation_bytes=b''
    if navigation:
        if set(navigation)!={'source','prefix'}:raise ValueError('navigation需要source与prefix')
        navigation_bytes=local_file(root, folder, navigation['source']).read_bytes()
        site=json.loads(navigation_bytes)
        for link in [site['home'], *(item['href'] for item in site['items'])]:
            url_path = local_url(navigation['prefix'] + local_url(link))
            inside(root, folder/url_path.split('#')[0].split('?')[0])
    js = '/* Generated project entry. */\nimport ' + url('runtime.js') + ';\n'
    js += 'export const project = Object.freeze(' + json.dumps(
        {'id': name, 'version': release['version'], 'release': release['version'],
         'theme': theme, 'themes': list(system['themes']), 'materials': materials, 'assets': assets}, ensure_ascii=False) + ');\n'
    js += 'export function assetURL(role){const asset=project.assets[role];if(!asset)throw new Error("未登记素材角色："+role);return new URL(asset.path,import.meta.url).href;}\n'
    js += 'function roots(root){return [...(root.matches?.(\'.pds[data-pds-project="' + name + '"]\')?[root]:[]),...root.querySelectorAll(\'.pds[data-pds-project="' + name + '"]\')];}\n'
    js += 'const picker = ' + json.dumps(theme_picker(system, theme), ensure_ascii=False) + ';\n'
    js += """export function mount(root=document){
  roots(root).forEach(el=>{
    el.querySelectorAll('[data-pds-theme-picker]').forEach(slot=>{
      if(!slot.children.length && slot.closest('.pds[data-pds-project]')===el) slot.innerHTML=picker;
    });
    window.PersonalDesign.mount(el);
  });
  return root;
}
"""
    js += 'export function destroy(root=document){roots(root).forEach(el=>window.PersonalDesign.destroy(el));}\n'
    css[:0]=['@import url('+url(file)+');' for file in extra_css]
    if extra_js:
        split=js.index('export const project')
        js=js[:split]+''.join('import '+url(file)+';\n' for file in extra_js)+js[split:]
    return {'config': config, 'base': base, 'release': release, 'system': system, 'values': values,
            'portable': portable, 'css': '\n'.join(css)+'\n', 'js': js,
            'navigation': navigation, 'navigation_bytes': navigation_bytes}


def reference_page(entry, folder):
    config = entry['config']
    name, materials = config['id'], config.get('materials', [])
    release, system = entry['release'], entry['system']
    values, portable = entry['values'], entry['portable']
    density = config.get('density', 'comfortable')
    navigation, navigation_bytes = entry['navigation'], entry['navigation_bytes']
    relative = Path(os.path.relpath(entry['base'], folder)).as_posix()
    for file in ('foundation-preview.js', 'feedback-preview.js'):
        if not inside(entry['base'], entry['base']/file).is_file():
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
    nav=preview._markup.site_header(json.loads(navigation_bytes),prefix=navigation['prefix'],current='项目基准') if navigation else preview._markup.page_header(links,brand='项目设计基准')
    has_controls=bool(set(materials)&{'button','field','selection','table','panel-notice','context-actions','checkbox','disclosure','overlay-panel','switch'})
    toc='<aside class="pds-page-toc"><p>本项目基准</p><a href="#foundation-group-language">视觉语言</a>'+('<a href="#foundation-group-controls">控件与状态</a>' if has_controls else '')+'<a href="#foundation-group-composition">页面组合</a><a href="#page-baseline">阅读与布局原则</a>'+('<a href="#project-materials">采用的 '+str(selected_effects)+' 项效果</a>' if selected_effects else '')+'<a href="#project-source">版本与来源</a></aside>'
    intro=preview._markup.page_intro('从同一份基准，组合这个项目。','这里展示本项目正在使用的视觉语言与控件。先看真实效果，再查看实现与边界。',eyebrow=name+' / 项目设计基准',meta='固定版本 '+release['version']+' · '+str(selected_effects)+' 项动效材料' if selected_effects else '固定版本 '+release['version']+' · 基础控件与页面组合')
    baseline_preview='<section id="page-baseline" class="pds-page-section"><header class="pds-section-title"><h2>页面与阅读</h2><p>先安排内容关系，再选择控件和效果。标题静态，辅助操作在有用时出现。</p></header><div class="pds-start-grid"><div class="pds-start-item"><h3>同层对齐，留白成组</h3><p>正文有合适的行宽；工具围绕主要任务安排，收起次要内容后不留下空列。</p></div><div class="pds-start-item"><h3>细节来自同一个来源</h3><p>字形、轮廓、交互与反馈共同复用。展开、退出和空状态也保持完整。</p></div></div></section>'
    provenance=preview._markup.disclosure('版本与来源','<p>项目 '+html.escape(name)+'，固定版本 '+html.escape(release['version'])+'，密度 '+html.escape(density)+'。</p><p>配置控制本项目的颜色、字体、间距和材料选择。修改后重新生成统一入口。</p><p><a href="project.json">查看项目配置</a></p>',ident='project-source')
    catalog = load_json(entry['base']/'catalog.json') if selected_effects else None
    reference='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(name)+' · 项目设计基准</title><link rel="icon" href="data:,"><link rel="stylesheet" href="index.css"><body class="pds pds-reference-page pds-page-root" data-pds-project="'+name+'">'+nav+'<main class="pds-page pds-designed-page">'+intro+'<div class="pds-document-grid">'+toc+'<div class="pds-document-main">'+preview.render(effective,catalog=catalog,materials=materials)+baseline_preview+provenance+'</div></div></main><script type="module">import {mount} from "./index.js"; import '+url('foundation-preview.js')+'; mount(document);</script></body></html>'
    return reference


def build(config_path, *, preview=False):
    config_path = absolute(config_path)
    root = project_root(config_path)
    folder = config_path.parent
    entry = project_entries(config_path)
    # Keep a preview current once the project has opted into it.
    reference = inside(root, folder/'reference.html')
    markup = reference_page(entry, folder) if preview or reference.is_file() else None
    outputs = {'index.css': entry['css'], 'index.js': entry['js']}
    if markup is not None:
        outputs['reference.html'] = markup
    for name in outputs:
        inside(root, folder/name)
    for name, text in outputs.items():
        write(root, folder/name, text)
    return {'version': entry['release']['version'], 'baselinePath': entry['config']['baseline']['path'],
            'materials': entry['config'].get('materials', []), 'preview': markup is not None}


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
