#!/usr/bin/env python3
"""Compose the motion catalog and the full-page gallery from the same release."""
from collections import Counter
from html import escape as e
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
SYSTEM = ROOT.parent/'个人设计系统'
sys.path.insert(0, str(SYSTEM))
sys.dont_write_bytecode = True
from pds_local import write
from project import entry_dependencies, license_text
from foundation_examples import variant_examples, site_header, site_favicon, studio_sidebar, studio_search, studio_action
import pds_intent as index
import pds_markup as ui

# Local symbols for catalog actions. Shared glyphs still come from icons.svg.
SYMBOLS = {
    'library':'<rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/>',
    'star':'<path d="m12 3 2.85 5.88 6.45.9-4.7 4.58 1.14 6.43L12 17.7l-5.74 3.09 1.14-6.43-4.7-4.58 6.45-.9L12 3Z"/>',
    'page':'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 9h18M9 9v11"/>',
    'window':'<rect x="8" y="8" width="13" height="12" rx="2.5"/><path d="M5 16.5A2.5 2.5 0 0 1 3 14V6.5A2.5 2.5 0 0 1 5.5 4H14a2.5 2.5 0 0 1 2.5 2"/>',
    'layout':'<rect x="3" y="3.5" width="18" height="17" rx="3"/><path d="M11 3.5v17M11 12h10"/>',
    'light':'<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17a8.5 8.5 0 0 0 0-17Z" fill="currentColor"/>',
    'pulse':'<path d="M2 12h5l3.5-9 4 18 3-9H22"/>',
    'input':'<rect x="2" y="6" width="20" height="12" rx="3"/><path d="M8 9v6M12 12h5"/>',
    'pointer':'<path d="m4 3 16 7-7 2.7L10 20 4 3Zm10.5 11.5 6 6"/>',
    'compare':'<rect x="3" y="4" width="7" height="16" rx="2"/><rect x="14" y="4" width="7" height="16" rx="2"/>',
    'sliders':'<path d="M3 7h4m5 0h9M3 17h9m5 0h4"/><circle cx="9.5" cy="7" r="2.5"/><circle cx="14.5" cy="17" r="2.5"/>',
    'close':'<path d="m6 6 12 12M6 18 18 6"/>',
    'external':'<path d="M6 18 18 6M7 6h11v11"/>',
    'back':'<path d="M19 12H5l6-6m-6 6 6 6"/>',
    'swap':'<path d="M4 8h16l-4-4M20 16H4l4 4"/>',
}
ADOPTIONS = {'all':'全部', 'default-candidate':'通用', 'conditional':'按需', 'topic':'专题'}
CHAPTER_ICONS = ('window','layout','light','motion','pulse','input','pointer')
SITE = json.loads((SYSTEM/'source/site-navigation.json').read_text(encoding='utf-8'))
SAMPLES = SITE['samples']

NOTES = {2:'此处只演示确认与关闭，数据保留。',7:'用按钮或 ⌘K 试用命令面板。',10:'深色遮罩只用于看图。',11:'也可用 Shift+F10 打开菜单。',48:'彩色纸片用于庆祝达成目标。',56:'展开后才能删除，也可用键盘操作。',64:'输入两个字母试试，例如 de。'}


def sample_url(page):
    return '../整页样板/'+page['folder']+'/index.html' if 'folder' in page else 'index.html'


def icon(name):
    if name not in SYMBOLS:
        return f'<svg class="pds-icon" viewBox="0 0 24 24" aria-hidden="true"><use href="../个人设计系统/dist/icons.svg#{e(name)}"></use></svg>'
    return f'<svg class="pds-icon" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none" aria-hidden="true">{SYMBOLS[name]}</svg>'


def control(name, label, attrs='', *, show_label=False):
    hint='' if show_label else f'title="{e(label)}" aria-label="{e(label)}" '
    caption=f'<span data-pds-sweep>{e(label)}</span>' if show_label else ''
    return (f'<button type="button" class="pds-button pds-button--quiet lab-action" '
            f'{hint}{attrs}>{icon(name)}{caption}</button>')


def link(label, href, key, blank=False, *, detail=False):
    item=dict(label=label,href=href,new_tab=blank,detail='inspector' if detail else '')
    row=ui.underline_links([item],label=label,ident=key,inline=detail)
    tag='span' if detail else 'div'
    return f'<{tag} class="lab-link">{row}</{tag}>'


def open_group(label, body, key):
    return ui.disclosure(label,body,ident=key,opened=True,trusted_html=True)


def sidebar(data):
    cases=data['cases']
    def row(key, name, glyph, count):
        active=str(key=='all').lower()
        return (f'<button class="pds-button pds-button--quiet lab-row" id="{key}" data-pds-option data-filter="{key}" aria-pressed="{active}">'
                f'{icon(glyph)}<span>{e(name)}</span><span class="lab-count">{count}</span></button>')
    top=(row('all','全部动效','library',len(cases))+row('stars','我的收藏','star',0)+
         row('early','空间动效','layout',sum(bool(a['early']) for a in data['adoption'].values()))+
         row('samples','整页实例','page',sum(bool(c['applications']) for c in cases)))
    chapters=''.join(row(ch['id'],ch['title'],glyph,sum(c['chapter']==ch['id'] for c in cases))
                     for ch,glyph in zip(data['chapters'],CHAPTER_ICONS))
    labels=dict.fromkeys(s for c in cases for s in c['scenes'])
    if len(CHAPTER_ICONS)!=len(data['chapters']):
        raise ValueError('同步动效目录的场景或分类入口')
    groups=dict.fromkeys(a['early'] for a in data['adoption'].values() if a['early'])
    scenes=''.join(f'<button class="pds-button pds-button--quiet" data-pds-option data-scene="{e(s)}"'
                   f'{" data-early hidden" if early else ""} aria-pressed="false">{e(s)}</button>'
                   for early,options in [(False,labels),(True,groups)] for s in options)
    switch=ui.switch('减少动效',name='reduce-motion',ident='reduce-motion')
    return f'''<aside class="lab-side" data-pds-sidebar="catalog" aria-label="素材筛选">
    <div class="lab-rail pds-scroll-region">
      <nav aria-label="浏览范围">{top}</nav>
      {open_group('素材分类',chapters,'categories')}
      {open_group('使用场景',f'<div class="lab-scenes" role="group" aria-label="符合任一所选场景">{scenes}</div>','scenarios')}
    </div>
    <div class="lab-preference">{switch}</div></aside>'''


def toolbar(data):
    counts=Counter(c['adoption'] for c in data['cases'])
    counts['all']=len(data['cases'])
    tabs=''.join(f'<button type="button" data-value="{mode}" aria-selected="{str(mode=="all").lower()}">{name} <span class="lab-count">{counts[mode]}</span></button>' for mode,name in ADOPTIONS.items())
    order=ui.segment([dict(label='常用优先',value='common'),dict(label='编号顺序',value='number')],label='浏览顺序')
    settings=ui.popover('浏览顺序',f'''<div id="ordering">{order}</div>
      <div class="lab-tool-export" data-pds-copy-group><b>整库资料</b>
      <button type="button" class="pds-button pds-button--compact" id="copy-all" data-pds-copy>复制说明</button>
      <button type="button" class="pds-button pds-button--compact" id="download-all" data-pds-result="lab-notice">下载文档</button></div>
      <p>包含全部 {len(data["cases"])} 项的使用说明。</p>''',trusted_html=True,trigger='工具',trigger_symbol='sliders',ident='directory-tools',placement='bottom-end')
    sample=ui.segment([dict(label=name,value=name) for name in ['全部样板',*SAMPLES]],label='整页实例')
    return f'''<header class="lab-toolbar" id="browse-tools">
     <div class="lab-line">
      <div class="lab-title"><h1 id="scope-title">全部动效</h1><span id="result-count" role="status"></span>
        <button class="pds-button pds-button--quiet pds-button--compact" id="reset-search" hidden>清空筛选</button></div>
      <div class="lab-tools">{settings}
        <button id="compare-open" class="pds-button pds-button--primary">{icon('compare')}并排比较</button></div>
     </div>
     <div class="lab-modes">
       <div class="pds-tabs" data-pds-selection="tabs" id="adoption" aria-label="采用范围"><i data-indicator></i>{tabs}</div>
       <div id="sample-picker" hidden>{sample}</div>
       <div id="with-samples">{ui.checkbox('有整页实例',ident='only-applied')}</div>
     </div>
    </header>
    <div id="selection-bar" hidden><span class="tray-title">已选比较</span><div id="selected-items"></div>
      <button class="pds-button pds-button--quiet pds-button--compact" id="clear-pair">清空</button></div>'''


def comparison_tools(cases):
    options=[dict(label=f"{c['number']:02}　{c['name']}",value=c['id']) for c in cases]
    selects=''.join(ui.select_control(options,label=side+'侧动效',ident='pair-'+str(i)) for i,side in enumerate('左右'))
    return f'''<header id="pair-tools" hidden>
    <div class="lab-line"><div class="lab-title">{control('back','返回浏览','id="compare-close"',show_label=True)}
     </div>
     <div class="lab-tools"><button type="button" class="pds-button" id="swap-pair">{icon('swap')}交换位置</button></div>
    </div><div id="select-store" class="pair-selects">{selects}</div></header>'''


def card(c, fragment):
    key=c['id']
    number=c['number']
    title=e(c['name'])
    title_link=link(c['name'],'#'+key,'title-'+key,detail=True)
    star=control('star','收藏'+c['name'],'data-star aria-pressed="false"')
    compare=control('compare','加入比较 '+c['name'],'data-compare aria-pressed="false"')
    return f'''<article id="{key}" data-case="{key}" data-layout="{c["layout"]}" class="lab-card" aria-label="{number:02} {title}">
      <header class="lab-card-head">
        <h2><span class="pds-mono">{number:02}</span>{title_link}</h2>
        <div class="lab-card-actions">{compare}{star}</div>
      </header>
      {fragment}
      <div class="lab-card-caption"><span>{e(c.get("caption",c["intents"][0]))}</span>
        <button class="pds-button pds-button--quiet" data-detail aria-controls="inspector" aria-expanded="false" aria-label="查看{title}资料"><span data-pds-sweep>资料</span>{icon('chevron')}</button>
      </div>
    </article>'''


def application_links(c):
    entries=[]
    for name,action in c['applications'].items():
        if name=='动效库':
            entries.append(f'<div class="lab-example"><div>动效库</div><p>{e(action)}</p></div>')
            continue
        href=sample_url(SAMPLES[name])
        if name=='间页':
            href+={1:'#focus',47:'#forward-link'}.get(c['number'],'')
        if name=='光册' and c['number'] in (38,47,68):
            href+='#grid'
        row=link(name,href,c['id']+'-'+name,True)
        entries.append(f'<div class="lab-example" data-project="{e(name)}"><div>{row}{icon("external")}</div><p>{e(action)}</p></div>')
    return ui.disclosure('整页实例',''.join(entries),trusted_html=True,ident=c['id']+'-samples') if entries else ''


def page_examples():
    # Only show the original desktop images when explicitly browsing examples.
    links=[]
    for name,page in SAMPLES.items():
        if 'folder' not in page:
            continue
        task=e(page['title'])
        url=sample_url(page)
        src=url.rsplit('/',1)[0]+'/'+page.get('cover','桌面.jpg')
        links.append(f'''<a data-view="{e(name)}" href="{url}" target="_blank" rel="noopener" hidden>
          <img alt="{task}样板" loading="lazy" src="{src}">
          <span><b>{name}</b>{task}{icon('external')}</span>
        </a>''')
    return '<section id="page-examples" hidden><h2>在整页中查看</h2><div>'+''.join(links)+'</div></section>'


def lab_data(catalog, fragments, foundations):
    """The inspector and the copy action use the same files as project entries."""
    adoption={}
    motion=catalog['knowledge']['motion']
    for case in catalog['cases']:
        key=case['id']
        option=motion[key]
        css,js=entry_dependencies({key:case['portable']},[key])
        variants=variant_examples(case)
        purposes={case['names'][0]:option['when']}
        for name in variants:
            purposes[name]=option['variants'][name]['when']
        adoption[key]=dict(files=[*css,*js],variants=variants,
                           purposes=purposes,early=option.get('early'))
    # Protect only foundation phrases that would otherwise split into action names.
    words=index.vocabulary(catalog['cases'],catalog)
    actions=index.phrase_pattern(words)
    base=[f for f in foundations if not f.get('effect')]
    protected=sorted(w for w in index.vocabulary(base,catalog)-words if actions.search(w))
    # Keep the rest of the library's knowledge out of the interactive preview.
    return dict(version=catalog['version'],chapters=catalog['chapters'],cases=catalog['cases'],
                workflows=catalog['workflows'],adoptionFragments=fragments,adoption=adoption,foundationTerms=protected)


def details(c, chapters, motion, version, adoption):
    key=c['id']
    number=c['number']
    name=e(c['name'])
    portable=c['portable']
    note=NOTES.get(number,'专题效果仅在指定区域使用。' if c['adoption']=='topic' else '')
    tags=' · '.join(e(t) for t in c['keywords'])
    factories='、'.join(spec['factory'] for spec in [portable,*portable.get('variants',{}).values()])
    # Token values refer to the library, not to the entire duration of a specific effect.
    tokens=[]
    for token in c['parameters']['motionTokens']:
        if token in motion:
            unit='' if token=='ease' else 'px' if token=='staggerOffset' else 'ms'
            tokens.append(f'<div><dt>{e(token)}</dt><dd>{e(str(motion[token]))}{unit}</dd></div>')
    implementation=f'<p>{e(c["request"].strip("「」"))}</p><p>{e(c["implementation"])}</p><p>{tags}</p>'
    if tokens:
        implementation+='<dl class="lab-params">'+''.join(tokens)+'</dl>'
    purposes=''.join(f'<p>{e(when)} <code>{e(render)}</code></p>'
                     for render,when in adoption['purposes'].items())
    usage=f'''<p>{e(c["boundary"])}</p><dl class="lab-deps"><dt>结构工厂</dt><dd>{e(factories)}</dd>
       <dt>配套文件</dt><dd>{e('、'.join(adoption['files']))}</dd></dl>
       <p>用同调 {version} 取用 {key}，把实现复制进目标项目，再接入实际内容和操作结果。</p>
'''
    return f'''<section class="lab-info" data-info="{key}" hidden>
      <div class="lab-info-body pds-scroll-region">
       <div class="lab-info-lead">
         <p class="lab-meta">{e(chapters[c["chapter"]])}　/　{ADOPTIONS[c["adoption"]]}</p>
         <h2>{name}</h2><p class="lab-english">{e(c["english"])}</p>
         {purposes}
         {f'<p class="lab-note">{e(note)}</p>' if note else ''}
       </div>
       {application_links(c)}
       {open_group('实现参数',implementation,key+'-parameters')}
       {ui.disclosure('项目取用',usage,trusted_html=True,ident=key+'-usage')}
      </div>
      <div class="lab-info-foot" data-pds-copy-group>
        <button class="pds-button pds-button--primary" data-pds-copy data-copy-case="{key}">复制取用资料</button>
        <a href="design/reference.html#reference-material-{key}" target="_blank" rel="noopener"><span data-pds-sweep>查看项目示例</span>{icon("external")}</a>
      </div>
    </section>'''


def sample_gallery(site, cases, version):
    """Keep the published fourth URL. Each view runs the real page at a known viewport."""
    header=site_header(site,prefix='../',current='整页样板',
                          search=studio_search('搜索样板与动效','搜索样板、动效或操作，如「分派」'))
    samples=site['samples']
    # Preserve the reading order within the full-page gallery only.
    highlights={
        '间页': (62,18,45,47,5,10,9,1),
        '工务': (63,18,53,54,1,7,59,9),
        '动效库': (18,5,52,53,60),
        '光册': (10,38,68,62,5,9,47,59),
        '刻度': (41,62,1,18,47,5,9),
        '叠印': (55,18,52,4,62,1,2,9,47,59)
    }
    views=json.loads((ROOT.parent/'工具/viewports.json').read_text(encoding='utf-8'))
    modes=[{'label':view['label'],'value':key} for key,view in views.items()]
    sizes=json.dumps({key:[view['width'],view['height']] for key,view in views.items()})
    pages=[];entries=[];groups=[]
    for order,(project,page) in enumerate(samples.items()):
        code,title,symbol=page['id'],page['title'],page['icon']
        url,first=sample_url(page),highlights.get(project,())
        actions=[item for item in cases if project in item['applications']]
        if not actions:
            raise ValueError(f'{project} 未登记实际用到的动效')
        actions.sort(key=lambda c: first.index(c['number']) if c['number'] in first else 100+c['number'])
        entries.append((code,f'{project} · {title}',symbol,None))
        rows=[];instructions=[]
        for i,case in enumerate(actions):
            num=f"{case['number']:02}"
            label=e(case['name']);action=e(case['applications'][project])
            loc=code+'-'+num
            rows.append(f'''<a href="#{loc}" data-find="{num} {label}" data-group="{project}" data-keywords="{action}">
              <span class="pds-mono">{num}</span><span class="pds-title"><span>{label}</span></span></a>''')
            instructions.append(f'''<div class="sample-instruction" id="{loc}"{'' if i==0 else ' hidden'}>
              <div class="sample-instruction-title"><span class="pds-mono">{num}</span><strong>{label}</strong></div>
              <p>{action}</p>{studio_action("查看动效","index.html#"+case["id"],loc+"-more")}</div>''')
        groups.append(f'''<nav aria-label="{project}的动效" data-sample-uses="{code}" class="studio-group sample-uses"{' hidden' if order else ''}>
           <h2>页面中的动效<small>{len(actions)}</small></h2>{"".join(rows)}</nav>''')
        mode=ui.segment(modes,label=project+'预览尺寸',value='desktop')
        pages.append(f'''<section class="studio-sample" id="{code}" data-studio-view{' hidden' if order else ''}>
         <header class="studio-bar"><div class="studio-heading"><h1>{project}</h1><span>{title}</span></div>
          <div class="studio-actions">{mode}<a class="pds-button pds-button--primary" href="{url}" target="_blank" rel="noopener">打开样板{ui.icon("external")}</a></div></header>
         <div class="sample-brief">{"".join(instructions)}</div>
         <div class="sample-mat"><div class="sample-stage"><div class="sample-browser">
           <iframe title="{project} · {title}" data-src="{url}" allow="clipboard-write"></iframe>
         </div></div></div>
         <footer class="sample-caption"><span>{order+1:02}　/　{len(samples):02}</span>
           <span class="sample-size pds-mono"></span></footer>
        </section>''')
    rail=studio_sidebar('samples','整页样板',[('整页样板',entries)],extra=''.join(groups),trusted_html=True)
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<!--
{license_text()}-->
      <meta name="viewport" content="width=device-width,initial-scale=1"><title>整页样板 · 同调</title>
      {site_favicon(site,'../')}<link rel="stylesheet" href="../个人设计系统/design/index.css?v={version}">
      <link rel="stylesheet" href="../个人设计系统/dist/foundation-preview.css?v={version}">
      <link rel="stylesheet" href="source/catalog.css?v={version}"></head>
      <body class="pds pds-studio" data-pds-project="handbook">{header}
       <div class="studio-shell">{rail}<main class="studio-main sample-main pds-scroll-region" data-sizes="{e(sizes)}" tabindex="-1">{"".join(pages)}</main></div>
       <script type="module" src="source/comparison.js?v={version}"></script>
      </body></html>'''



def main():
    def read(name):
        return json.loads((SYSTEM/name).read_text(encoding='utf-8'))
    system=read('dist/system.json')
    data=lab_data(read('dist/catalog.json'),read('dist/portable-fragments.json'),system['foundations'])
    cases=data['cases']
    release=read('dist/release.json')
    data['revision']=release['revision']
    fragments=read('dist/fragments.json')
    motion=system['motion']
    site=SITE
    chapters={s['id']:s['title'] for s in data['chapters']}
    version=release['version']
    search=dict(label='搜索动效',placeholder='搜索操作、名称或编号，如「下一篇」',
                           ident='lab-search',maxlength=128,shortcut='/',keys='/',extra_class='lab-search')
    header=site_header(site,prefix='../',current='动效库',search=search)
    # Keep the opening selection, then show general-purpose controls in number order.
    first=(18,41,62,47,53,63,54,10,38)
    def placement(c):
        if c['number'] in first:
            return 0,first.index(c['number'])
        return (1 if c['adoption']=='default-candidate' else 2),c['number']
    cards=''.join(card(c,fragments[c['id']]) for c in sorted(cases,key=placement))
    info=''.join(details(c,chapters,motion,version,data['adoption'][c['id']]) for c in cases)
    payload=json.dumps(data,
                       separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
    page=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<!--
{license_text()}-->
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="design-system-version" content="{version}"><title>动效库 · 同调</title>
    {site_favicon(site,'../')}<link rel="stylesheet" href="design/index.css?v={version}">
    <link rel="stylesheet" href="../个人设计系统/dist/effects.css?v={version}">
    <link rel="stylesheet" href="source/catalog.css?v={version}"></head>
    <body class="pds pds-studio pds-catalog" data-pds-project="motion-lab">
    <a class="pds-button pds-catalog-skip" href="#lab-main">跳到案例</a>
    {header}<div class="lab-shell">{sidebar(data)}
      <main id="lab-main" tabindex="-1">
        {toolbar(data)}{comparison_tools(cases)}
        <div class="lab-scroll pds-scroll-region" id="gallery" tabindex="0" aria-label="动效预览">
         <div class="lab-results"><div class="pds-catalog-cases" id="cards">{cards}</div>{page_examples()}</div>
         <section class="pds-catalog-empty" id="lab-empty" hidden>
          <h2>没有匹配的动效</h2><p></p><button class="pds-button" id="empty-reset">查看全部动效</button>
         </section>
         <footer class="lab-footer"><span>同调　{version}</span>
         {link('查看设计手册','../个人设计系统/index.html','guide-link')}
         {link('浏览整页样板','comparison.html','sample-link')}</footer>
        </div>
       <aside id="inspector" data-pds-sidebar="inspector" data-pds-side="right" aria-label="取用资料" hidden>
        <header><span class="pds-mono" id="detail-code"></span>
         <div>{control('chevron','上一项','id="previous-case"')}{control('chevron','下一项','id="next-case"')}
         {control('close','关闭资料','id="close-detail"')}</div>
        </header>
        {info}
       </aside>
      </main>
    </div>{ui.toast(ident='lab-notice')}
    <script id="lab-data" type="application/json">{payload}</script>
    <script type="module" src="source/app.js?v={version}"></script></body></html>'''
    write(ROOT,ROOT/'index.html',page)
    write(ROOT,ROOT/'comparison.html',sample_gallery(site,cases,version))
    print('Built Motion Lab: 73 cases;',release["version"])
if __name__=='__main__':main()
