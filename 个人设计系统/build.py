#!/usr/bin/env python3
"""Generate a versioned, framework-free release and human-readable handbook."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from pds_local import inside, local_url, write
from project import CORE_FILES, material_files, project_entries
import argparse, json, re, html as esc
from pds_markup import checkbox, disclosure, icon, accordion, tabs, switch, segment, drawer, dialog, sheet, popover, tooltip, dropdown, press_menu, command_palette, toast, lightbox, fab, page_navigation, page_header, page_intro, site_header
from foundation_examples import (render as foundation_examples, portable_examples, reference_media,
                                 gesture_examples, scroll_examples, material_examples, feedback_examples, sequence_examples)

ROOT = Path(__file__).resolve().parent
def dump(path, data):
    write(ROOT, path, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
def token_name(name):
    return re.sub(r'([a-z])([A-Z])', r'\1-\2', name).lower()
def stage(case):
    from lxml import html, etree
    if case['number'] in [12,13,15,36,37,38,39,42,44,46,47,73]:
        node=html.fromstring(sequence_examples(demo=True)[case['id']].replace('reference-','pds-'+case['id']+'-'))
        for frame in node.xpath('.//*[@class="pds-sequence"]'):frame.set('class','pds-sequence stage')
        for controls in node.xpath('.//*[@class="pds-sequence-controls"]'):controls.set('class','pds-demo-controls')
        return '<div class="pds-demo" data-material="'+case['id']+'">'+etree.tostring(node,encoding='unicode',method='html')+'<p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    if case['number'] in [41,43,48,54,58,59,60,63,64,65,66,67]:
        markup=feedback_examples(demo=True)[case['id']].replace('reference-','pds-'+case['id']+'-')
        node=html.fromstring(markup)
        for controls in node.xpath('.//*[@class="pds-feedback-controls"]'):controls.set('class','pds-demo-controls')
        return '<div class="pds-demo" data-material="'+case['id']+'">'+etree.tostring(node,encoding='unicode',method='html')+'<p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    if case['number'] in list(range(22,36))+[40,50,68]:
        markup=material_examples(demo=True)[case['id']].replace('reference-','pds-'+case['id']+'-')
        node=html.fromstring(markup)
        # Preserve the original compact example controls, without changing business buttons.
        for button in node.xpath('.//*[@data-material-toggle and not(@data-material-target)]'):button.set('class',' '.join(c for c in button.get('class','').split() if c!='pds-button')+' btn')
        for controls in node.xpath('.//*[@class="pds-material-controls"]'):controls.set('class','pds-demo-controls')
        if case['number']==35:
            surface=node.xpath('.//*[contains(concat(" ",@class," ")," pds-material ")]')[0];surface.set('class',surface.get('class')+' stage')
        return '<div class="pds-demo" data-material="'+case['id']+'">'+etree.tostring(node,encoding='unicode',method='html')+'<p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    if case['number'] in [14,16,17,19,20,45,49,61,71,72]:
        markup=scroll_examples(demo=True)[case['id']].replace('reference-','pds-'+case['id']+'-')
        node=html.fromstring(markup)
        for button in node.xpath('.//button'):button.set('class',button.get('class','')+' btn')
        markup=etree.tostring(node,encoding='unicode',method='html')
        hint='<div class="pds-demo-controls"><span data-scroll-hint>↕ 滚动试试</span></div>' if case['number']==49 else ''
        return '<div class="pds-demo" data-material="'+case['id']+'"><div class="stage">'+markup+'</div>'+hint+'<p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    if case['number'] in [51,55,56,57,69,70]:
        markup=gesture_examples(demo=True)[case['id']].replace('reference-','pds-'+case['id']+'-')
        return '<div class="pds-demo" data-material="'+case['id']+'"><div class="stage pds-gesture-preview">'+markup+'</div><p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    if case['number'] in [5,6,7,8,9,10,11,21]:
        n=case['number'];ident='pds-'+case['id']+'-business'
        source=html.fromstring(case['stageHTML'])
        background=''.join(etree.tostring(el,encoding='unicode',method='html') for el in source.xpath('.//*[@class="page"]'))
        actions=[{'label':v,'value':str(i)} for i,v in enumerate({8:['重命名','复制链接','移动到…','删除'],11:['保存图片','复制链接','举报'],21:['分享','收藏','编辑']}.get(n,[]))]
        if n==5:markup='<div class="stage pds-anchor-preview">'+background+popover('从触发点长出来','<p>与按钮相邻，从同一个触发点连续展开。</p>',ident=ident,local=True)+'</div>'
        elif n==6:markup='<div class="stage pds-anchor-preview pds-anchor-preview--tooltip">'+tooltip('悬停看提示','复制链接',ident=ident+'-1',local=True)+tooltip('延迟 280ms','再等一下就出来',ident=ident+'-2',local=True)+'</div>'
        elif n==7:markup=command_palette('搜索命令',[{'value':'new','label':'新建文件','shortcut':'↵'},{'value':'theme','label':'切换主题','shortcut':'⌘T'},{'value':'export','label':'导出','shortcut':'⌘E'}],trigger='⌘K 呼出',ident=ident,local=True)
        elif n==8:markup='<div class="stage pds-anchor-preview">'+background+dropdown('资料操作',actions,ident=ident,local=True)+'</div>'
        elif n==9:markup=toast('已保存到「我的收藏」',trigger='触发提示',ident=ident,local=True)
        elif n==10:markup=lightbox('图片预览',reference_media(),ident=ident,local=True)
        elif n==11:markup='<div class="stage pds-anchor-preview pds-anchor-preview--press">'+press_menu('长按或 Shift+F10 打开操作菜单',actions,content='<span class="pds-press-sample" aria-hidden="true"></span>',ident=ident,local=True)+'<span class="pds-press-hint">按住 0.55 秒</span></div>'
        else:markup=fab('展开快捷操作',actions,ident=ident,local=True)
        if n in [7,9] and background:
            fragment=html.fromstring(markup);viewport=fragment.xpath('.//*[contains(concat(" ",@class," ")," '+('pds-overlay-viewport' if n==7 else 'pds-toast-viewport')+' ")]')[0];viewport.insert(0,html.fromstring(background));markup=etree.tostring(fragment,encoding='unicode',method='html')
        return '<div class="pds-demo" data-material="'+case['id']+'">'+markup+'<p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    if case['number'] in [1,2,3]:
        source=html.fromstring(case['stageHTML']);n=case['number'];ident='pds-'+case['id']+'-overlay'
        background=''.join(etree.tostring(el,encoding='unicode',method='html') for el in source.xpath('.//*[@class="page"]/*'))
        if n==1:markup=drawer('筛选条件',checkbox('仅显示收藏',name='favorites',checked=True,extra_class='demo-choice'),ident=ident,background=background,local=True)
        elif n==2:markup=dialog('确认删除？',''.join(etree.tostring(el,encoding='unicode',method='html') for el in source.xpath('.//*[@class="card"]/*[self::i]')),ident=ident,background=background,confirm_label='删除',action='demo-delete',danger=True,local=True)
        else:markup=sheet('分享到',checkbox('附带项目说明',name='include-description',checked=True,extra_class='demo-choice'),ident=ident,background=background,local=True)
        el=html.fromstring(markup);el.set('data-node',{1:'d-drawer',2:'d-modal',3:'d-sheet'}[n]);viewport=el.xpath('./div[@class="pds-overlay-viewport"]')[0];viewport.set('class','pds-overlay-viewport stage')
        for button in el.xpath('.//button'):button.set('class',button.get('class')+' btn')
        return '<div class="pds-demo" data-material="'+case['id']+'">'+etree.tostring(el,encoding='unicode',method='html')+'<p class="pds-demo-status" data-demo-status role="status" aria-live="polite"></p></div>'
    el = html.fromstring(case['stageHTML'])
    prefix = 'pds-' + case['id']
    ids = {}
    for n in el.iter():
        if n.get('id'):
            old = n.get('id'); ids[old] = prefix + '-' + old
            n.set('data-node', old); n.set('id', ids[old])
    for n in el.iter():
        for attr in ['for', 'aria-controls', 'aria-labelledby']:
            if n.get(attr) in ids: n.set(attr, ids[n.get(attr)])
    controls = html.Element('div', {'class': 'pds-demo-controls'})
    for b in list(el.xpath('.//button[contains(concat(" ",@class," ")," trig ") or contains(concat(" ",@class," ")," go ")]')):
        if case['number']!=5:
            b.getparent().remove(b); controls.append(b)
        b.set('aria-controls', el.get('id') or prefix + '-stage')
        if any(x in b.get('class', '') for x in ['js-drawer','js-modal','js-sheet','js-pop','js-cmd','js-dd']):
            b.set('aria-expanded', 'false')
    if not el.get('id'): el.set('id', prefix + '-stage')
    n=case['number']
    if n in [19,20,45]:
        body=el.xpath('.//*[@class="body"]')[0]
        from copy import deepcopy
        source=list(body)
        for i in range(24-len(source)):body.append(deepcopy(source[i%len(source)]))
    if n in [1,3]:
        panel=el.xpath('.//aside')[0] if n==1 else el.xpath('.//*[contains(concat(" ",@class," ")," sheet ")]')[0]
        for placeholder in list(panel.xpath('./i')):panel.remove(placeholder)
        panel.append(html.fromstring(checkbox('仅显示收藏' if n==1 else '附带项目说明',name='favorites' if n==1 else 'include-description',checked=True,extra_class='demo-choice')))
        close=etree.SubElement(panel,'button',{'class':'btn','data-close':'','type':'button'});close.text='完成筛选' if n==1 else '完成分享'
    if n==4:
        el.set('data-pds-accordion','single')
        for acc in el.xpath('.//*[contains(concat(" ",@class," ")," acc ")]'):
            acc.set('data-pds-disclosure','')
            body=acc.xpath('.//*[@class="acc-b"]')[0];body.set('class','acc-b pds-reveal-body');body.set('data-expanded',str('open' in acc.get('class','').split()).lower())
            header=acc.xpath('.//*[@class="acc-h"]')[0];header.set('data-disclosure-trigger','')
            for svg in header.xpath('./svg'):header.remove(svg)
            header.append(html.fromstring(icon('chevron','pds-icon')))
    if n==53:
        box=el.xpath('.//*[@class="d-cb"]')[0]
        for child in list(box):box.remove(child)
        box.append(html.fromstring(checkbox('记住这台设备',name='remember-device',checked=True)))
    if n==60:
        slot=el.xpath('.//*[@data-copy-check]')[0]
        glyph=html.fromstring(icon('check','ck pds-checkmark'))
        for path in glyph.xpath('.//path'):path.set('pathLength','1')
        slot.getparent().replace(slot,glyph)
    if n==7:
        panel=el.xpath('.//*[@class="pal"]')[0]
        search=panel.xpath('.//*[@class="srch"]')[0];search.clear();search.set('class','srch')
        etree.SubElement(search,'input',{'aria-label':'搜索命令','placeholder':'搜索命令…','type':'search'})
        for i,li in enumerate(panel.xpath('.//li')):
            label=''.join(li.itertext()).strip();li.clear()
            button=etree.SubElement(li,'button',{'type':'button','data-command':str(i),'role':'option'});button.text=label
    if n==10:
        for i,thumb in enumerate(el.xpath('.//*[@data-lb]'),1):thumb.set('aria-label','打开预览 '+str(i))
    if n==38: el.xpath('.//*[@data-node="d-stag"]')[0].set('class','d-stag')
    if n==39:
        close=html.Element('button',{'class':'close-shared','aria-label':'收起详情'});close.text='×';el.append(close)
        el.xpath('.//*[@class="detail"]/b')[0].text='从缩略图展开的项目详情'
    if n==56:
        empty=html.Element('div',{'class':'empty','hidden':''});empty.text='列表已清空';el.xpath('.//*[@data-node="d-swipe"]')[0].append(empty)
    if n in [18,62]:
        group=el.xpath('.//*[@class="bar"]')[0] if n==18 else el.xpath('.//*[@data-node="d-seg"]')[0]
        group.set('data-pds-selection','tabs' if n==18 else 'segment')
        group.set('aria-label','演示内容' if n==18 else '时间范围')
        indicator=group.xpath('./*[contains(concat(" ",@class," ")," ind ") or @class="thumb"]')[0]
        indicator.set('data-indicator','')
        for i,b in enumerate(group.xpath('./button')):
            b.set('data-value',str(i));b.set('aria-selected' if n==18 else 'aria-checked',str(i==0).lower())
            if n==18:
                b.set('id',prefix+'-tab-'+str(i));b.set('aria-controls',prefix+'-panel-'+str(i))
        if n==18:
            group.getparent().set('data-pds-tabs','')
            panes=el.xpath('.//*[@class="panes"]')[0];panes.text=''
            for i,txt in enumerate(['先确定真实内容、层级与共同语言，再组合页面。','从同一份参数和素材实现取用；具体框架由项目决定。','指示条连续移动，内容保持稳定；快速反向从当前位置接续。']):
                p=etree.SubElement(panes,'p',{'role':'tabpanel','id':prefix+'-panel-'+str(i),'aria-labelledby':prefix+'-tab-'+str(i)})
                if i:p.set('hidden','')
                p.text=txt
    if n==43:
        sk=el.xpath('.//*[@data-node="d-sk"]')[0]
        lines=sk.xpath('./div[@class="lines"]')[0]
        etree.SubElement(lines,'i',{'class':'ln shim s w80'})
        real=sk.xpath('./div[@class="real"]')[0];real.clear();real.set('class','real')
        avatar=etree.SubElement(real,'div',{'class':'real-avatar','aria-hidden':'true'});avatar.text='设'
        copy=etree.SubElement(real,'div',{'class':'real-copy'});title=etree.SubElement(copy,'b');title.text='内容已就位';body=etree.SubElement(copy,'p');body.text='保持内容位置稳定，加载完成后再显示正文。'
    if n==49:
        hint=el.xpath('.//*[@class="sa-hint"]')[0];hint.getparent().remove(hint);controls.append(hint)
    if n==64:
        box=el.xpath('.//*[@class="ip"]')[0];box.clear();box.set('class','ip')
        listbox=el.xpath('.//ul')[0];listbox.set('id',prefix+'-list');listbox.set('role','listbox');listbox.set('hidden','')
        inp=etree.SubElement(box,'input',{'id':prefix+'-input','aria-label':'搜索设计术语','role':'combobox','aria-autocomplete':'list','aria-controls':prefix+'-list','aria-expanded':'false','value':'de','autocomplete':'off'})
    if n==69: el.xpath('.//input')[0].set('aria-label','前后对比位置')
    for box in el.xpath('.//div'):
        if any(k in (box.get('class') or '').split() for k in ['d-scrolly','d-hdr','d-hide','d-prog','d-sa','d-inf','d-px','d-bar']):
            box.set('tabindex','0');box.set('aria-label',case['name']+'，在框内滚动')
    for b in el.xpath('.//button'): b.set('type','button')
    for b in controls.xpath('.//button'): b.set('type','button')
    if n==17:
        el.xpath('.//button[contains(@class,"js-prev")]')[0].set('aria-label','上一张')
        el.xpath('.//button[contains(@class,"js-next")]')[0].set('aria-label','下一张')
    if n==4:
        items=[{'label':''.join(a.xpath('.//*[@data-disclosure-trigger]')[0].itertext()).strip(),'content':etree.tostring(a.xpath('.//*[@class="acc-b pds-reveal-body"]/div')[0],encoding='unicode',method='html')[5:-6],'open':'open' in a.get('class','').split()} for a in el.xpath('.//*[@data-pds-disclosure]')]
        for child in list(el):el.remove(child)
        el.attrib.pop('data-pds-accordion',None)
        el.append(html.fromstring(accordion(items,ident=prefix+'-accordion')))
    if n==18:
        old=el.xpath('.//*[@data-node="d-tabs"]')[0]
        labels=[b.text for b in old.xpath('.//*[@data-pds-selection]/button')]
        texts=[''.join(p.itertext()) for p in old.xpath('.//*[@role="tabpanel"]')]
        new=html.fromstring(tabs([{'label':label,'value':str(i),'content':esc.escape(texts[i])} for i,label in enumerate(labels)],label='演示内容',ident=prefix+'-d-tabs'))
        new.set('class',new.get('class')+' d-tabs');new.set('data-node','d-tabs');el.replace(old,new)
    if n==52:
        for child in list(el):el.remove(child)
        el.append(html.fromstring(switch('通知开关',name='notifications',visible_label=False)))
    if n==62:
        old=el.xpath('.//*[@data-node="d-seg"]')[0]
        new=html.fromstring(segment([{'label':b.text,'value':str(i)} for i,b in enumerate(old.xpath('./button'))],label='时间范围',name='time-range',value='0'))
        new.set('class',new.get('class')+' d-seg');new.set('id',old.get('id'));new.set('data-node','d-seg');el.replace(old,new)
    # Metadata-specific copy must describe what the adopted material really does.
    return '<div class="pds-demo" data-material="'+case['id']+'">'+etree.tostring(el,encoding='unicode',method='html')+etree.tostring(controls,encoding='unicode',method='html')+('<p class="pds-demo-status" data-demo-status '+('data-reserved ' if n in [7,11,21,48,55,57,72] else '')+'role="status" aria-live="polite"></p></div>')

def experience_documents():
    lessons=json.loads((ROOT/'source/lessons.json').read_text())
    verification=json.loads((ROOT/'source/verification.json').read_text())
    rules=lessons['rules'];ids={r['id'] for r in rules}
    assert len(ids)==len(rules)
    baseline_count=sum(r['id'].startswith('G') for r in rules)
    conditional_count=sum(r['id'].startswith('C') for r in rules)
    notes=['# 前端经验：通用基线与按需规则', '', f"共 {baseline_count} 条通用基线、{conditional_count} 条按任务取用的规则。", '', '## 怎么读', '', '首次接入了解 G 类基线；日常先读项目 DESIGN.md，再用下面的触发表选择相关 C 类。已熟悉且未变的规则不重读。不要求逐条打勾、通读归档或添加专门报告。', '', '例：只修搜索框轮廓 → G03；修改分段选择器 → C02；修改共享详情 → C05；只改说明 → 自检清单的“文档”级。', '', '| 触发的对象或行为 | 调用 |', '| --- | --- |']
    for r in rules:
        anchor=re.sub(r'[^\w -]','',r['id']+' '+r['title']).lower().replace(' ','-')
        if r['id'].startswith('C'):notes.append('| '+r['when']+' | ['+r['id']+' '+r['title']+'](#'+anchor+') |')
    for prefix,title in [('G','通用基线'),('C','条件规则：涉及才读')]:
        notes += ['', '## '+title, '']
        for r in rules:
            if not r['id'].startswith(prefix):continue
            notes += ['### '+r['id']+' '+r['title'], '', '**适用：**'+r['when']+'。', '', r['rule'], '', '**最小检查：**'+r['check'], '']
            if r.get('locate'):notes += ['**排查入口：**'+r['locate'], '']
    notes += ['## 冲突如何处理', '', lessons['priority'], '', '| 容易混淆的要求 | 当前采用 | 理由 |', '| --- | --- | --- |']
    for c in lessons['conflicts']:notes.append('| '+c['title']+' | '+c['current']+' | '+c['reason']+' |')
    notes += ['']
    feedback=['# 人工反馈经验：原因、修法与复查','','这里保存用户纠错及已核对的实现原因；日常按对象和对应G/C规则查阅，不要求每次通读。','']
    for item in lessons.get('feedbackRecords',[]):
        feedback += ['## '+item['id']+' '+item['problem'],'','对象：'+item['cases']+'；对应规则：'+item['rule']+'。','','原因：'+item['cause']+'。','','修法：'+item['fix']+'。','','复查：'+item['check']+'。','']
    notes.extend(['', '人工反馈的具体原因、修法和复查见[人工反馈经验](人工反馈经验.md)，与上述G/C规则关联，不再建立另一套日常必读清单。'])
    checklist=['# 前端自检：按影响检查', '', verification['principle'], '', '## 日常只保留四步', '']
    checklist += ['- '+s for s in verification['routine']]
    checklist += ['', '## 选择检查范围', '', '| 范围 | 触发 | 必要检查 |', '| --- | --- | --- |']
    for level in verification['levels']:
        checklist.append('| '+level['name']+' | '+level['trigger']+' | '+level['checks']+' |')
    checklist += ['', '## 条件检查，不全选', '', '| 这次改了什么 | 只补对应检查 |', '| --- | --- |']
    for item in verification['conditional']:
        assert set(item['rules'])<=ids
        checklist.append('| '+item['when']+' | '+item['checks']+('（'+', '.join(item['rules'])+'）' if item['rules'] else '')+' |')
    checklist += ['', '## 证据与沉淀', '', verification['evidence'], '', verification['maintenance'], '']
    return {name:'\n'.join(lines)+'\n' for name, lines in (
        ('经验与纠错.md',notes), ('人工反馈经验.md',feedback), ('自检清单.md',checklist))}


def handbook_inline(text):
    # Only two inline constructs occur in this handbook. Never pass raw markup through.
    def render(match):
        if match[1] is not None:
            return '<code>'+match[1]+'</code>'
        target=local_url(esc.unescape(match[3]))
        return '<a href="'+esc.escape(target,quote=True)+'">'+match[2]+'</a>'
    return re.sub(r'`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)', render, esc.escape(text))


def catalog_entries(catalog):
    cases=[]
    for case in catalog['cases']:
        entry = {key: value for key, value in case.items() if key not in {'stageHTML', 'source'}}
        entry['implementation'] = case['implementation'].replace('source/', '').replace('按手册B3接入', '见材料采用中的手势与列表')
        entry['verification'] = case['verification'].get('required', [])
        cases.append(entry)
    return cases


def main(showcase=False):
    system=json.loads((ROOT/'source/system.json').read_text())
    catalog=json.loads((ROOT/'materials/catalog.json').read_text())
    for name, text in experience_documents().items():
        write(ROOT, ROOT/name, text)
    out=inside(ROOT, ROOT/'dist')
    out.mkdir(exist_ok=True)
    css=['/* Generated from source/system.json. */',':root{']
    for name,t in system['tokens'].items():
        value=t['value']
        value=re.sub(r'var\(--(?!pds-)([\w-]+)\)',r'var(--pds-\1)',value)
        css.append(f'  --pds-{name}:{value};')
    for name,v in system['motion'].items():
        unit='px' if name=='staggerOffset' else '' if name=='ease' else 'ms'
        css.append(f'  --pds-{token_name(name)}:{v}{unit};')
    css.append('}')
    write(ROOT, out/'tokens.css', '\n'.join(css)+'\n')
    cases = catalog_entries(catalog)
    portable = {c['id']:c['portable'] for c in cases}
    css_files, js_files = material_files(portable, portable)
    for name in sorted(set(CORE_FILES) | set(css_files) | set(js_files)):
        if name == 'tokens.css' or name.endswith('.json'):
            continue
        text = inside(ROOT, ROOT/'source'/name).read_text(encoding='utf-8')
        write(ROOT, out/name, text.replace('__PDS_RELEASE__', system['version']))
    dump(out/'catalog.json', {'version': system['version'], 'chapters': catalog['chapters'], 'cases': cases})
    dump(out/'system.json', system)
    dump(out/'portable.json', portable)
    dump(out/'release.json', {'version': system['version']})
    print('已构建双基准库', system['version'], len(cases), '项动效')
    if not showcase:
        return
    from lxml import html, etree
    write(ROOT, out/'effects.css', (ROOT/'materials/effects.css').read_text()+'\n'+(ROOT/'materials/harmony.css').read_text())
    dump(out/'fragments.json', {case['id']: stage(case) for case in catalog['cases']})
    dump(out/'portable-fragments.json', portable_examples())
    handbook=(ROOT/'手册.md').read_text()
    # Plain Markdown remains authoritative; rendered HTML adds current tokens and inventory.
    lines=[];inlist=False;incode=False
    for line in handbook.splitlines():
        if line.startswith('```'):
            lines.append('</code></pre>' if incode else '<pre><code>');incode=not incode;continue
        if incode:lines.append(esc.escape(line)+'\n');continue
        if inlist and not line.startswith('- '): lines.append('</ul>');inlist=False
        if line.startswith('#'):
            level=min(len(line)-len(line.lstrip('#')),4);lines.append(f'<h{level}>{esc.escape(line[level:].strip())}</h{level}>')
        elif line.startswith('- '):
            if not inlist:lines.append('<ul>');inlist=True
            lines.append('<li>'+handbook_inline(line[2:])+'</li>')
        elif line:lines.append('<p>'+handbook_inline(line)+'</p>')
    if inlist:lines.append('</ul>')
    tokenrows=''.join('<tr><td>'+esc.escape(k)+'</td><td>'+esc.escape(t['value'])+'</td><td>'+esc.escape(t['role'])+'</td></tr>' for k,t in system['tokens'].items())
    inventory=''.join('<tr><td>'+c['id']+'</td><td>'+esc.escape(c['name'])+'</td><td>'+c['layout']+'</td><td>'+c['adoption']+'</td></tr>' for c in catalog['cases'])
    # The handbook is a task entrance; full project references retain selected effect specimens.
    rendered=html.fragment_fromstring(''.join(lines),create_parent='div')
    intro=[];adopt=[];guidance=[];part=0
    for node in rendered:
        if node.tag=='h2':part+=1
        value=etree.tostring(node,encoding='unicode',method='html')
        (intro if part==0 else adopt if part==1 else guidance).append(value)
    site=json.loads((ROOT/'source/site-navigation.json').read_text())
    nav=site_header(site,prefix='../',current='设计手册')
    tasknav='<aside class="pds-page-toc"><p>本页内容</p><a href="#handbook-adopt">开始使用</a><a href="#foundations">基础材料</a><a href="#materials">选择动效</a><a href="#handbook-guidance">规则与维护</a></aside>'
    values = project_entries(ROOT/'design/project.json')['values']
    effective = {**system, 'tokens': {key: {**token, 'value': values[key]} for key, token in system['tokens'].items()}}
    foundationrows=foundation_examples(effective,materials=())
    categorylinks=''.join('<a href="../动效演示台-v1/index.html#'+ch['id']+'"><span>'+str(i).zfill(2)+'</span><strong>'+esc.escape(ch['title'])+'</strong><small>'+str(sum(c['chapter']==ch['id'] for c in catalog['cases']))+' 项</small></a>' for i,ch in enumerate(catalog['chapters'],1))
    inventory='<section id="materials" class="pds-page-section"><header class="pds-section-title"><h2>选择动效</h2><p>从用途进入73项真实效果。说明、体验与项目取用保持同源。</p></header><div class="pds-category-index">'+categorylinks+'</div></section>'
    params=disclosure('查看全部参数','<div class="pds-table-wrap"><table class="pds-table"><thead><tr><th>角色</th><th>值</th><th>用途</th></tr></thead><tbody>'+tokenrows+'</tbody></table></div>',ident='handbook-parameters')
    guide='<section id="handbook-guidance" class="pds-page-section"><header class="pds-section-title"><h2>规则与维护</h2><p>先复用已有材料。遇到问题，修回对应来源，再明确采用。</p></header>'+disclosure('设计原则与具体边界','<div class="pds-reading-copy">'+''.join(guidance)+'</div>',ident='handbook-guide-details')+params+'</section>'
    adoption='<section id="handbook-adopt" class="pds-page-section"><header class="pds-section-title"><h2>从这里开始</h2><p>先固定项目基准，再组合页面。</p></header><div class="pds-start-grid"><div class="pds-start-item"><h3>看材料，找感觉</h3><p>先看字体、颜色和控件的真实状态，再按用途选择需要的效果。</p><a href="#foundations">查看基础材料</a></div><div class="pds-start-item"><h3>把基准用进项目</h3><p>模型通过本地入口检索和采用；项目保留自己的选择与版本。</p><a href="../正式发布与使用.md">查看项目接入说明</a></div></div>'+disclosure('接入方式与材料取用','<div class="pds-reading-copy">'+''.join(adopt)+'</div>',ident='handbook-native-adopt')+'</section>'
    intro=page_intro('个人前端设计系统','把熟悉的颜色、控件与动效，组合成清楚、自然的页面。每次打磨都回到同一份设计语言。',eyebrow='手册 / 开始与取用',meta='当前版本 '+system['version']+' · 中性灰 · 持续打磨')
    footer='<footer class="pds-page-footer"><a href="经验与纠错.md">按问题查经验</a><a href="自检清单.md">自检清单</a><a href="手册.md">完整手册</a></footer>'
    page=ROOT/'index.html'
    write(ROOT, page, '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"><title>个人设计系统 · 手册</title><link rel="stylesheet" href="design/index.css"><body class="pds pds-page-root" data-pds-project="handbook">'+nav+'<main class="pds-page pds-reading pds-designed-page">'+intro+'<div class="pds-document-grid">'+tasknav+'<div class="pds-document-main">'+adoption+foundationrows+inventory+guide+footer+'</div></div></main><script type="module">import {mount} from "./design/index.js"; import "./dist/foundation-preview.js"; mount(document);</script></body></html>')
if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--showcase', action='store_true', help='另生成本地开发预览')
    main(parser.parse_args().showcase)
