#!/usr/bin/env python3
"""Build the library previews and check the publication and toolkit boundaries."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import re
from runpy import run_path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT/'个人设计系统'
LAB = ROOT/'动效演示台-v1'
DIST = SYSTEM/'dist'
DELIVERY = ROOT/'output/delivery'
READMES = ('README.md', 'README.en.md')
SOURCE_KIB, PACKAGE_KIB = 152, 120
ENTRIES = tuple(f'{host}/skills/personal-frontend/{file}' for host in ('.agents','.workbuddy')
                for file in ('SKILL.md','scripts/pds.py','agents/openai.yaml'))

sys.path.insert(0, str(SYSTEM))
from project import (TOOLS, compile_materials, ensure_current, license_text, load_json,
                     project_entries, reference_page)
from pds_local import apply_files, inside, marked, write
from pds_compile import PROJECT_DATA, entry_sources, inline_blocks
from pds_links import Site, refresh_inline
from pds_review import audit, stamp
from preview import GUIDES, HOME_PAGES, SAMPLES, public_file, public_paths

SAMPLE_DIRS = tuple(ROOT/'整页样板'/p['folder'] for p in SAMPLES.values() if 'folder' in p)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory():
    """Only the CLI, guides, examples and compiled materials go in the toolkit."""
    from build import release_assets
    from examples import PAGES, sources
    assets,_ = release_assets(load_json(inside(ROOT, DIST/'portable.json')))
    files = {ROOT/name for name in ('LICENSE',*READMES,'AGENTS.md',*ENTRIES)}
    files.update(SYSTEM/name for name in (*GUIDES,*TOOLS,'export.py','examples/__init__.py',
                                          'templates/project.json','templates/DESIGN.md'))
    for _,module in PAGES.values():
        files.update(sources(module))
    files.update(DIST/name for name in assets)
    return files


def delivery_guides():
    """Keep the entry points short and ship the complete examples beside them."""
    overrides = {}
    for name in (*READMES,'AGENTS.md'):
        path = inside(ROOT, ROOT/name)
        text = path.read_text(encoding='utf-8')
        if name == 'AGENTS.md':
            text = marked(text,'source',tail=True)[0]
        else:
            text = re.sub(r'<!-- pds:source -->.*?<!-- /pds:source -->', '', text, flags=re.S)
            require('pds:source' not in text, f'{name} 源码区段不完整')
            intro, demo, rest = marked(text, 'demo')
            start, details, footer = marked(rest, 'tutorial')
            tutorial = name.replace('README', 'TUTORIAL')
            demo_title, guide_title = (('设备台账示例', '项目接入与使用教程') if name == 'README.md'
                                       else ('Inventory demo', 'Project tutorial'))
            anchor = guide_title.lower().replace(' ', '-')
            text = (f'{intro}\n\n[{demo_title}]({tutorial})\n\n{start}\n\n'
                    f'[{guide_title}]({tutorial}#{anchor})\n\n{footer}')
            overrides[ROOT/tutorial] = (f'# {demo_title}\n\n[← {name}]({name})\n\n{demo}\n\n'
                                        f'## {guide_title}\n\n{details}')
        overrides[path] = text
    return {p: re.sub(r'\n{3,}', '\n\n', body).rstrip()+'\n' for p,body in overrides.items()}


def target():
    version = load_json(inside(ROOT, DIST/'release.json'))['version']
    require(re.fullmatch(r'\d+\.\d+\.\d+', version), '版本号格式无效')
    return DELIVERY/f'Personal-Design-System-{version}.zip'


def check_documents(files, *, shipped=False, root=ROOT):
    """Follow document links, limiting shipped links to files in the archive."""
    docs = {path for path in files if path.suffix=='.md'}
    if not shipped:
        docs.add(root/'工具/维护.md')
        docs.update((root/'整页样板').glob('*/DESIGN.md'))
    for path in files | docs:
        require(inside(root,path).is_file(), f'缺少文件：{path.relative_to(root)}')
    text = {p:p.read_text(encoding='utf-8') for p in docs}
    size = sum(len(value.encode('utf-8')) for value in text.values())
    limit = PACKAGE_KIB if shipped else SOURCE_KIB
    require(size <= limit*1024, f'Markdown 共 {size} 字节，超过 {limit} KiB')
    release = load_json(root/SYSTEM.name/'dist/release.json')
    for name in READMES:
        require(text[root/name].splitlines()[0].endswith(release['version']),f'{name} 首行版本过期')
        if not shipped:
            version=release['version']
            require(f'/releases/download/v{version}/Personal-Design-System-{version}.zip)' in text[root/name],
                    f'{name} 下载链接与构建版本不符')
    for section in ('rules', 'brief', 'author-check'):
        marked(text[root/'AGENTS.md'], section)
    skills = [text[root/key] for key in ENTRIES if key.endswith('SKILL.md')]
    require(len(set(skills))==1,'请同步两个宿主的 SKILL.md')
    # A link to a test fixture must resolve. Its imports belong to the temporary host.
    if not shipped:
        text.update({p:'' for p in (root/'工具').iterdir() if p.suffix in {'.jsx','.mjs'}})
    site = Site(root, allowed=files if shipped else None, overrides=text, profile='project')
    for path in sorted(docs):
        site.inspect(path)
    site.finish()
    return dict(markdownFiles=len(docs), markdownBytes=size, localLinks=site.count)


def sample_config(text):
    """Only accept a single explicit project declaration."""
    spec = re.findall(r'^const project = Object\.freeze\((\{.*\})\);$',text,re.M)
    require(len(spec)==1,'样板缺少唯一的 project 配置')
    return spec[0],json.loads(spec[0])


def sample_block(text,kind,name):
    start, end = '/* pds:'+kind+' ', '/* /pds:'+kind+' */'
    require(text.count(start)==text.count(end)==1,f'{name} 缺少唯一的 {kind} 生成区')
    head, body = text.split(start)
    digest, body = body.split(' */\n',1)
    original, tail = body.split('\n'+end,1)
    require(stamp(original)==digest,f'{name} 的 {kind} 生成区有手工改动，先核对并将定制移到区外')
    return head,original,tail


def embedded_sample(text, system, portable):
    """Only release metadata and verified generated sections belong to this builder."""
    raw,config=sample_config(text)
    name,old,version=config['id'],config['version'],system['version']
    style=f'<style id="personal-frontend-{old}">'
    require(config['release']==old and text.count(style)==1, f'{name} 样板内部版本不一致')
    require('materials' in config and 'theme' in config, f'{name} 样板缺少材料或主题')
    themes=list(system['themes'])
    require(config['theme'] in themes, f'{name} 样板默认主题已失效')
    if old!=version or config.get('themes')!=themes:
        config.update(version=version,release=version,themes=themes)
        text=text.replace(style,f'<style id="personal-frontend-{version}">',1)
        text=text.replace('const project = Object.freeze('+raw+');',
                          'const project = Object.freeze('+json.dumps(config,ensure_ascii=False)+');',1)
    shared=compile_materials(DIST,system,portable,config)
    script='\n\n'.join([f'/*!\n{license_text().rstrip()}\n*/',*shared['js'],
                        'window.PersonalDesign = PersonalDesign;'])
    for kind, source in [('css',shared['css']),('js',script)]:
        head,_,tail=sample_block(text,kind,name)
        require(not re.search('</(?:style|script)\\b',source,re.I),f'{name} 不能直接内嵌 {kind}')
        text=head+f'/* pds:{kind} {stamp(source)} */\n{source}\n/* /pds:{kind} */'+tail
    return text


LOCAL_DOWNLOAD = """if(location.protocol==='file:' || ['127.0.0.1','localhost','[::1]'].includes(location.hostname)){
 const links=document.querySelectorAll('a[href*="/releases/download/"][href$=".zip"]');
 const remote=links[0].href, file=remote.split('/').pop();
 const local=new URL('output/delivery/'+file,location.href).href;
 const en=document.documentElement.lang.startsWith('en');
 const label=en?'Local build · Unpublished':'本地构建 · 尚未发布';
 for(const link of links){
  link.href=local;link.download=file;link.removeAttribute('target');link.title=label;
  const caption=link.querySelector('[data-pds-sweep]');
  if(caption)caption.textContent=caption.textContent.replace(en?'Download toolkit':'下载工具包',en?'Local build':'本地包')+(en?' · Unpublished':' · 未发布');
 }
 for(const key of Object.keys(examples))examples[key]=examples[key].replace(remote,local);
 prompt.value=prompt.defaultValue=prompt.defaultValue.replace(remote,local);
}"""


def local_download(text):
    """Keep release URLs on Pages. Point local downloads and copied prompts at the same archive."""
    if '/* pds:download ' in text or '/* /pds:download */' in text:
        head,_,tail=sample_block(text,'download','首页')
    else:
        anchor="const modal=$('#dialog'), ask=$('#ask'), prompt=$('#prompt');"
        require(text.count(anchor)==1, '首页缺少指令窗口')
        head,tail=text.split(anchor)
        head+=anchor+'\n'
    return head+f'/* pds:download {stamp(LOCAL_DOWNLOAD)} */\n{LOCAL_DOWNLOAD}\n/* /pds:download */'+tail


def homepage(text, system, portable):
    """Refresh the two homepages with the same inline compiler used by project exports."""
    version = system['version']
    specs = PROJECT_DATA.findall(text)
    require(len(specs)==1, '首页缺少唯一的项目配置')
    config = json.loads(specs[0])
    config['baseline'] = {'version':version}
    shared = compile_materials(DIST,system,portable,config)
    css,js = entry_sources(shared,config,system,license_text())
    parts = dict(id=config['id'],style=css,script=js)
    text = refresh_inline(text,parts,inline_blocks(parts))
    # Update the download buttons and both prompts, leaving historical references alone.
    number = r'[0-9]+\.[0-9]+\.[0-9]+'
    text,count = re.subn(rf'/releases/download/v{number}/Personal-Design-System-{number}\.zip',
                         f'/releases/download/v{version}/Personal-Design-System-{version}.zip',text)
    require(count>=5,'首页的两处下载入口、默认指令或两个示例缺少工具包链接')
    text,count = re.subn(rf'(下载工具包|Download toolkit) {number}(?=</span>)',
                         lambda m: m[1]+' '+version,text)
    require(count==1,'首页缺少工具包版本')
    return local_download(text)


def refresh_samples(*, apply=False):
    """Validate all pages before changing any. Never rewrite a hand-edited block."""
    system,portable=load_json(DIST/'system.json'),load_json(DIST/'portable.json')
    before,updates={},{}
    for folder in (ROOT,*SAMPLE_DIRS):
        for name in (HOME_PAGES if folder==ROOT else ('index.html','DESIGN.md')):
            path=inside(ROOT,folder/name)
            raw=path.read_bytes()
            text=raw.decode('utf-8').replace('\r\n','\n')
            if folder==ROOT:
                updated=homepage(text,system,portable)
            elif name=='index.html':
                updated=embedded_sample(text,system,portable)
            else:
                updated=re.sub(r'取用 \d+\.\d+\.\d+', '取用 '+system['version'], text, count=1)
            if updated!=text:
                key=path.relative_to(ROOT).as_posix()
                before[key]=raw
                updates[key]=updated.encode('utf-8')
    if apply:
        apply_files(ROOT,before,updates)
    else:
        require(not updates, '页面过期，请用 --rebuild 更新 '+'、'.join(updates))
    return list(updates)


def rebuild(version=None):
    from build import main as build_library
    from project import build as build_project
    try:
        import lxml.html
    except ImportError as exc:
        raise ValueError('请先运行 python3 -m pip install -r 工具/requirements-dev.txt') from exc
    source=inside(ROOT,SYSTEM/'source/system.json')
    system=load_json(source)
    if version is None:
        version=system['version']
    number=r'[0-9]+\.[0-9]+\.[0-9]+'
    require(re.fullmatch(number,version),'源版本号格式无效')
    if version!=system['version']:
        system['version']=version
        write(ROOT,source,json.dumps(system,indent=2,ensure_ascii=False)+'\n')
    # Keep historical recordings and release notes pinned to their original versions.
    toolkit=rf'Personal-Design-System-{number}\.zip'
    download=rf'\[[^\]\n]+\]\([^)\n]+/releases/download/v{number}/{toolkit}\)'
    for name in READMES:
        path=inside(ROOT,ROOT/name)
        title,body=path.read_text(encoding='utf-8').split('\n',1)
        title,count=re.subn(number,version,title)
        require(count==1,f'{name} 首行须有且只有一个版本号')
        body,count=re.subn(download,lambda link: re.sub(number,version,link[0]),body,count=1)
        require(count==1,f'{name} 缺少工具包下载链接')
        body=re.sub(rf'`{toolkit}`',f'`Personal-Design-System-{version}.zip`',body,count=1)
        write(ROOT,path,title+'\n'+body)
    template=SYSTEM/'templates/project.json'
    for path in (template, SYSTEM/'design/project.json', LAB/'design/project.json'):
        data=load_json(inside(ROOT,path))
        if path!=template:
            data['baseline']['version']=version
        data['theme']=system['project']['theme']
        write(ROOT,path,json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    with redirect_stdout(sys.stderr):
        build_library(showcase=True)
        for directory in (SYSTEM,LAB):
            build_project(directory/'design/project.json',preview=True)
        run_path(str(inside(ROOT,LAB/'build.py')))['main']()
    return refresh_samples(apply=True)


def delivery_entries(files, overrides):
    return {'Personal-Design-System/'+p.relative_to(ROOT).as_posix():
            overrides[p].encode() if p in overrides else inside(ROOT,p).read_bytes()
            for p in sorted(files | overrides.keys(),key=lambda path:path.as_posix())}


def delivery_archive(entries):
    """Create the same verified offline ZIP in memory for tests and actual delivery."""
    from io import BytesIO
    from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
    buf=BytesIO()
    with ZipFile(buf,'w') as archive:
        for name, data in entries.items():
            info=ZipInfo(name)
            info.create_system=3
            info.external_attr=0o100644 << 16
            archive.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    buf.seek(0)
    return buf


def package_current(archive, entries):
    from zipfile import BadZipFile, ZipFile
    from zlib import error as ZlibError
    try:
        with ZipFile(archive) as z:
            return (z.namelist()==list(entries) and
                    all(z.getinfo(n).file_size==len(data) and z.read(n)==data for n,data in entries.items()))
    except (BadZipFile, OSError, EOFError, RuntimeError, UnicodeDecodeError, ZlibError):
        return False


def check_knowledge(system, catalog):
    """The short entry point and the complete directory serve different purposes."""
    from pds_knowledge import list_options
    data=load_json(SYSTEM/'materials/catalog.json')['knowledge']
    require(data==catalog['knowledge'], '知识目录与源文件不一致')
    require(set(data['motion'])=={case['id'] for case in catalog['cases']},
            '动效用途与材料编号不一致')
    short=list_options(system,catalog)['options']
    require([item['id'] for item in short]==list(data['构图']) and len(short)==5
            and all(set(item)=={'id','when'} and item['when'] for item in short),
            '默认取材入口应只含五个构图名称与适用情境')
    all_ids={item['id'] for item in list_options(system,catalog,'全部')['options']}
    missing={f"{case['number']:02}" for case in catalog['cases']}-all_ids
    require(not missing, '完整目录缺少动效编号：'+'、'.join(sorted(missing)))


def check_previews(release):
    from build import handbook_page
    public = public_paths()
    files = set()
    for name in sorted(public):
        path = public_file('/'+name, public)
        require(path is not None, f'缺少预览文件：{name}，请运行 --rebuild')
        files.add(path)
    site = Site(ROOT, allowed=files)
    for path in sorted(files):
        if path.suffix in {'.html','.js','.css','.svg'}:
            site.inspect(path)
    site.finish()

    version = release['version']
    system = load_json(DIST/'system.json')
    catalog = load_json(DIST/'catalog.json')
    cases = catalog['cases']
    require(version==system['version']==catalog['version'], '生成版本不一致，请运行 --rebuild')
    check_knowledge(system,catalog)
    contracts = {c['id']:c['portable'] for c in cases}
    require(len(contracts)==len(cases) and contracts==load_json(DIST/'portable.json'),
            '材料编号重复或取用契约不一致')
    require((SYSTEM/'index.html').read_text(encoding='utf-8')==handbook_page(), '手册网页过期，请运行 --rebuild')
    studio=run_path(str(inside(ROOT, LAB/'build.py')))
    lab=(LAB/'index.html').read_text(encoding='utf-8')
    raw=re.search(r'<script id="lab-data" type="application/json">(.*?)</script>',lab,re.S)
    expected=studio['lab_data'](catalog,load_json(DIST/'portable-fragments.json'),system['foundations'])
    expected['revision']=release['revision']
    require(raw and json.loads(raw[1])==expected,
            '演示台取用资料过期，请运行 --rebuild')
    navigation=load_json(SYSTEM/'source/site-navigation.json')
    require((LAB/'comparison.html').read_text(encoding='utf-8')==studio['sample_gallery'](navigation,cases,version),
            '样板目录过期，请运行 --rebuild')
    for directory in (SYSTEM,LAB):
        folder=directory/'design'
        entry=project_entries(folder/'project.json')
        for name,expected in [('index.css',entry['css']), ('index.js',entry['js']),
                              ('reference.html',reference_page(entry,folder))]:
            require((folder/name).read_text(encoding='utf-8')==expected,
                    f'{directory.name} 的 {name} 过期，请运行 --rebuild')
    refresh_samples()
    samples=[folder/'index.html' for folder in SAMPLE_DIRS]+[LAB/'index.html']
    screens=[SYSTEM/'index.html',LAB/'comparison.html',SYSTEM/'design/reference.html',
             LAB/'design/reference.html',*samples]
    review=audit(site,screens,DIST,system,{},library=True,sample_pages=samples)
    return dict(publicFiles=len(files),previewLinks=site.count,materialContracts=len(cases),caseReview=review)


def check(*, packaging=False):
    release=ensure_current()
    files=inventory()
    stats=check_documents(files)
    stats.update(check_previews(release))
    archive=inside(ROOT,target())
    if not packaging and archive.is_file() and not package_current(archive,delivery_entries(files,delivery_guides())):
        stats['本地工具包与当前交付不符']=archive.name
    return stats


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--rebuild',action='store_true',help='同步版本，重建设计库、预览和独立样板')
    args=parser.parse_args()
    try:
        samples=rebuild() if args.rebuild else None
        result=check()
        if samples is not None:
            result['samples']=samples
        print(json.dumps(result,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError,ImportError) as exc:
        raise SystemExit(str(exc))
