"""Check project pages and standalone offline deliveries using the selected local copy."""
import json
import os
from pathlib import Path

from pds_links import Site
from pds_local import file_bytes, inside, local_file
from pds_review import audit
from project import (CONFIG, CORE_FILES, LOCK, REFERENCE, RUNTIME_FILES, digest, entry_dependencies,
                     inline_entries, load_json, project_entries)


class CheckError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def html_pages(root, base):
    for directory, dirs, files in os.walk(root):
        folder = Path(directory)
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in
                   {'node_modules', '归档', 'tmp', '__pycache__'} and folder/d != base
                   and not (folder/d/CONFIG).is_file()]
        yield from (folder/name for name in sorted(files) if name.lower().endswith(('.html','.htm')))


def checked_entry(project, *, targeted):
    root,config_path,config=project.root,project.path,project.config
    entry = project_entries(config_path,project=project)
    for name, kind in [('index.css', 'css'), ('index.js', 'js')]:
        generated = inside(root, config_path.parent/name)
        if not generated.is_file():
            raise CheckError('missing-project-entry', '缺少 '+name+'，请执行 build。')
        if generated.read_text(encoding='utf-8') != entry[kind]:
            raise CheckError('stale-project', name+' 与项目配置不同，请执行 build。')
    mode,record=project.mode,project.lock
    if not record or (mode=='full' and not targeted):
        return entry
    if mode=='runtime':
        files=RUNTIME_FILES
        if targeted and record['format']==2 and record['materials']!=config['materials']:
            raise CheckError('stale-project','轻量清单与项目取用材料不同，请核对配置。')
    else:
        # Verify the installed production inputs, independent of optional previews.
        styles,scripts=entry_dependencies(entry['portable'],config['materials'])
        files={'design/index.css','design/index.js','system/catalog.json'}
        files.update('system/'+name for name in (*CORE_FILES,*styles,*scripts))
    for key in sorted(files):
        data=file_bytes(root,key)
        if data is None or record['files'].get(key)!=digest(data):
            raise CheckError('stale-project','交付文件缺失或与清单不同：'+key)
    return entry


def checked_pages(site, root, entries, base=None):
    candidates = (local_file(root,root,name) for name in entries) if entries else html_pages(root,base)
    pages = list(dict.fromkeys(candidates))
    for page in pages:
        if page.suffix.lower() not in {'.html','.htm'}:
            raise CheckError('invalid-entry','--entry 只接受 HTML 入口。')
        doc=site.inspect(page)
        if site.profile=='offline':
            if entries and not doc.has_markup:
                raise CheckError('invalid-entry',page.relative_to(root).as_posix()+' 未发现 HTML 标签。')
            site.check_offline_page(page)
    return pages


def page_dependencies(site, root, pages):
    # Report only files reached from each page, not separately verified project inputs.
    return {page.relative_to(root).as_posix():sorted(
        Path(os.path.relpath(f,root)).as_posix() for f in site.reachable([page])-{page}) for page in pages}


def check_delivery(root, entries, source, *, profile='offline'):
    """Check an explicit set of pages only when the directory has no project configuration."""
    # A missing configuration in a managed project must not bypass its checks.
    if not root.is_dir():
        raise ValueError('交付目录不存在或不是目录：'+str(root))
    if (inside(root,root/LOCK).exists() or
            inside(root,root/'system/pds_review.py').is_file() and inside(root,root/'system/release.json').is_file()):
        raise ValueError('项目缺少 design/project.json，请从项目历史恢复原配置。')
    if profile!='offline' or not entries:
        command='check --project '+json.dumps(root.as_posix(),ensure_ascii=False)+' --profile offline --entry index.html'
        raise ValueError('缺少 design/project.json。仅检查成品请用 '+command+'，将 index.html 换成实际入口。')
    site=Site(root,profile='offline')
    paths=checked_pages(site,root,entries)
    site.finish()
    dist=source/'dist'
    system=load_json(inside(source,dist/'system.json'))
    review=audit(site,paths,dist,system,None)
    dependencies=page_dependencies(site,root,paths)
    remaining='仅静态检查所列成品页面的结构和本地依赖。请双击打开各页，实测离线加载、视觉与交互。'
    if site.deferred:
        remaining+='按 deferred 核对运行时依赖。'
    return {'ok':True,'profile':'offline','target':'delivery','managed':False,
            'pages':list(dependencies),'businessPages':list(dependencies),'dependencies':dependencies,
            'status':'warning' if review['warnings'] else 'review','deferred':sorted(site.deferred),
            **review,'remaining':remaining+review.get('remaining','')}


def check_project(project, full=False, *, profile='project', entries=(), web_root=None):
    host = profile=='host'
    targeted = profile=='offline' and bool(entries)
    root,config_path,config,base=project.root,project.path,project.config,project.base
    entry=checked_entry(project,targeted=targeted)
    js, css = config_path.parent/'index.js', config_path.parent/'index.css'
    public = inside(root, root/(web_root or '.'))
    if not public.is_dir():
        raise CheckError('invalid-web-root','网站根目录不存在。')
    runtime=project.mode=='runtime'
    site = Site(project.scope, profile=profile, web_root=public,
                inline_entries=(lambda page:inline_entries(entry,config_path.parent,page)) if runtime else None,
                protected=(js,css) if runtime else (base,js,css,root/REFERENCE))
    paths = checked_pages(site,root,entries,base)
    pages,unresolved = [], set()
    for page in paths:
        doc = site.docs[page]
        label = page.relative_to(root).as_posix()
        styled = css in doc.styles or 'style' in doc.embedded
        scripted = js in site.scripts(page) or 'script' in doc.embedded
        if not styled or not scripted or config['id'] not in doc.scopes:
            if not host:
                hint = '轻量单页用 inline --project 项目目录 --entry '+label+' 生成内嵌入口。' if runtime else ''
                raise CheckError('missing-project-entry', label+' 未共同使用项目CSS/JS或项目作用域。'+hint)
            unresolved.add(label)
        pages.append(label)
    site.inspect(css)
    site.inspect(js)
    site.finish()
    business=[p for p in pages if p!=REFERENCE]
    review=audit(site,paths,base,entry['system'],config,full=full,readonly=targeted)
    if not business:
        site.deferred.add('未发现业务页面。请核对交付入口，参考页只能展示材料。')
    for label in business:
        counts=review['staticCoverage'][label]
        if label in unresolved or not counts['controls']:
            detail=('未发现项目根' if not counts['roots'] else '项目根内未发现静态控件'
                    if not counts['controls'] else '打包后的 CSS 或 JS 无法逐项对应')
            site.deferred.add(f"{label} {detail}。在浏览器确认 {config['id']} 已挂载、样式生效且页面可用。")
    result=project_review(review,site,root,entry['system'],runtime,business)
    if targeted:
        result.update(target='project',projectId=config['id'],projectMode=project.mode,
                      managed=bool(project.lock),dependencies=page_dependencies(site,root,paths))
        result['remaining']='请逐页实测离线加载、挂载、视觉与交互。'+result['remaining']
    return {'ok':True,'version':project.release['version'],'profile':profile,**result,
            'pages':pages,'businessPages':business,
            'portableMaterials':[ident for ident in config['materials'] if ident in entry['portable']]}


def project_review(review,site,root,system,runtime,business):
    browser=[key for key in review['ran']
             if 'checkGeometry' in system.get('feedback',{}).get(key,{}).get('via',[])]
    if review['mode']=='full':
        remaining='首次在双主题下等布局停稳，运行 PersonalDesign.checkGeometry()。'
    elif browser:
        remaining='停稳后运行 PersonalDesign.checkGeometry(document, '+json.dumps(browser)+')。'
    elif review['pageReview']:
        remaining='在 pageReview 所列页面实测受影响的操作，停稳后运行 PersonalDesign.checkGeometry()。'
    elif review['ran']:
        remaining='复查受影响的操作。'
    else:
        remaining='静态输入未变。'
    if browser and review['pageReview']:
        remaining+='脚本或样式影响范围不明时，在 pageReview 所列页面检查全部适用项。'
    if browser or review['mode']=='full' or review['pageReview']:
        remaining+='未命中目标时先核对页面和触发状态。'
        if runtime:
            remaining+='在开发服务中显式导入同一取用源的 check-geometry.js，将入口导出的 PersonalDesign 传给 installGeometry。'
        elif inside(root,root/'design/preview/check-geometry.js').is_file():
            remaining+='本机预览自动加载，其他地址可加 ?pds-check=1。自动化先确认 await PersonalDesign.checkReady 返回 true。'
        else:
            remaining+='本副本未含开发检查器，请在含 design/preview 的开发副本中复查。'
    browser_ids=set(browser)
    if business and browser_ids & {'U24','U46','U50'}:
        remaining+='先在日常桌面看构图并完成任务。允许自然滚动，可用 PersonalDesign.measureView() 核对焦点与遮挡，见《材料采用》。'
    if browser_ids & {'U46','U49','U50','U51'}:
        remaining+='用真实数据核对布局和状态，几何结果的 warnings 仅供判断，保留有意设计。'
    if review['warnings']:
        remaining+=f"警告不阻断交付。可用 brief {review['warnings'][0]['id']} 查看首条警告的修法和复查步骤。"
    remaining+=review.get('remaining','')
    recommended=any(page['suggestions'] for page in review['motion'])
    if recommended:
        remaining+='按 motion 定位可补的反馈，已有等效交互可略过。'
    if site.deferred:
        remaining+='按 deferred 核对入口与运行时依赖。'
    needs_review=review['manual'] or recommended or site.deferred or browser or review['pageReview']
    return {'deferred':sorted(site.deferred),
            'status':'warning' if review['warnings'] else 'review' if needs_review else 'ok',
            **review,'remaining':remaining}
