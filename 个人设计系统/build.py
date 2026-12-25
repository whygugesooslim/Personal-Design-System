#!/usr/bin/env python3
"""Generate a versioned, framework-free release and human-readable handbook."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from pds_local import inside, local_url, write
from pds_review import channels, stamp, Markup
from project import CORE_FILES, control_geometry, material_files, project_entries
import argparse, json, re, html as esc
from pds_markup import checkbox, disclosure, icon, accordion, tabs, switch, segment, drawer, dialog, sheet, popover, tooltip, dropdown, press_menu, command_palette, toast, lightbox, fab, page_navigation, page_header, page_intro, site_header, studio_sidebar, studio_search, studio_action
from foundation_examples import (portable_examples, reference_media,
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

def experience_document(lessons, signals):
    """Generate the case guide from the same index consumed by brief and check."""
    rules = lessons['rules']
    lines = ['# 经验与纠错', '', '<!-- 由 source/lessons.json 生成 -->', '', lessons['priority'], '',
             '## 按影响复查', '', '| 范围 | 何时使用 | 查什么 |', '| --- | --- | --- |']
    for level in lessons['levels']:
        lines.append('| {name} | {trigger} | {checks} |'.format(**level))
    lines += ['', '## 按问题定位', '', '用 `brief` 加任务或编号定位。`check` 首次检查当前项目，之后按实际变化复查。`checkGeometry` 读取浏览器可见状态。警告不阻断交付，交互和主观判断按案例实测。', '',
              '| 触发条件 | 规则 | 相关反馈 |', '| --- | --- | --- |']
    for r in rules:
        title = r['id']+' '+r['title']
        anchor = re.sub(r'[^\w -]', '', title).lower().replace(' ', '-')
        examples = '、'.join(u['id'] for u in lessons['feedbackRecords'] if r['id'] in u['rule'].split(', '))
        lines.append(f"| {r['when']} | [{title}](#{anchor}) | {examples} |")
    for r in rules:
        lines += ['', '### '+r['id']+' '+r['title'], '', r['rule'], '', '**复查**　'+r['check']]
        if r.get('locate'):
            lines += ['', '**排查**　'+r['locate']]
        for u in lessons['feedbackRecords']:
            if u['rule'].split(', ')[0] != r['id']:
                continue
            method = ' · '.join(signals.get(u['id'], ['操作复核']))
            lines += ['', '#### {id} {problem}'.format(**u), '',
                      '{cause}。{fix}。'.format(**u), '', f"**{method}**　{u['check']}。"]
    lines += ['', '## 容易混淆的要求', '', '| 问题 | 取舍 | 理由 |', '| --- | --- | --- |']
    for item in lessons['conflicts']:
        lines.append('| {title} | {current} | {reason} |'.format(**item))
    return '\n'.join(lines)+'\n'



def handbook_inline(text):
    # Only two inline constructs occur in this handbook. Never pass raw markup through.
    def render(match):
        if match[1] is not None:
            return '<code>'+match[1]+'</code>'
        target=local_url(esc.unescape(match[3]))
        if target=='经验与纠错.md':target='#lessons'
        return '<a href="'+esc.escape(target,quote=True)+'">'+match[2]+'</a>'
    return re.sub(r'`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)', render, esc.escape(text))


def catalog_entries(catalog):
    cases=[]
    examples=portable_examples()
    for case in catalog['cases']:
        entry = {key: value for key, value in case.items() if key not in {'stageHTML', 'source'}}
        entry['implementation'] = case['implementation'].replace('source/', '').replace('按手册B3接入', '见材料采用中的手势与列表')
        entry['verification'] = case['verification'].get('required', [])
        if not any(material_files({case['id']:case['portable']}, [case['id']])):
            entry['builtin'] = True
        # Derive the recognisable root from the real factory, never maintain a selector table.
        doc = Markup()
        doc.feed(examples[case['id']].split('>',1)[0]+'>')
        root = doc.nodes[0]
        key = next((k for k in root.a if k.startswith('data-pds-')),None)
        if key:
            value = root.a[key] if key!='data-pds-accordion' else ''
            entry['marker'] = key + ('='+value if value else '')
        else:
            entry['marker'] = '.'+next(c for c in sorted(root.classes) if c.startswith('pds-'))
        cases.append(entry)
    if len({row['marker'] for row in cases})!=len(cases):
        raise ValueError('动效结构有重复标识，请核对取用工厂')
    return cases


def scope_css(css):
    """Scope our flat selectors at release time, preserving specificity and nested media rules."""
    root='.pds[data-pds-project]'
    inside=f':where({root},{root} *)'
    groups=('@media','@supports','@container','@layer','@scope','@starting-style','@document')
    def qualify(selector):
        # Keep html preference flags outside the component tree. Only a full-page project owns the page scrollbar.
        if selector.startswith('html:has(>body.pds)'):
            return selector.replace('body.pds','body'+root,1)
        if selector.startswith('html[data-pds-scroll'):
            return 'html:where(:has(>body'+root+'))'+selector[4:]
        flag=re.match(r'html\[[^\]]+\]\s+',selector)
        i=flag.end() if flag else 0
        tag=re.match(r'[\w*-]+',selector[i:])
        if tag: i+=tag.end()
        return selector[:i]+inside+selector[i:]
    def rewrite_head(raw):
        lead=re.match(r'(?:\s|/\*[\s\S]*?\*/)*',raw)[0]
        head=raw[len(lead):]
        clean=re.sub(r'/\*[\s\S]*?\*/','',head).strip()
        if not clean or clean.startswith('@'):
            return raw, ('group' if clean.lower().startswith(groups) else 'raw')
        # Split at top-level commas only. :is(), :has(), comments and strings can contain commas.
        parts=[]; depth=start=0
        for token in re.finditer(r'''/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[][(),]''',head):
            char=token[0]
            if char in '([': depth+=1
            elif char in ')]': depth-=1
            elif char==',' and not depth:
                parts.append(head[start:token.start()]); start=token.end()
        parts.append(head[start:])
        scoped=[]
        for part in parts:
            sub=re.match(r'(?:\s|/\*[\s\S]*?\*/)*',part)[0]
            scoped.append(sub+qualify(part[len(sub):].strip()))
        return lead+','.join(scoped), 'decl'
    out=[]; buf=[]; stack=[]; i=0; n=len(css)
    while i<n:
        if css.startswith('/*',i):
            end=css.find('*/',i+2)
            end=n if end<0 else end+2
            (buf if not stack or stack[-1]=='group' else out).append(css[i:end])
            i=end
            continue
        ch=css[i]
        if ch in '"\'':
            j=i+1
            while j<n:
                if css[j]=='\\': j+=2; continue
                if css[j]==ch: j+=1; break
                j+=1
            (buf if not stack or stack[-1]=='group' else out).append(css[i:j])
            i=j
            continue
        if not stack or stack[-1]=='group':
            if ch=='{':
                text,mode=rewrite_head(''.join(buf))
                out.append(text+'{'); buf.clear(); stack.append(mode)
            elif ch=='}':
                if buf: out.append(''.join(buf)); buf.clear()
                out.append('}')
                if stack: stack.pop()
            elif ch==';':
                buf.append(';'); out.append(''.join(buf)); buf.clear()
            else:
                buf.append(ch)
        else:
            out.append(ch)
            if ch=='{': stack.append('raw')
            elif ch=='}': stack.pop()
        i+=1
    if buf: out.append(''.join(buf))
    return ''.join(out)


def release_files():
    """Render the portable files in memory, also used to detect stale sources on entry."""
    system = json.loads((ROOT/'source/system.json').read_text(encoding='utf-8'))
    for name, value in control_geometry(system, system['tokens']['button-height']['value']).items():
        system['tokens'][name]['value'] = value
    catalog = json.loads((ROOT/'materials/catalog.json').read_text(encoding='utf-8'))
    lessons = json.loads((ROOT/'source/lessons.json').read_text(encoding='utf-8'))
    system['rules'] = [{k: rule[k] for k in ('id','terms','rule','check')} for rule in lessons['rules']]
    signals = channels(ROOT)
    system['feedback'] = {u['id']: {**{k:u[k] for k in ('rule','targets','problem','fix','check')},
                                    'via':signals.get(u['id'],[])} for u in lessons['feedbackRecords']}
    files = {ROOT/'经验与纠错.md': experience_document(lessons, signals)}
    out = inside(ROOT, ROOT/'dist')
    css = ['/* Generated from source/system.json. */', ':where(.pds[data-pds-project]){']
    for name, token in system['tokens'].items():
        value = re.sub(r'var\(--(?!pds-)([\w-]+)\)',r'var(--pds-\1)',token['value'])
        css.append(f'  --pds-{name}:{value};')
    for name,v in system['motion'].items():
        unit='px' if name=='staggerOffset' else '' if name=='ease' else 'ms'
        css.append(f'  --pds-{token_name(name)}:{v}{unit};')
    files[out/'tokens.css'] = '\n'.join(css+['}'])+'\n'
    cases = catalog_entries(catalog)
    samples = json.loads((ROOT/'source/site-navigation.json').read_text(encoding='utf-8'))['samples']
    profiles = {name:{'terms':[name,row['title'],*row.get('queries',[])],'priority':row['priority']}
                for name,row in samples.items()}
    portable = {c['id']:c['portable'] for c in cases}
    css_files, js_files = material_files(portable, portable)
    for name in sorted(set(CORE_FILES) | set(css_files) | set(js_files)):
        if name == 'tokens.css' or name.endswith('.json'):
            continue
        text = inside(ROOT, ROOT/'source'/name).read_text(encoding='utf-8')
        if name.endswith('.css'):
            text = scope_css(text)
        files[out/name] = text.replace('__PDS_RELEASE__', system['version'])
    system['fingerprints'] = {p.name:stamp(text) for p,text in files.items() if p.parent == out}
    for name, data in [('catalog', {'version':system['version'], 'chapters':catalog['chapters'], 'cases':cases, 'profiles':profiles}),
                       ('system',system), ('portable',portable), ('release',{'version':system['version']})]:
        files[out/(name+'.json')] = json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    return files


def stale_files():
    return [str(path.relative_to(ROOT)) for path, text in release_files().items()
            if not inside(ROOT, path).is_file() or path.read_text(encoding='utf-8') != text]


def main(showcase=False):
    out = inside(ROOT, ROOT/'dist')
    out.mkdir(exist_ok=True)
    for path, text in release_files().items():
        write(ROOT, path, text)
    system = json.loads((out/'system.json').read_text(encoding='utf-8'))
    catalog = json.loads((ROOT/'materials/catalog.json').read_text(encoding='utf-8'))
    print('已构建双基准库', system['version'], len(catalog['cases']), '项动效')
    if not showcase:
        return
    write(ROOT, out/'effects.css', (ROOT/'materials/effects.css').read_text(encoding='utf-8')+'\n'+(ROOT/'materials/harmony.css').read_text(encoding='utf-8'))
    dump(out/'fragments.json', {case['id']: stage(case) for case in catalog['cases']})
    dump(out/'portable-fragments.json', portable_examples())
    write(ROOT, ROOT/'index.html', handbook_page())


def handbook_cases(system):
    """Use the Markdown guide's source, with per-case anchors and local material links."""
    lessons = json.loads((ROOT/'source/lessons.json').read_text(encoding='utf-8'))
    rules = {r['id']:r['title'] for r in lessons['rules']}
    rows, articles = [], []
    for item in reversed(lessons['feedbackRecords']):
        ident, title = item['id'], esc.escape(item['problem'])
        group = ' · '.join(k+' '+esc.escape(rules[k]) for k in item['rule'].split(', '))
        rows.append(f'<a href="#{ident}"><code>{ident}</code><span class="pds-title"><span>{title}</span></span></a>')
        details = ''.join(f'<div><dt>{label}</dt><dd>{esc.escape(item[k])}</dd></div>'
                          for k,label in [('cause','原因'),('fix','改法'),('check','复查')])
        targets = []
        for key in item['targets']:
            anchor = ('reference-material-' if key.startswith('effect-') else 'foundation-')+key
            targets.append(f'<a href="../动效演示台-v1/design/reference.html#{anchor}"><code>{key}</code>{icon("external")}</a>')
        via = '静态检查 · 浏览器复查' if 'checkGeometry' in system['feedback'][ident]['via'] else '静态检查'
        articles.append(f'''<article id="{ident}" data-find="{ident}　{title}" data-group="经验与纠错" hidden>
          <p class="guide-case-meta"><code>{ident}</code><span>{group}</span></p>
          <h2 tabindex="0" class="pds-title" data-pds-title-row><span>{title}</span></h2>
          <dl>{details}</dl>
          <footer><span>涉及材料</span>{"".join(targets)}<small>{via}</small></footer>
        </article>''')
    index=f'''<nav id="lesson-list" class="studio-group" hidden aria-label="纠错案例">
        <h2>经验与纠错<small>{len(rows)} 项</small></h2>{"".join(rows)}</nav>'''
    body=f'''<section data-studio-view id="lessons" class="guide-article guide-cases" hidden data-pds-title-list>
      <h1>经验与纠错</h1>{"".join(articles)}</section>'''
    return index,body


def handbook_page():
    system = json.loads((ROOT/'dist/system.json').read_text(encoding='utf-8'))
    catalog = json.loads((ROOT/'dist/catalog.json').read_text(encoding='utf-8'))
    handbook = (ROOT/'手册.md').read_text(encoding='utf-8')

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
    # The Markdown chapters supply the full text; the overview only routes to them.
    site=json.loads((ROOT/'source/site-navigation.json').read_text(encoding='utf-8'))
    nav=site_header(site,prefix='../',current='设计手册',
                    search=studio_search('搜索手册','搜索原则、组件或参数，如「圆角」'))
    chapters=[
        ('handbook-adopt','接入项目','code'),('handbook-guidance','页面布局','window'),
        ('guide-visual','文字与配色','type'),('guide-motion','交互动效','motion'),
        ('guide-details','细节检查','list')]
    content=''.join(lines).split('<h2>')[1:]
    if len(chapters)!=len(content):raise ValueError("手册目录与章节数量不符")
    chapter_text={key:part.partition('</h2>') for (key,*_),part in zip(chapters,content)}
    counts=[len(system['foundations']),len(catalog['cases']),len(system['tokens'])]
    resources=[('foundations','基础材料','layers',counts[0]),('materials','动效索引','motion',counts[1]),
               ('handbook-parameters','参数速查','sliders',counts[2])]
    case_index, cases = handbook_cases(system)
    rail=studio_sidebar('handbook','手册目录',[
        ('',[('overview','手册概览','book',None),(*chapters[0],None)]),
        ('设计原则',[(*entry,None) for entry in chapters[1:]]),('材料与参数',resources)],
        extra=case_index,footer=f'<a href="#lessons">{icon("list")}经验与纠错{icon("arrow")}</a>'
        f'<a href="#overview" hidden>{icon("book")}返回手册{icon("arrow")}</a>')
    cover='<img class="guide-cover-art" src="source/handbook-cover.jpg" alt="" width="2002" height="786" fetchpriority="high">'
    version=system['version']
    diagrams=[
        '<div class="guide-wire"><i></i><i></i><i></i><i></i></div>',
        '<div class="guide-type">Aa<span>字</span></div><div class="guide-colors"><i></i><i></i><i></i><i></i></div>',
        '<svg class="guide-curve" viewBox="0 0 180 84" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path opacity=".34" stroke-dasharray="3 4" d="M16 12v58h149M16 70l39-54M165 15H55"/><path d="M16 70C55 16 55 15 165 15" stroke-width="2.4"/><circle cx="55" cy="16" r="3"/><circle cx="16" cy="70" r="4.5" fill="currentColor"/><circle cx="165" cy="15" r="4.5" fill="currentColor"/></svg>',
        '<div class="guide-corner"><b></b><i></i><span></span></div>']
    keys=['侧栏、行宽与信息层级','字号、色彩与连续圆角','切换、反馈与减少动效','焦点、边界与异常状态']
    tiles=''.join(f'<a href="#{ident}"><div class="guide-sketch">{graphic}</div>'
                  f'<h3>{title}{icon("arrow")}</h3><p>{subtitle}</p></a>'
                  for (ident,title,_),graphic,subtitle in zip(chapters[1:],diagrams,keys))
    shortcuts=''.join(f'<a href="#{loc}">{icon(symbol)}<strong>{title}</strong><small>{count} 项</small>{icon("arrow")}</a>'
                       for loc,title,symbol,count in resources)
    home=f'''<section id="overview" data-studio-view>
      <div class="guide-cover">{cover}<div class="guide-cover-content">
       <div class="guide-edition">个人设计系统 <i></i> <span>v{version}</span></div>
       <h1>设计手册</h1>
       <p>查阅布局、配色与交互规则，<br>为新项目选取合适的组件和动效。</p>
       <div class="studio-actions"><a class="pds-button pds-button--primary" href="#handbook-adopt">接入项目{icon("arrow")}</a>
       {studio_action("浏览整页样板","../动效演示台-v1/comparison.html","guide-showcase","external")}</div>
      </div></div>
      <header class="studio-section-head"><h2>设计原则</h2></header><div class="guide-tiles">{tiles}</div>
      <header class="studio-section-head"><h2>材料与参数</h2>{studio_action("查看项目基准","design/reference.html","guide-reference")}</header>
      <div class="guide-shortcuts">{shortcuts}</div></section>'''
    command='python3 -B .agents/skills/personal-frontend/scripts/pds.py brief "工单列表与批量选择"'
    scenes=[('design/reference.html','项目基准'),('../动效演示台-v1/comparison.html','整页样板'),
            ('design/reference.html#foundation-semantic-tokens','主题与排版'),('../动效演示台-v1/index.html','动效库'),('#lessons','经验与纠错')]
    articles=[]
    for i,((ident,name,symbol),(url,link_label)) in enumerate(zip(chapters,scenes)):
        title,_,text=chapter_text[ident]
        more=''
        if i==0:
            more=f'''<div class="guide-command" id="handbook-native-adopt">
            <div class="studio-bar"><h3>在库根目录检索材料</h3><div class="studio-actions"><div data-pds-copy-group>
             <button class="pds-button" data-studio-copy="guide-brief" data-pds-copy>{icon('copy')}复制命令</button>
            </div></div></div><pre id="guide-brief">{esc.escape(command)}</pre></div>'''
        if i==1:text='<div id="handbook-guide-details">'+text+'</div>'
        next_id,next_label,*_=chapters[i+1] if i+1<len(chapters) else resources[0]
        articles.append(f'''<article data-studio-view hidden id="{ident}" class="guide-article">
          <header class="studio-bar"><div class="studio-heading"><h1>{title}</h1></div>
           {studio_action(link_label,url,ident+"-related","external")}</header>
          <div class="guide-text">{text}{more}</div>
          <div class="guide-continue">{studio_action(next_label,"#"+next_id,ident+"-next")}</div></article>''')
    basics=''.join(f'''<a id="foundation-{f["id"]}" href="design/reference.html#foundation-{f["id"]}"
        data-find="{esc.escape(f['name'])}" data-keywords="{esc.escape(' '.join(f['intents']))}" data-group="基础材料">
        <span>{i:02}</span><strong>{esc.escape(f['name'])}</strong>{icon("external")}</a>''' for i,f in enumerate(system['foundations'],1))
    categories=''.join(f'''<a href="../动效演示台-v1/index.html#{ch["id"]}" data-find="{esc.escape(ch['title'])}" data-group="动效分类">
        <span>{i:02}</span><strong>{esc.escape(ch['title'])}</strong>
        <small>{sum(c['chapter']==ch['id'] for c in catalog['cases'])} 项</small>{icon("external")}</a>''' for i,ch in enumerate(catalog['chapters'],1))
    params=''.join(f'''<tr data-find="{esc.escape(key)}" data-group="参数" id="token-{key}"><td><code>{esc.escape(key)}</code></td>
        <td><code data-pds-token-value="{key}">{esc.escape(token["value"])}</code></td><td>{esc.escape(token["role"])}</td></tr>'''
        for key,token in system['tokens'].items())
    table='<div class="pds-table-wrap"><table class="pds-table"><thead><tr><th>参数</th><th>当前值</th><th>用途</th></tr></thead><tbody>'+params+'</tbody></table></div>'
    indexes=''.join(f'''<section data-studio-view hidden id="{ident}"><header class="studio-bar">
      <div class="studio-heading"><h1>{name}</h1><span>{count} 项</span></div></header>{items}</section>'''
      for (ident,name,_,count),items in zip(resources,[f'<div class="studio-inventory">{basics}</div>',f'<div class="studio-inventory">{categories}</div>',table]))
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
      <title>设计手册 · 个人设计系统</title><link rel="stylesheet" href="design/index.css?v={version}">
      <link rel="stylesheet" href="dist/foundation-preview.css?v={version}"></head>
      <body class="pds pds-studio" data-pds-project="handbook">{nav}<div class="studio-shell">{rail}
      <main class="studio-main pds-scroll-region" tabindex="-1">{home}{"".join(articles)}{indexes}{cases}</main></div>
      <script type="module">import {{mount}} from "./design/index.js?v={version}"; import "./dist/foundation-preview.js?v={version}"; mount(document);</script></body></html>'''



if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--showcase', action='store_true', help='另生成本地开发预览')
    main(parser.parse_args().showcase)
