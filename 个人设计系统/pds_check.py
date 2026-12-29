"""Read-only checks for a project or a set of offline HTML deliveries."""
from pathlib import Path
import os

from pds_links import Site
from pds_local import inside, local_file
from pds_review import audit
from project import (BUILD_CONFLICT_HINT, CONFIG, inline_entries, load_json, project_entries,
                     validate_assets, working_files)


class CheckError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def html_pages(root):
    for directory, dirs, files in os.walk(root):
        folder = Path(directory)
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in
                         {'node_modules', '归档', 'tmp', '__pycache__', 'build', 'dist', 'coverage',
                          'htmlcov', 'playwright-report', 'test-results', 'storybook-static'} and
                         not (folder/d).is_symlink() and not (folder/d/CONFIG).is_file())
        yield from (folder/name for name in sorted(files) if name.lower().endswith(('.html', '.htm')))


def checked_entry(project):
    """Use the project's verified bytes for both inline generation and page checks."""
    config = project.config
    files, missing, conflicts = working_files(project.root, config['files'])
    if conflicts:
        raise CheckError('stale-project', '、'.join(conflicts)+' 未通过 design/project.json 的散列核对。'+BUILD_CONFLICT_HINT)
    if missing:
        raise CheckError('missing-project-entry', '缺少 '+'、'.join(missing)+'，请从项目历史恢复或用匹配的库执行 build。')
    if project.same_source:
        expected = project_entries(project.path, project=project)
        for kind in ('css', 'js'):
            name = 'design/index.'+kind
            if files[name] != expected[kind].encode():
                raise CheckError('stale-project', name+' 与项目配置不同，请执行 build。')
    else:
        validate_assets(project.root, project.path.parent, config['assets'])
    return dict(config=config, css=files['design/index.css'].decode(), js=files['design/index.js'].decode())


def checked_pages(site, entries):
    root = site.root
    candidates = (local_file(root, root, name) for name in entries) if entries else html_pages(root)
    pages = list(dict.fromkeys(candidates))
    for page in pages:
        if page.suffix.lower() not in {'.html', '.htm'}:
            raise CheckError('invalid-entry', '--entry 只接受 HTML 入口。')
        doc = site.inspect(page)
        if entries and not doc.has_markup:
            raise CheckError('invalid-entry', page.relative_to(root).as_posix()+' 未发现 HTML 标签。')
        if site.profile == 'offline':
            site.check_offline_page(page)
    site.finish()
    return pages


def report(site, paths, base, system, config):
    review = audit(site, paths, base, system, config)
    pages = [p.relative_to(site.root).as_posix() for p in paths]
    result = dict(ok=True, profile=site.profile, status='warning' if review['warnings'] else 'review',
                  **review, pages=pages, businessPages=pages)
    if site.profile == 'offline':
        # Exclude separately verified design files unless a page actually links to them.
        result['dependencies'] = {
            label: sorted(p.relative_to(site.root).as_posix() for p in site.reachable([page]) - {page})
            for label, page in zip(pages, paths)
        }
    return result


def finish(result, site, remaining):
    if any(site.docs[site.root / page].has_script or site.docs[site.root / page].imports
           for page in result['pages']):
        remaining += '业务脚本单独变化时，也要实测受影响的操作和返回状态。'
    if site.deferred:
        remaining += '逐项核对 deferred 中的待确认事项。'
    if result['warnings']:
        remaining += f"案例警告仅供复核，可用 brief {result['warnings'][0]['id']} 查看修法。"
    return dict(result, deferred=sorted(site.deferred), remaining=result.get('remaining', '')+remaining)


def check_delivery(root, entries, source, *, profile='offline'):
    if not root.is_dir():
        raise ValueError('交付目录不存在或不是目录：'+str(root))
    if inside(root, root/CONFIG).exists():
        raise ValueError('目录包含 design/project.json，请按项目检查。')
    if profile != 'offline' or not entries:
        raise ValueError('缺少 design/project.json。检查独立成品请指定 --profile offline --entry index.html，换成实际入口。')
    site = Site(root, profile='offline')
    pages = checked_pages(site, entries)
    base = source/'dist'
    result = report(site, pages, base, load_json(inside(source, base/'system.json')), None)
    result.update(target='delivery', managed=False)
    return finish(result, site, '仅静态检查所列页面和本地依赖。请双击打开各页，实测离线加载、视觉和交互。')


def check_project(project, *, profile='project', entries=(), web_root=None):
    if profile == 'host' and not entries:
        raise CheckError('missing-entry', '宿主检查须用 --entry 指定 HTML 入口。')
    if profile not in {'project', 'host', 'offline'} or (profile != 'host' and web_root is not None):
        raise CheckError('invalid-profile', '--web-root 仅适用于 host。')
    root, design, config = project.root, project.path.parent, project.config
    public = inside(root, root/(web_root or '.'))
    if not public.is_dir():
        raise CheckError('invalid-web-root', '网站根目录不存在。')
    entry = checked_entry(project)
    js, css = design/'index.js', design/'index.css'
    site = Site(root, profile=profile, web_root=public, protected=(js, css),
                overrides={js: entry['js'], css: entry['css']},
                inline_entries=lambda page: inline_entries(entry, design, page))
    site.inspect(css)
    site.inspect(js)
    paths = checked_pages(site, entries)
    portable = load_json(inside(project.base, project.base/'portable.json'))
    selected = list(project.selected)
    result = report(site, paths, project.base, project.system, dict(config, materials=selected))
    for path, label in zip(paths, result['pages']):
        doc = site.docs[path]
        coverage = result['staticCoverage'][label]
        styled = css in site.reachable([path], 'styles') or 'style' in doc.embedded
        scripted = js in site.scripts(path) or 'script' in doc.embedded
        if profile != 'host' and not (styled and scripted and coverage['roots']):
            raise CheckError('missing-project-entry', label+' 未共同使用项目 CSS、JS 和项目作用域。'
                             '双击页可用 inline --project 项目目录 --entry '+label+' 生成内嵌入口。')
        if not coverage['roots']:
            detail = '未发现项目根'
        elif not coverage['controls']:
            detail = '项目根内未发现静态控件'
        elif not styled or not scripted:
            detail = '打包后的 CSS 或 JS 无法逐项对应'
        else:
            continue
        site.deferred.add(f"{label} {detail}。在浏览器确认 {config['id']} 已挂载、样式生效且页面可用。")
    if not paths:
        site.deferred.add('未发现业务页面，请核对交付入口。')
    result.update(target='project', managed=True, projectId=config['id'], version=config['baseline']['version'],
                  portableMaterials=[key for key in selected if key in portable], **project.notice())
    remaining = ('请逐页双击打开，实测离线加载、挂载、双主题布局和交互。' if profile == 'offline' else
                 '请在浏览器实测双主题布局和交互。仅在库内预览或已配置检查器的开发服务中，'
                 '可在布局停稳后运行 PersonalDesign.checkGeometry()。')
    if not project.same_source:
        remaining += '已按项目登记的散列核对五份文件，未验证现有配置能否重建这些文件。'
    return finish(result, site, remaining)
