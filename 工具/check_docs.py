#!/usr/bin/env python3
"""Source layout, document budgets, offline links and release consistency."""
import argparse
import json
import os
from pathlib import Path
from collections import Counter
import re
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT/'个人设计系统'
LAB = ROOT/'动效演示台-v1'
DIST = SYSTEM/'dist'
DELIVERY = ROOT/'output/delivery'
BUTTON_TRIAL = ROOT/'output/试样/按钮.html'
TRIAL_FILES = {BUTTON_TRIAL, BUTTON_TRIAL.with_name('按钮对照.png'), BUTTON_TRIAL.with_name('动效库.png')}
LIVE_SAMPLE = ROOT/'整页样板/03_动效素材库'
SAMPLES = {
    LIVE_SAMPLE: ('DESIGN.md','桌面.jpg','宽屏.jpg','场景检索.jpg','操作演示.webm'),
    ROOT/'整页样板/01_阅读与整理': ('DESIGN.md','index.html','查阅.jpg','宽屏.jpg','专注.jpg'),
    ROOT/'整页样板/02_维修工单': ('DESIGN.md','index.html','桌面.jpg','宽屏.jpg','操作演示.webm'),
}
SAMPLE_MIB = 2
sys.path.insert(0, str(SYSTEM))
from build import catalog_entries, experience_documents
import pds_markup
from export import GUIDES, TOOLS
from project import CORE_FILES, load_json, material_files, project_entries
from pds_local import boundary, inside, write
from pds_links import Site, external, SVG_NS
from preview import public_file

# KiB, counted before compression. Keep the first read small.
LIMITS = {'README.md':2, 'AGENTS.md':2, 'SKILL.md':2, 'AGENTS.fragment.md':2,
          'DESIGN.md':3, '00_迁移使用说明.md':2, '正式发布与使用.md':5,
          '开发工作纲领.md':6, '变更记录.md':3, '文档导航.md':6, '页面级布局基准.md':6,
          '手册.md':16, '材料采用.md':40, '经验与纠错.md':28, '人工反馈经验.md':20,
          '自检清单.md':6, 'lessons.json':56, 'verification.json':8}
SOURCE_KIB, PACKAGE_KIB = 136, 120
SCRATCH_MIB, ARCHIVE_MIB = 16, 112
HOSTS = ('.agents', '.workbuddy')
PLATFORMS = ('Mac','Windows')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory():
    portable = load_json(inside(ROOT, DIST/'portable.json'))
    css, js = material_files(portable, portable)
    files = {ROOT/name for name in ('LICENSE','README.md','AGENTS.md','00_迁移使用说明.md','正式发布与使用.md','开发工作纲领.md')}
    files.update(SYSTEM/name for name in (*GUIDES, *TOOLS, 'export.py'))
    files.update(SYSTEM/'templates'/name for name in ('project.json','AGENTS.fragment.md','DESIGN.md','SKILL.md'))
    files.update(DIST/name for name in (*CORE_FILES,'catalog.json',*css,*js))
    for host in HOSTS:
        entry = ROOT/host/'skills/personal-frontend'
        files.update(entry/name for name in ('SKILL.md','scripts/pds.py','agents/openai.yaml'))
    return files


def source_files(kit):
    files = kit | {ROOT/name for name in ('文档导航.md','变更记录.md','页面级布局基准.md','demos.html',
        '打开动效预览.cmd','关闭设计服务.cmd','打开动效预览.command','关闭设计服务.command')}
    files.update(ROOT/'工具'/name for name in ('preview.py','check_docs.py','打包迁移库.py','test_baseline.py'))
    files.add(ROOT/'.gitignore')
    gallery = {ROOT/'整页样板/展示'/name for name in ('orders.gif','motion.gif')}
    files.update(gallery)
    if BUTTON_TRIAL.parent.exists():
        files.update(TRIAL_FILES)
    for folder,names in SAMPLES.items():
        files.update(folder/name for name in names)
    for folder in (SYSTEM, LAB):
        files.update(folder/name for name in ('build.py','index.html','design/project.json',
                                             'design/index.css','design/index.js','design/reference.html'))
    files.update(LAB/name for name in ('comparison.html','README.md','DESIGN.md','source/app.js','source/comparison.js','source/catalog.css'))
    files.add(SYSTEM/'AGENTS.md')
    files.update(DIST/name for name in ('effects.css','fragments.json','portable-fragments.json'))
    files.update(SYSTEM/'materials'/name for name in ('catalog.json','effects.css','harmony.css'))
    files.update(SYSTEM/'source'/name for name in ('site-navigation.json','lessons.json','verification.json','system.json'))
    files.update(SYSTEM/'source'/p.name for p in kit if p.parent==DIST and p.suffix in {'.js','.css','.svg'} and p.name!='tokens.css')
    return files


def targets():
    version = load_json(inside(ROOT, DIST/'release.json'))['version']
    require(re.fullmatch(r'\d+\.\d+\.\d+', version), '版本号格式无效')
    return {os_name:DELIVERY/f'个人前端双基准库_{version}_{os_name}.zip' for os_name in PLATFORMS}


def check_tree(files):
    boundary(ROOT)
    expected = files | set(targets().values())
    folders = {p for file in expected for p in file.parents if p.is_relative_to(ROOT)}
    scratch, history = 0, 0
    for base, dirs, names in os.walk(ROOT):
        folder = Path(base)
        if folder == ROOT and '.git' in dirs:
            dirs.remove('.git')
        for name in dirs + names:
            f = folder/name
            rel = f.relative_to(ROOT)
            if rel.parts[0]=='归档':
                if len(rel.parts)==1:
                    inside(ROOT,f)
                if name in names:
                    history += f.lstat().st_size
                continue
            inside(ROOT, f)
            if name=='.DS_Store' or name=='Thumbs.db':
                continue
            if rel.parts[0]=='tmp':
                if len(rel.parts)>1:
                    require(rel.parts[1] in {'work','check','preview'},f'临时文件分区错误：{rel}')
                if name in names:
                    require(len(rel.parts)>2, f'临时文件未分区：{rel}')
                    info = f.stat()
                    scratch += info.st_size
                    if rel.parts[1]=='preview':
                        require(len(rel.parts)==3 and name in {'active-port','control.lock'} and info.st_size<16,
                                f'预览状态文件异常：{rel}')
                    else:
                        require(time.time()-info.st_mtime <= 7*86400, f'临时文件超过七天：{rel}')
                continue
            require(f in (folders if name in dirs else expected), f'未归类或残留的文件、目录：{rel}')
    for path in sorted(files):
        require(inside(ROOT,path).is_file(),f'缺少登记文件：{path.relative_to(ROOT)}')
    require(scratch<=SCRATCH_MIB*1024**2, 'tmp 超限，请核对并清理本次临时文件')
    require(history<=ARCHIVE_MIB*1024**2, '归档超限，先核对历史交付和重复材料')
    return {'temporaryBytes':scratch,'archiveBytes':history}


REVIEW = ('请维护模型先审读列出的内容。删除过程流水账、过时结论和重复解释，合并同义规则。'
          '保留判断依据、适用条件、例外、有效示例与复查办法。仍需空间时只小幅调整必要限额，再运行检查。')


def review_hints(text):
    # Locate possible redundancy. Never guess which passage is disposable.
    sections=Counter()
    seen, repeats={}, []
    title='开头'
    for n, line in enumerate(text.splitlines(),1):
        if line.startswith('#'):
            title=f'{n} 行 {line.lstrip("# ")[:38]}'
        elif line.strip().startswith('"id":'):
            title=f'{n} 行 {line.strip()[:24]}'
        sections[title]+=len(line.encode('utf-8'))
        key=re.sub(r'^[-*]\s+','',line.strip())
        if len(key)>=24:
            if key in seen:
                repeats.append([seen[key],n])
            else:
                seen[key]=n
    return {'较长章节':[k for k,_ in sections.most_common(3)],'重复段落行号':repeats[:4]}


def budgets(files, shipped=False, overrides=None):
    sizes, near, over = {}, [], []
    overrides=overrides or {}
    review={}
    def limit(label, size, kib, paths):
        if size*10 < 9*kib*1024:
            return
        label=f'{label} {size}/{kib*1024} 字节'
        near.append(label)
        if size>kib*1024:
            over.append(label)
        for p in paths:
            text=overrides.get(p)
            if text is None:
                text=p.read_text(encoding='utf-8')
            review[str(p.relative_to(ROOT))]=review_hints(text)
    for path in sorted(files):
        if path.suffix!='.md' and path.name not in {'lessons.json','verification.json'}:
            continue
        require(path.name in LIMITS, f'文档未设限额：{path.name}')
        value = overrides.get(path)
        size = len(value.encode('utf-8')) if value is not None else path.stat().st_size
        limit(str(path.relative_to(ROOT)), size, LIMITS[path.name], [path])
        if path.suffix=='.md':
            sizes[path]=size
    total = sum(sizes.values())
    limit('交付文档' if shipped else '活动文档',total,PACKAGE_KIB if shipped else SOURCE_KIB,
          sorted(sizes,key=sizes.get,reverse=True)[:3])
    stats={'markdownFiles':len(sizes),'markdownBytes':total,'nearLimit':near}
    if near:
        stats.update(审读要求=REVIEW,审读位置=review)
    if over:
        raise ValueError('超过文档上限：'+'、'.join(over)+'。'+REVIEW+' '+json.dumps(review,ensure_ascii=False))
    return stats


def check_rules():
    data=load_json(SYSTEM/'source/lessons.json')
    rules={r['id'] for r in data['rules']}
    require(len(rules)==len(data['rules']), '经验编号重复')
    seen=set()
    for item in data['feedbackRecords']:
        ident=item['id']
        require(ident not in seen and re.fullmatch('U[0-9]+', ident), f'反馈编号无效或重复：{ident}')
        seen.add(ident)
        require(all(item[k].strip() for k in ('cases','problem','cause','fix','check')),f'{ident} 缺少复查所需信息')
        require(set(re.split(r'[,，]\s*', item['rule'])) <= rules, f'{ident} 引用了不存在的规则')
    for r in data['rules']:
        require(re.fullmatch('[GC][0-9]+', r['id']) and all(r[k].strip() for k in ('when','rule','check','title')),f"规则不完整：{r['id']}")
    for row in load_json(SYSTEM/'source/verification.json')['conditional']:
        require(set(row['rules'])<=rules,'自检引用不存在的规则')
    for name,text in experience_documents().items():
        require((SYSTEM/name).read_text(encoding='utf-8')==text, f'{name} 与来源不同，请重建')


def check_materials(site, shipped):
    catalog=load_json(DIST/'catalog.json')
    portable=load_json(DIST/'portable.json')
    system=load_json(DIST/'system.json')
    version=load_json(DIST/'release.json')['version']
    require(system['version']==catalog['version']==version, '版本不一致')
    require(version in (ROOT/'README.md').read_text(encoding='utf-8').splitlines()[0], '入口版本过期')
    cases=catalog['cases']
    ids={case['id'] for case in cases}
    require(len(ids)==len(cases) and ids==set(portable), '材料编号重复或存在未登记的实现')
    chapters={ch['id'] for ch in catalog['chapters']}
    require(chapters=={c['chapter'] for c in cases},'存在空分类或未归类材料')
    for case in cases:
        for name in ('scenes','intents'):
            words=case.get(name,[])
            require(words and all(w.strip() for w in words) and len(words)==len(set(words)),f"场景或检索词有误：{case['id']}")
        entry=portable[case['id']]
        require(entry==case['portable'], f"材料契约不一致：{case['id']}")
        factory=entry['factory'].split('.')[-1]
        require(callable(getattr(pds_markup,factory,None)),f'缺少结构工厂：{factory}')
        site.link(SYSTEM/'材料采用.md',entry['contract'])
    if shipped:
        return len(cases)
    src=load_json(SYSTEM/'materials/catalog.json')
    require(src['chapters']==catalog['chapters'] and catalog_entries(src)==cases,'材料目录未生成')
    require(system==load_json(SYSTEM/'source/system.json'),'系统参数未生成')
    for file in sorted(site.allowed):
        if file.parent==SYSTEM/'source' and file.suffix in {'.css','.js','.svg'}:
            data=file.read_text(encoding='utf-8').replace('__PDS_RELEASE__',version)
            require(data==(DIST/file.name).read_text(encoding='utf-8'),f'源和生成文件不同：{file.name}')
    for name in ('fragments.json','portable-fragments.json'):
        require(set(load_json(DIST/name))==ids, f'{name} 有多余或缺失材料')
    lab=(LAB/'index.html').read_text(encoding='utf-8')
    raw=re.search(r'<script id="lab-data" type="application/json">(.*?)</script>',lab,re.S)
    require(raw, '动效库缺少检索数据')
    embedded=json.loads(raw[1])
    snippets=embedded.pop('adoptionFragments',None)
    require(embedded==catalog and snippets==load_json(DIST/'portable-fragments.json'), '检索或取用资料已变化，须重建动效库')
    routes=re.findall(r'data-copy-case="(effect-\d+)"[^<]*>[^<]*</button>\s*<a href="comparison.html\?case=(\d+)"',lab)
    expected=[(c['id'],f"{c['number']:02}") for c in cases]
    require(routes==expected,'对照链接有缺失、错号或重复')
    for c,case in zip(src['cases'],cases):
        ident=case['id']
        require(ident==c['id']==f"effect-{c['number']:02}" and c['portable']==portable[ident],f'登记不一致：{ident}')
        require(c['source']==f"../../demos.html#{c['number']:02}",f'原版来源编号有误：{ident}')
        site.link(SYSTEM/'materials/catalog.json',c['source'])
        require(ident in site.docs[LAB/'index.html'].ids and 'reference-material-'+ident in site.docs[LAB/'design/reference.html'].ids, f'案例没有可见入口：{ident}')
    for page in [SYSTEM/'index.html',LAB/'index.html',LAB/'comparison.html',LAB/'design/reference.html',SYSTEM/'design/reference.html']:
        require(version in page.read_text(encoding='utf-8'),f'样页版本过期：{page.relative_to(ROOT)}')
    for foundation in system['foundations']:
        require('foundation-'+foundation['id'] in site.docs[SYSTEM/'index.html'].ids, f"基础材料缺少样例：{foundation['id']}")
    return len(cases)


def check_documents(files, shipped=False, overrides=None):
    stats = budgets(files, shipped, overrides)
    site = Site(ROOT,files,overrides)
    for path in sorted(files):
        if path.suffix in {'.py','.json','.yaml','.cmd','.command'}:
            text=path.read_text(encoding='utf-8')
            if path==ROOT/'工具/preview.py':
                text=text.replace('http'+ '://127.0.0.1:{port}/','')
            if path==SYSTEM/'pds_links.py':
                text=text.replace(f"SVG_NS = '{SVG_NS}'",'')
            # Stringified markup may contain a quoted XML namespace.
            require(not external(text.replace(chr(92)+'"', '"')), f'源文件出现外部地址：{path.relative_to(ROOT)}')
        site.inspect(path)
    stats['materialContracts']=check_materials(site,shipped)
    site.finish()
    roots=[ROOT/'README.md',ROOT/'AGENTS.md',ROOT/'.workbuddy/skills/personal-frontend/SKILL.md']
    if shipped:
        roots.extend(p for p in files if p.parent==SYSTEM/'templates' and p.suffix=='.md')
    else:
        check_rules()
        gallery = {p for p in files if p.parent == ROOT/'整页样板/展示'}
        require(gallery <= site.docs[ROOT/'README.md'].links, '展示动图须从 README 可达')
        require(sum(p.stat().st_size for p in gallery) <= 1024**2, '展示动图合计限 1 MiB')
        for directory in (SYSTEM,LAB):
            entry=project_entries(directory/'design/project.json')
            for ext in ('css','js'):
                require((directory/f'design/index.{ext}').read_text(encoding='utf-8')==entry[ext], f'{directory.name} 的 {ext} 需重建')
        web=site.reachable([SYSTEM/'index.html'])
        if BUTTON_TRIAL in files:
            require(site.reachable([BUTTON_TRIAL])=={BUTTON_TRIAL} and not web.intersection(TRIAL_FILES),
                    '按钮试样须能独立打开，与正式预览隔离')
            require(sum(p.stat().st_size for p in TRIAL_FILES)<=SAMPLE_MIB*1024**2, '按钮试样超限')
        for folder,names in SAMPLES.items():
            group={folder/name for name in names}
            page=folder/'index.html'
            require(sum(p.stat().st_size for p in group)<=SAMPLE_MIB*1024**2, f'整页样板超限：{folder.name}')
            guide=folder/'DESIGN.md'
            if folder==LIVE_SAMPLE:
                entries={LAB/'index.html',ROOT/'打开动效预览.command',ROOT/'打开动效预览.cmd'}
                require(site.docs[guide].links==(group-{guide})|entries, '第三个样板须指向实际演示台与本机入口')
                require(not web.intersection(group), '演示台不得反向依赖样板记录')
                continue
            require(site.reachable([guide])==group, f'样板说明有遗漏或跨区引用：{folder.name}')
            require(site.reachable([page])=={page}, f'样板页面必须能独立打开：{folder.name}')
            preview={page,folder/('查阅.jpg' if '查阅.jpg' in names else '桌面.jpg')}
            require(web.intersection(group)==preview and preview<=site.docs[LAB/'index.html'].links,
                    f'演示台仅可链接样板原页和桌面预览：{folder.name}')
        for path in files:
            if path.suffix=='.html' or path.parent==DIST and path.suffix in {'.svg','.css','.js'}:
                require(path in web or path==BUTTON_TRIAL, f'页面或资源没有入口：{path.relative_to(ROOT)}')
        for path in web:
            url='/'+path.relative_to(ROOT).as_posix()
            require(public_file(url)==path,f'预览未开放页面所需文件：{url}')
    visited=site.reachable(roots)
    for path in sorted(files):
        if path.suffix=='.md':
            require(path in visited, f'文档没有入口：{path.relative_to(ROOT)}')
    return dict(stats, localLinks=site.count)


def check():
    kit = inventory()
    files = source_files(kit)
    return {**check_tree(files), **check_documents(files)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--report',type=Path,help='仅允许 tmp/check/ 内的 JSON 文件')
    args=parser.parse_args()
    try:
        result=check()
        if args.report:
            path=inside(ROOT,args.report)
            require(path.parent==ROOT/'tmp/check' and path.suffix=='.json', '报告仅写入 tmp/check/*.json')
            path.parent.mkdir(parents=True,exist_ok=True)
            write(ROOT,path,json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(result,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        raise SystemExit(str(exc))
