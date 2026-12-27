#!/usr/bin/env python3
"""Source layout, document budgets, offline links and release consistency."""
import argparse
import json
import os
from pathlib import Path
from collections import Counter
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT/'个人设计系统'
LAB = ROOT/'动效演示台-v1'
DIST = SYSTEM/'dist'
DELIVERY = ROOT/'output/delivery'
TRIAL_GROUPS = (('按钮.html','按钮对照.png','动效库.png'),('圆角.html','圆角对照.png'))
SITE_NAV = json.loads((SYSTEM/'source/site-navigation.json').read_text(encoding='utf-8'))
ORDER_SAMPLE = ROOT/'整页样板/02_维修工单'
LIVE_SAMPLE = ROOT/'整页样板/03_动效素材库'
SAMPLE_COVERS = {ROOT/'整页样板'/p['folder']: p.get('cover','桌面.jpg')
                 for p in SITE_NAV['samples'].values() if 'folder' in p}
SAMPLES = {folder: ('DESIGN.md','index.html',cover,'宽屏.jpg') for folder,cover in SAMPLE_COVERS.items()}
SAMPLES[ROOT/'整页样板/01_阅读与整理'] += ('专注.jpg',)
SAMPLES[LIVE_SAMPLE] = ('DESIGN.md','桌面.jpg','宽屏.jpg','场景检索.jpg')
SAMPLE_MIB = 2
sys.path.insert(0, str(SYSTEM))
from build import handbook_page, stale_files
import pds_markup
from export import GUIDES, TOOLS
from examples import PAGES, sources
from project import (script_body, CORE_CSS, CORE_FILES, PREVIEW_FILES, load_json, material_files, project_entries,
                     project_palette, reference_page, theme_values)
from pds_local import apply_files, boundary, inside, marked, write
from pds_links import Site, external, SVG_NS
from pds_review import audit, channels, stamp
from preview import public_file

# KiB, counted before compression. Keep the first read small.
LIMITS = {'README.md':22, 'README.en.md':22, 'AGENTS.md':4, 'SKILL.md':1, 'DESIGN.md':3, '维护.md':8,
          '手册.md':12, '材料采用.md':40, '经验与纠错.md':40, 'lessons.json':52}
SOURCE_KIB, PACKAGE_KIB = 152, 120
READMES = ('README.md', 'README.en.md')
SCRATCH_MIB, ARCHIVE_MIB = 16, 113
HOSTS = ('.agents', '.workbuddy')
PLATFORMS = ('Mac','Windows')
BROWSER_TOOLS = {ROOT/'工具'/name for name in ('test_browser.mjs','test_engines.mjs','browser-workflows.mjs',
                                             'host-fixture.mjs','gesture-checks.mjs','example-checks.mjs')}
PUBLIC_DEMO = 'https:'+'//whygugesooslim.github.io/Personal-Design-System/'
REPOSITORY = 'https:'+'//github.com/whygugesooslim/Personal-Design-System'
SOURCE_ZIP = REPOSITORY+'/archive/refs/heads/main.zip'
RELEASES = REPOSITORY+'/releases'
# Recordings stay with the release that actually hosts them, independent of later builds.
RECORDINGS = {
    ORDER_SAMPLE: f'{RELEASES}/download/v0.15.0/work-orders.webm',
    LIVE_SAMPLE: f'{RELEASES}/download/v0.15.0/motion-library.webm',
}
PUBLIC_LINKS = {ROOT/name:(PUBLIC_DEMO, SOURCE_ZIP, *RECORDINGS.values())
                for name in READMES}
PUBLIC_LINKS.update({folder/'DESIGN.md':(url,) for folder,url in RECORDINGS.items()})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory():
    portable = load_json(inside(ROOT, DIST/'portable.json'))
    css, js = material_files(portable)
    files = {ROOT/name for name in ('LICENSE',*READMES,'AGENTS.md')}
    files.update(SYSTEM/name for name in (*GUIDES, *TOOLS, 'export.py'))
    files.add(SYSTEM/'examples/__init__.py')
    for _,module in PAGES.values():
        files.update(sources(module))
    files.update(SYSTEM/'templates'/name for name in ('project.json','DESIGN.md'))
    files.update(DIST/name for name in (*CORE_FILES,*PREVIEW_FILES,'catalog.json',*css,*js))
    for host in HOSTS:
        entry = ROOT/host/'skills/personal-frontend'
        files.update(entry/name for name in ('SKILL.md','scripts/pds.py','agents/openai.yaml'))
    return files


def local_trials():
    """Only check groups present in this checkout. None are release inputs."""
    folder=ROOT/'output/试样'
    groups=TRIAL_GROUPS+tuple((title+'.html',) for title,_ in PAGES.values())
    return {folder/name for group in groups if any((folder/f).exists() for f in group) for name in group}


def source_files(kit):
    files = kit | {ROOT/name for name in ('demos.html',
        '打开动效预览.cmd','关闭设计服务.cmd','打开动效预览.command','关闭设计服务.command')}
    files.update(BROWSER_TOOLS)
    files.update(ROOT/'工具'/name for name in ('维护.md','preview.py','check_docs.py','打包迁移库.py','test_baseline.py',
                                               'react-host.jsx','review_changes.py','viewports.json'))
    files.add(ROOT/'工具/requirements-dev.txt')
    files.add(ROOT/'.gitignore')
    files.add(ROOT/'.gitattributes')
    files.add(ROOT/'.github/workflows/pages.yml')
    gallery = {ROOT/'整页样板/展示'/name for name in ('orders.gif','motion.gif')}
    files.update(gallery)
    files.add(ROOT/'工具/batch_trial.py')
    for folder,names in SAMPLES.items():
        files.update(folder/name for name in names)
    for folder in (SYSTEM, LAB):
        files.update(folder/name for name in ('build.py','index.html','design/project.json',
                                             'design/index.css','design/index.js','design/reference.html'))
    files.update(LAB/name for name in ('comparison.html','source/app.js','source/comparison.js','source/catalog.css'))
    files.update(DIST/name for name in ('effects.css','fragments.json','portable-fragments.json'))
    files.update(SYSTEM/'materials'/name for name in ('catalog.json','effects.css','harmony.css'))
    files.update(SYSTEM/'source'/name for name in ('site-navigation.json','lessons.json','system.json','handbook-cover.jpg','stage-preview.css'))
    files.update(SYSTEM/'source'/p.name for p in kit if p.parent==DIST and p.suffix in {'.js','.css','.svg'} and p.name!='tokens.css')
    return files


def strip_source(text):
    """Strip source-only sections: either paired <!-- pds:source --> blocks or a trailing marker."""
    start, end = '<!-- pds:source -->', '<!-- /pds:source -->'
    lines = text.splitlines(keepends=True)
    keys = [line.strip() for line in lines]
    if end not in keys:
        return marked(text, 'source', tail=True)[0]
    require(keys.count(start) >= 1 and keys.count(start) == keys.count(end), '文档区段缺失或重复：pds:source')
    out, inside_block = [], False
    for line, key in zip(lines, keys):
        if key == start:
            require(not inside_block, '文档区段嵌套错误：pds:source')
            inside_block = True
        elif key == end:
            require(inside_block, '文档区段顺序错误：pds:source')
            inside_block = False
        elif not inside_block:
            out.append(line)
    return re.sub(r'\n{3,}', '\n\n', ''.join(out))


def delivery_guides(platform):
    """Keep the platform command, omit the source-only gallery and maintenance links."""
    require(platform in PLATFORMS, '未知交付平台')
    overrides = {}
    for name in (*READMES,'AGENTS.md'):
        path = ROOT/name
        raw = inside(ROOT,path).read_text(encoding='utf-8')
        text = strip_source(raw) if name in READMES else marked(raw,'source',tail=True)[0]
        if name in READMES:
            for system in PLATFORMS:
                before, body, after = marked(text,system)
                text = before+(body if platform==system else '')+after
            text = re.sub(r'\n{3,}', '\n\n', text)
        else:
            common = marked(text,'library',tail=True)[0]
            marked(common,'rules')
        overrides[path] = text.rstrip()+'\n'
    return overrides


def check_entry(overrides):
    readmes = [ROOT/name for name in READMES]
    agents = ROOT/'AGENTS.md'
    def content(path):
        return overrides[path] if overrides and path in overrides else path.read_text(encoding='utf-8')
    guide = content(agents)
    common = marked(guide, 'library', tail=True)[0]
    marked(common, 'rules')
    routes = [ROOT/h/'skills/personal-frontend/SKILL.md' for h in HOSTS]
    require(content(routes[0])==content(routes[1]), '两个宿主的入口说明不同，请同步 SKILL.md')
    for path in (agents, *readmes, *routes):
        require('pds.py brief ' in content(path), f'缺少直接调用入口：{path.relative_to(ROOT)}')
    version=load_json(DIST/'release.json')['version']
    template = load_json(SYSTEM/'templates/project.json')
    require(all(re.findall(r'\b\d+\.\d+\.\d+\b',content(r).splitlines()[0])==[version] for r in readmes) and
            template['baseline']['version']==version,
            'README 或新项目模板版本过期')
    require(template.get('theme')==load_json(DIST/'system.json')['project']['theme'], '新项目模板的默认配色过期')
    if not overrides:
        for platform in PLATFORMS:
            delivery_guides(platform)


def targets():
    version = load_json(inside(ROOT, DIST/'release.json'))['version']
    require(re.fullmatch(r'\d+\.\d+\.\d+', version), '版本号格式无效')
    return {os_name:DELIVERY/f'个人前端双基准库_{version}_{os_name}.zip' for os_name in PLATFORMS}


def check_tree(files, *, packaging=False):
    boundary(ROOT)
    expected = files | set(targets().values())
    folders = {p for file in expected for p in file.parents if p.is_relative_to(ROOT)}
    scratch, history = 0, 0
    local_kit = None
    for base, dirs, names in os.walk(ROOT):
        folder = Path(base)
        if folder == ROOT:
            if '.git' in dirs:
                dirs.remove('.git')
            if '.git' in names:
                names.remove('.git')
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
            if folder==DELIVERY and name in names:
                # A local export may predate the checkout. Keep a single named pair, outside the build.
                kit=re.fullmatch(r'个人前端双基准库_(\d+\.\d+\.\d+)_(Mac|Windows)\.zip',name)
                require(kit and local_kit in (None,kit[1]),f'离线包文件名或版本混杂：{rel}')
                local_kit=kit[1]
                require(not packaging or f in expected,'打包前请归档 output/delivery 下的旧版本。')
                continue
            if f.name=='__pycache__' and name in dirs and folder in folders:
                continue
            if folder.name=='__pycache__' and folder.parent in folders and name in names and f.suffix in {'.pyc','.pyo'}:
                scratch += f.stat().st_size
                continue
            if rel.parts[0]=='tmp':
                if len(rel.parts)>1:
                    require(rel.parts[1] in {'work','check','preview'},f'临时文件分区错误：{rel}')
                if name in names:
                    require(len(rel.parts)>2, f'临时文件未分区：{rel}')
                    info = f.stat()
                    if rel.as_posix()=='tmp/check/pds-library-review.json' and time.time()-info.st_mtime>7*86400:
                        f.unlink()
                        continue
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
          '让没有对话历史的 Agent 单独读本条规则、案例或 brief，就能判断适用条件、做法、例外和复查方式。'
          '编号和缩写须能就地理解，不能靠查词表。保留必要示例，若仍会损失语义，放宽对应限额后再检查。')


def shorthand_lines(text):
    """Flag only code-only directions. Legitimate numbers and callable IDs are common in examples."""
    opaque = re.compile(
        r'(?:用|选|核对|参考|接入|组合|关联|改为|或|和|按|见|复测|复查|参照)\s*`?(?:effect-|[UGC])?\d{2}`?\s*'
        r'(?=[的，。、；"’]|切换|实现|修复|处理|执行|$)'
        r'|(?:^|[。“：])\s*\d{2}\s+(?:只用|仅用|适合|切换|留给)'
        r'|(?:复测|复查|重跑)\s+`?(?:caseReview\.)?ran\b`?\s*(?=[，。、；和与]|$)')
    return [line for line,content in enumerate(text.splitlines(),1) if opaque.search(content)][:6]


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


def working_changes():
    """Read the local working diff if available. Never require Git to build or use a kit."""
    if not (ROOT/'.git').exists():
        return {}
    try:
        output = subprocess.run(
            ['git','--no-optional-locks','diff','--no-ext-diff','--no-textconv','--no-renames',
             '--numstat','-z','HEAD','--','.'], cwd=ROOT, capture_output=True, check=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    changes = {}
    for row in output.split(b'\0'):
        if not row:
            continue
        added, removed, name = row.split(b'\t',2)
        changes[ROOT/os.fsdecode(name)] = int(added)-int(removed) if added.isdigit() else 0
    return changes


def review_targets(changes):
    """Prompt a semantic review only when a related document was not touched."""
    changed = set(changes)
    shared = {p for p in changed if p.parent==SYSTEM/'source' and p.suffix in {'.css','.js','.svg'}}
    contracts = {SYSTEM/'pds_markup.py'}
    commands = {ROOT/h/'skills/personal-frontend/scripts/pds.py' for h in HOSTS}
    groups = [
        (shared | contracts, SYSTEM/'materials/catalog.json', '涉及的动效契约和示例'),
        (shared | {SYSTEM/'source/system.json'}, SYSTEM/'手册.md', '设计理由和例外'),
        ({SYSTEM/'source/lessons.json', SYSTEM/'source/system.json'} | shared, ROOT/'AGENTS.md', '跨任务要求'),
        (commands | {SYSTEM/'project.py',SYSTEM/'export.py'}, ROOT/'README.md', '调用示例'),
        (commands | {SYSTEM/'project.py',SYSTEM/'export.py'}, ROOT/'README.en.md', '英文调用示例')]
    hints = {}
    for inputs, doc, subject in groups:
        affected = inputs & changed
        if affected and doc not in changed:
            hints[str(doc.relative_to(ROOT))] = subject+'，涉及 '+ '、'.join(sorted(p.name for p in affected)[:4])
    return hints


def review_order(sizes, changes):
    # Newly enlarged short guides should not hide behind the largest reference manuals.
    growth = sorted((p for p in sizes if changes.get(p,0)>0), key=changes.get,reverse=True)
    largest = sorted(sizes,key=sizes.get,reverse=True)
    return list(dict.fromkeys(growth[:2]+largest[:3]))[:3]


def repeated_passages(sizes, overrides):
    seen, hints = {}, []
    for path in sorted(sizes):
        # The two required host instructions are identical by construction.
        if path==ROOT/'.workbuddy/skills/personal-frontend/SKILL.md':
            continue
        text = overrides[path] if path in overrides else path.read_text(encoding='utf-8')
        for n,line in enumerate(text.splitlines(),1):
            key = re.sub(r'^[-*]\s+','',line.strip())
            if len(key)<24 or key.startswith(('#','<!--','|','python3 ','py -3 ')):
                continue
            first, pos = seen.setdefault(key,(path,n))
            if path!=first:
                hints.append([f'{first.relative_to(ROOT)}:{pos}',f'{path.relative_to(ROOT)}:{n}'])
                if len(hints)==4:
                    return hints
    return hints



def budgets(files, shipped=False, overrides=None, changes=None):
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
        if path.suffix!='.md' and path.name!='lessons.json':
            continue
        require(path.name in LIMITS, f'文档未设限额：{path.name}')
        value = overrides.get(path)
        size = len(value.encode('utf-8')) if value is not None else path.stat().st_size
        limit(str(path.relative_to(ROOT)), size, LIMITS[path.name], [path])
        if path.suffix=='.md':
            sizes[path]=size
    total = sum(sizes.values())
    limit('交付文档' if shipped else '活动文档',total,PACKAGE_KIB if shipped else SOURCE_KIB,
          review_order(sizes, changes or {}))
    stats={'markdownFiles':len(sizes),'markdownBytes':total,'nearLimit':near}
    if near:
        stats.update(审读要求=REVIEW,审读位置=review)
        repeated = repeated_passages(sizes,overrides)
        if repeated:
            stats['跨文档重复行']=repeated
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
        require(all(item[k].strip() for k in ('problem','cause','fix','check')),f'{ident} 缺少复查所需信息')
        require(isinstance(item['targets'],list),f'{ident} 缺少材料范围')
        require(set(re.split(r'[,，]\s*', item['rule'])) <= rules, f'{ident} 引用了不存在的规则')
    for r in data['rules']:
        require(re.fullmatch('[GC][0-9]+', r['id']) and all(r[k].strip() for k in ('when','rule','check','title')),f"规则不完整：{r['id']}")
        require(r['terms'] and len(r['terms'])==len(set(r['terms'])) and all(t.strip() for t in r['terms']),
                f"缺少触发词或有重复：{r['id']}")
    stale = stale_files()
    require(not stale, '请运行 python3 -B 工具/check_docs.py --rebuild 更新 '+'、'.join(stale))
    require((SYSTEM/'index.html').read_text(encoding='utf-8') == handbook_page(), '手册网页过期，请运行 python3 -B 工具/check_docs.py --rebuild')


def check_materials(site, shipped):
    catalog=load_json(DIST/'catalog.json')
    portable=load_json(DIST/'portable.json')
    system=load_json(DIST/'system.json')
    version=load_json(DIST/'release.json')['version']
    require(system['version']==catalog['version']==version, '版本不一致')
    cases=catalog['cases']
    ids={case['id'] for case in cases}
    require(len(ids)==len(cases) and ids==set(portable), '材料编号重复或存在未登记的实现')
    chapters={ch['id'] for ch in catalog['chapters']}
    from project import effect_names
    import inspect
    registered = set()
    require(chapters=={c['chapter'] for c in cases},'存在空分类或未归类材料')
    for case in cases:
        for name in ('scenes','intents'):
            words=case.get(name,[])
            require(words and all(w.strip() for w in words) and len(words)==len(set(words)),f"场景或检索词有误：{case['id']}")
        entry=portable[case['id']]
        require(all(case.get(k) for k in ('request','boundary','adoption')),f"缺少用途、取用条件或层级：{case['id']}")
        require(entry==case['portable'], f"材料契约不一致：{case['id']}")
        factory=entry['factory'].split('.')[-1]
        require(callable(getattr(pds_markup,factory,None)),f'缺少结构工厂：{factory}')
        names=set(effect_names(entry))
        require(not registered & names,f"取用名称重复：{case['id']}")
        registered.update(names)
        for spec in [entry,*entry.get('variants',{}).values()]:
            func=getattr(pds_markup,spec['factory'].rsplit('.',1)[-1])
            require(spec['contract'].strip() and '.md#' not in spec['contract'],f"缺少行为契约：{case['id']}")
            props=spec['props'] if spec is not entry else case['props']
            inspect.signature(func).bind(**props)
            require(func(**props),f"取用示例无输出：{case['id']}")
    for row in [*cases,*system['foundations'],*system['rules']]:
        terms=row.get('intents',row.get('terms',[]))
        require(any(t.isascii() and re.search('[a-z]',t) for t in terms),f"缺少英文检索词：{row['id']}")
    if shipped:
        return len(cases)
    src=load_json(SYSTEM/'materials/catalog.json')
    for name in ('fragments.json','portable-fragments.json'):
        require(set(load_json(DIST/name))==ids, f'{name} 有多余或缺失材料')
    lab=(LAB/'index.html').read_text(encoding='utf-8')
    raw=re.search(r'<script id="lab-data" type="application/json">(.*?)</script>',lab,re.S)
    require(raw, '动效库缺少检索数据')
    embedded=json.loads(raw[1])
    snippets=embedded.pop('adoptionFragments',None)
    from pds_motion import search_policy
    require(embedded.pop('searchPolicy',None)==search_policy(), '动效页检索规则过期，须重建动效库')
    require(embedded==catalog and snippets==load_json(DIST/'portable-fragments.json'), '检索或取用资料已变化，须重建动效库')
    routes=re.findall(r'data-copy-case="(effect-\d+)"[^<]*>[^<]*</button>\s*<a href="design/reference.html#reference-material-(effect-\d+)"',lab)
    require(routes==[(c['id'],c['id']) for c in cases],'动效与项目示例的链接有缺失、错号或重复')
    from runpy import run_path
    gallery=run_path(str(LAB/'build.py'))['sample_gallery']
    require((LAB/'comparison.html').read_text(encoding='utf-8')==gallery(SITE_NAV,cases,version),'整页样板或动效入口过期，请重建')
    require(SYSTEM/'source/handbook-cover.jpg' in site.docs[SYSTEM/'index.html'].links, '手册封面未引用')
    require((SYSTEM/'source/handbook-cover.jpg').stat().st_size<=1024**2, '手册封面超过 1 MiB')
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


class LibrarySite(Site):
    def link(self, owner, url, kind='link'):
        # Node built-ins belong to the maintenance runner, never to the preview or the delivery.
        if kind=='module' and owner in BROWSER_TOOLS and url in {
            'node:assert/strict','node:child_process','node:events','node:fs','node:http','node:path','node:url','node:timers/promises'
        }:
            return
        # Vite and the optional host test supply these imports in a disposable project.
        if kind=='module' and owner==ROOT/'工具/react-host.jsx' and url in {
            'react','react-dom/client','./design/index.js','./design/index.css','./design/icons.svg?url'
        }:
            return
        return super().link(owner,url,kind)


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


def embedded_sample(text, system, portable, *, upgrade=False):
    raw,config=sample_config(text)
    version, name = config['version'], config['id']
    require(config['release']==version and f'<style id="personal-frontend-{version}">' in text,
            f'{name} 样板内部版本不一致')
    if version != system['version']:
        if not upgrade:
            return text
        # The old version inside the JS body remains in place until its stamp has been validated.
        require(text.count(f"const release = '{version}'")==1,f'{name} 内嵌运行时版本不符')
        config['version']=config['release']=system['version']
        text=text.replace(f'<style id="personal-frontend-{version}">',
                          f'<style id="personal-frontend-{system["version"]}">',1)
        text=text.replace('const project = Object.freeze('+raw+');',
                          'const project = Object.freeze('+json.dumps(config,ensure_ascii=False)+');',1)
    materials = config['materials']
    available = set(portable) | {f['id'] for f in system['foundations']}
    require(not set(materials)-available, f'{name} 样板含未登记材料')
    css, js = material_files(portable, materials)
    density, tokens = config.get('density','comfortable'), config.get('tokens',{})
    values = theme_values(system, config['theme'], density, tokens)
    palette = project_palette(f'.pds[data-pds-project="{name}"]',system,values,density,tokens)
    for kind, names in [('css',(*CORE_CSS,*css)),('js',('runtime.js',*js))]:
        head,_,tail=sample_block(text,kind,name)
        parts = [script_body(f,inside(DIST,DIST/f).read_text(encoding='utf-8')).strip() for f in names]
        if kind=='css':
            parts.append(palette)
        else:
            parts.append('window.PersonalDesign = PersonalDesign;')
        source = '\n\n'.join(parts)
        require(not re.search('</(?:style|script)\\b',source,re.I),f'{name} 不能直接内嵌 {kind}')
        text = head+f'/* pds:{kind} {stamp(source)} */\n{source}\n/* /pds:{kind} */'+tail
    return text


def check_documents(files, shipped=False, overrides=None, *, full=False):
    changes = {} if shipped else working_changes()
    stats = budgets(files, shipped, overrides, changes)
    if not shipped:
        # Point maintainers to editable sources, not generated copies of the same sentence.
        inputs = {p for p in files if p.suffix=='.md' and p.name!='经验与纠错.md'}
        inputs.update([SYSTEM/'source/lessons.json', SYSTEM/'source/system.json', SYSTEM/'materials/catalog.json'])
        hints = {str(p.relative_to(ROOT)):lines for p in sorted(inputs)
                 if (lines:=shorthand_lines(p.read_text(encoding='utf-8')))}
        if hints:
            stats['请核对以下行，单独阅读能否看懂编号或缩写']=hints
    pending = review_targets(changes)
    if pending:
        stats['改动后请核对，含义未变无需改写'] = pending
    check_entry(overrides)
    site = LibrarySite(ROOT,files,overrides,public_links={} if shipped else PUBLIC_LINKS)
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
    if not shipped:
        for path, approved in PUBLIC_LINKS.items():
            require(all(('navigation',url) in site.docs[path].urls for url in approved),
                    f'已发布的入口缺失：{path.relative_to(ROOT)}')
        check_rules()
    stats['materialContracts']=check_materials(site,shipped)
    site.finish()
    if not shipped:
        system=load_json(DIST/'system.json')
        samples = [(LAB if s==LIVE_SAMPLE else s)/'index.html' for s in SAMPLES]
        screens = [SYSTEM/'index.html',LAB/'comparison.html',SYSTEM/'design/reference.html',
                   LAB/'design/reference.html',*samples]
        stats['caseReview']=audit(site,screens,DIST,system,{},library=True,full=full,sample_pages=samples)
        signals=channels(SYSTEM)
        portable=load_json(DIST/'portable.json')
        known=set(portable) | {i['id'] for i in system['foundations']}
        gaps=sorted(set(signals)^set(system['feedback']) | {k for k,v in system['feedback'].items() if set(v['targets'])-known})
        if gaps:
            stats['案例与检查需配对']=gaps
    roots=[*(ROOT/name for name in READMES),ROOT/'AGENTS.md',ROOT/'.workbuddy/skills/personal-frontend/SKILL.md']
    if shipped:
        roots.extend(p for p in files if p.parent==SYSTEM/'templates' and p.suffix=='.md')
    else:
        gallery = {p for p in files if p.parent == ROOT/'整页样板/展示'}
        for name in READMES:
            require(gallery <= site.docs[ROOT/name].links, f'展示动图须从 {name} 可达')
        require(sum(p.stat().st_size for p in gallery) <= 1024**2, '展示动图合计限 1 MiB')
        for directory in (SYSTEM,LAB):
            entry=project_entries(directory/'design/project.json')
            require((directory/'design/reference.html').read_text(encoding='utf-8')==
                    reference_page(entry,directory/'design'),f'{directory.name} 的项目基准预览过期')
            for ext in ('css','js'):
                require((directory/f'design/index.{ext}').read_text(encoding='utf-8')==entry[ext], f'{directory.name} 的 {ext} 需重建')
            # The inspector URL is intentionally dynamic for bundlers. Check the exact generated
            # dependency on both library pages, without making it mandatory in production copies.
            site.link(directory/'design/index.js',entry['inspector'],'module')
        web=site.reachable([SYSTEM/'index.html'])
        trials=files & local_trials()
        if trials:
            require(not web.intersection(trials),'试样须与正式预览隔离')
            for trial in trials:
                if trial.suffix=='.html':
                    require(site.reachable([trial])=={trial},f'试样须能独立打开：{trial.name}')
            require(sum(p.stat().st_size for p in trials)<=SAMPLE_MIB*1024**2, '本地试样超限')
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
            raw=page.read_text(encoding='utf-8')
            require(embedded_sample(raw,system,portable)==raw,f'{folder.name} 共用材料过期，请使用 --rebuild')
            require(site.reachable([guide])==group, f'样板说明有遗漏或跨区引用：{folder.name}')
            require(site.reachable([page])=={page}, f'样板页面必须能独立打开：{folder.name}')
            preview={page,folder/SAMPLE_COVERS[folder]}
            require(all(public_file(p.relative_to(ROOT).as_posix()) is None for p in group-preview),
                    f'样板说明和其他截图不对外开放：{folder.name}')
            require(web.intersection(group)==preview and preview<=site.docs[LAB/'index.html'].links,
                    f'演示台仅可链接样板原页和桌面预览：{folder.name}')
        source=ROOT/'demos.html'
        require(source not in web and source in site.docs[ROOT/'工具/维护.md'].links, '离线原始材料只保留维护入口')
        for path in files-{source}:
            if path.suffix=='.html' or path.parent==DIST and path.suffix in {'.svg','.css','.js'}:
                require(path in web or path in trials, f'页面或资源没有入口：{path.relative_to(ROOT)}')
        for path in web:
            url='/'+path.relative_to(ROOT).as_posix()
            require(public_file(url)==path,f'预览未开放页面所需文件：{url}')
    visited=site.reachable(roots)
    for path in sorted(files):
        if path.suffix=='.md':
            require(path in visited, f'文档没有入口：{path.relative_to(ROOT)}')
    return dict(stats, localLinks=site.count)


def refresh_samples(system, portable, selected):
    """Plan every page and guide first. One edited region cancels the whole sample change."""
    folders={p.name[:2]:p for p in SAMPLE_COVERS}
    before,updates={},{}
    summary={'upgraded':[],'pinned':[],'current':[]}
    for code,folder in sorted(folders.items()):
        page,guide=inside(ROOT,folder/'index.html'),inside(ROOT,folder/'DESIGN.md')
        raw=page.read_bytes()
        text=raw.decode('utf-8').replace('\r\n','\n')
        _,config=sample_config(text)
        old=config['version']
        next_text=embedded_sample(text,system,portable,upgrade=code in selected)
        if old==system['version']:
            summary['current'].append(code)
        elif code not in selected:
            summary['pinned'].append(code)
            continue
        else:
            summary['upgraded'].append(code)
            key=guide.relative_to(ROOT).as_posix()
            before[key]=guide.read_bytes()
            notes=before[key].decode()
            require(re.findall(r'取用 (\d+\.\d+\.\d+)',notes)==[old],f'{code} 的 DESIGN.md 取用版本不符')
            updates[key]=notes.replace('取用 '+old,'取用 '+system['version'],1).encode()
        if next_text!=text:
            key=page.relative_to(ROOT).as_posix()
            before[key]=raw
            updates[key]=next_text.encode()
    apply_files(ROOT,before,updates)
    return summary


def rebuild(upgrade_samples=''):
    """Refresh only this library's version labels and generated previews."""
    from contextlib import redirect_stdout
    from runpy import run_path
    from build import main as build_library
    from project import build as build_project
    try:
        import lxml.html
    except ImportError as exc:
        raise ValueError('重建开发预览需要带 lxml 的 Python，日常调用和文档检查无需它。') from exc
    codes={p.name[:2] for p in SAMPLE_COVERS}
    selected=codes if upgrade_samples=='all' else set(upgrade_samples.split(',')) if upgrade_samples else set()
    require(selected<=codes,'只能选择独立样板：'+','.join(sorted(codes)))
    system = load_json(inside(ROOT,SYSTEM/'source/system.json'))
    version = system['version']
    require(re.fullmatch(r'\d+\.\d+\.\d+',version), '源版本号格式无效')
    for name in READMES:
        readme = inside(ROOT,ROOT/name)
        title, body = readme.read_text(encoding='utf-8').split('\n',1)
        versions = re.findall(r'\b\d+\.\d+\.\d+\b',title)
        require(len(versions)==1,f'{name} 首行须有且只有一个版本号')
        write(ROOT,readme,title.replace(versions[0],version)+'\n'+body)
    for path in (SYSTEM/'templates/project.json', SYSTEM/'design/project.json', LAB/'design/project.json'):
        data = load_json(inside(ROOT,path))
        if data['baseline']['version']!=version or data.get('theme')!=system['project']['theme']:
            data['baseline']['version']=version
            data['theme']=system['project']['theme']
            write(ROOT,path,json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    with redirect_stdout(sys.stderr):
        build_library(showcase=True)
        for directory in (SYSTEM,LAB):
            build_project(directory/'design/project.json',preview=True)
        run_path(str(inside(ROOT, LAB/'build.py')))['main']()
    compiled, portable = load_json(DIST/'system.json'), load_json(DIST/'portable.json')
    return refresh_samples(compiled,portable,selected)


def delivery_entries(files, overrides):
    return {'个人前端双基准库/'+p.relative_to(ROOT).as_posix():
            overrides[p].encode() if p in overrides else p.read_bytes() for p in sorted(files)}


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
    try:
        with ZipFile(archive) as z:
            return (z.namelist()==list(entries) and
                    all(z.getinfo(n).file_size==len(data) and z.read(n)==data for n,data in entries.items()))
    except BadZipFile:
        return False


def check(*, packaging=False, full=False):
    files = source_files(inventory()) | local_trials()
    return {**check_tree(files,packaging=packaging), **check_documents(files,full=full)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--rebuild',action='store_true',help='同步库内版本、重建资源和预览，然后检查')
    parser.add_argument('--upgrade-samples',default='',help='配合 --rebuild 明确升版独立样板，如 02,05 或 all')
    parser.add_argument('--full',action='store_true',help='仅在影响范围不明时重跑全部适用案例')
    parser.add_argument('--report',type=Path,help='仅允许 tmp/check/ 内的 JSON 文件')
    args=parser.parse_args()
    try:
        require(args.rebuild or not args.upgrade_samples,'--upgrade-samples 须与 --rebuild 一起使用')
        samples=rebuild(args.upgrade_samples) if args.rebuild else None
        result=check(full=args.full)
        if samples is not None:
            result['samples']=samples
        if args.report:
            path=inside(ROOT,args.report)
            require(path.parent==ROOT/'tmp/check' and path.suffix=='.json', '报告仅写入 tmp/check/*.json')
            path.parent.mkdir(parents=True,exist_ok=True)
            write(ROOT,path,json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(result,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        raise SystemExit(str(exc))
