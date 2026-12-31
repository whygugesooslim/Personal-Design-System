#!/usr/bin/env python3
"""Generate a versioned, framework-free release and human-readable handbook."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from pds_local import inside, local_url, marked, write
from pds_review import channels, stamp, Markup
from project import (RUNTIME_IMPORT, RUNTIME_EXPORT, CORE_FILES, PREVIEW_FILES, TOOLS, control_geometry,
                     material_files, effect_names, implementation_revision, license_text)
import argparse, json, re, html as esc
from pds_markup import checkbox, disclosure, icon, accordion, tabs, switch, segment, drawer, dialog, sheet, popover, tooltip, dropdown, press_menu, command_palette, toast, lightbox, fab, page_navigation, page_header, page_intro
from foundation_examples import (site_header, site_favicon, studio_sidebar, studio_search, studio_action,
                                 portable_examples, variant_examples, reference_media,
                                 gesture_examples, scroll_examples, material_examples, feedback_examples, sequence_examples)

ROOT = Path(__file__).resolve().parent
def dump(path, data):
    write(ROOT, path, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
def token_name(name):
    return re.sub(r'([a-z])([A-Z])', r'\1-\2', name).lower()
def stage(case):
    # These previews write a live status after an action. Keep their rows stable.
    live=case['number'] in {2,7,8,11,21,51,55,56,57,69,70,72}
    reserved=' data-reserved' if live else ''
    return (f'<div class="pds-demo" data-material="{case["id"]}">'+stage_content(case)+
            f'<p class="pds-demo-status" data-demo-status{reserved} role="status" aria-live="polite"></p></div>')


def stage_content(case):
    from lxml import html, etree
    demo_prefix='pds-'+case['id']+'-'
    if case['number'] in [12,13,15,36,37,38,39,42,44,46,47,73]:
        node=html.fromstring(sequence_examples(demo=True,prefix=demo_prefix)[case['id']])
        if 'data-pds-sequence' in node.attrib:
            for frame in node.xpath('./*[@class="pds-sequence"]'):frame.classes.add('stage')
            for controls in node.xpath('./*[@class="pds-sequence-controls"]'):controls.set('class','pds-demo-controls')
        else:
            # A composite example includes its view switch and panels in a single stage.
            node.classes.add('stage')
        return etree.tostring(node,encoding='unicode',method='html')
    if case['number'] in [41,43,48,54,58,59,60,63,64,65,66,67]:
        markup=feedback_examples(demo=True,prefix=demo_prefix)[case['id']]
        node=html.fromstring(markup)
        for controls in node.xpath('.//*[@class="pds-feedback-controls"]'):controls.set('class','pds-demo-controls')
        return etree.tostring(node,encoding='unicode',method='html')
    if case['number'] in list(range(22,36))+[40,50,68]:
        markup=material_examples(demo=True,prefix=demo_prefix)[case['id']]
        node=html.fromstring(markup)
        # Preserve the original compact example controls, without changing business buttons.
        for button in node.xpath('.//*[@data-material-toggle and not(@data-material-target)]'):button.set('class',button.get('class','')+' btn')
        for controls in node.xpath('.//*[@class="pds-material-controls"]'):controls.set('class','pds-demo-controls')
        if case['number']==35:
            surface=node.xpath('.//*[contains(concat(" ",@class," ")," pds-material ")]')[0];surface.set('class',surface.get('class')+' stage')
        return etree.tostring(node,encoding='unicode',method='html')
    if case['number'] in [14,16,17,19,20,45,49,61,71,72]:
        markup=scroll_examples(demo=True,prefix=demo_prefix)[case['id']]
        node=html.fromstring(markup)
        for button in node.xpath('.//button'):button.set('class',button.get('class','')+' btn')
        markup=etree.tostring(node,encoding='unicode',method='html')
        hint='<div class="pds-demo-controls"><span data-scroll-hint>↕ 滚动试试</span></div>' if case['number']==49 else ''
        return '<div class="stage">'+markup+'</div>'+hint
    if case['number'] in [51,55,56,57,69,70]:
        markup=gesture_examples(demo=True,prefix=demo_prefix)[case['id']]
        return '<div class="stage pds-gesture-preview">'+markup+'</div>'
    if case['number'] in [5,6,7,8,9,10,11,21]:
        n=case['number'];ident='pds-'+case['id']+'-business'
        source=html.fromstring(case['stageHTML'])
        background=''.join(etree.tostring(el,encoding='unicode',method='html') for el in source.xpath('.//*[@class="page"]'))
        actions=[{'label':v,'value':str(i)} for i,v in enumerate({8:['重命名','复制链接','移动到…','删除'],11:['保存图片','复制链接','举报'],21:['分享','收藏','编辑']}.get(n,[]))]
        if n in (5,8):
            trigger=(popover('从触发点长出来','<p>与按钮相邻，从同一个触发点连续展开。</p>',trigger='点我弹出',ident=ident,local=True,trusted_html=True)
                     if n==5 else dropdown('资料操作',actions,ident=ident,local=True))
            trigger+=''.join(variant_examples(case).values())
            markup=('<div class="pds-anchor-preview"><div class="stage">'+background+'</div>'+
                    '<div class="pds-demo-controls">'+trigger+'</div></div>')
        elif n==6:markup='<div class="stage pds-anchor-preview pds-anchor-preview--tooltip">'+tooltip('悬停看提示','复制链接',ident=ident+'-1',local=True)+tooltip('延迟 280ms','再等一下就出来',ident=ident+'-2',local=True)+'</div>'
        elif n==7:markup=command_palette('搜索命令',[{'value':'new','label':'新建文件','shortcut':'↵'},{'value':'theme','label':'切换主题','shortcut':'⌘T'},{'value':'export','label':'导出','shortcut':'⌘E'}],trigger='⌘K 呼出',ident=ident,local=True)
        elif n==9:markup=toast('已保存到「我的收藏」',trigger='触发提示',ident=ident,local=True)
        elif n==10:markup=lightbox('图片预览',reference_media(),ident=ident,local=True)
        elif n==11:markup='<div class="stage pds-anchor-preview pds-anchor-preview--press">'+press_menu('长按或 Shift+F10 打开操作菜单',actions,content='<span class="pds-press-sample" aria-hidden="true"></span>',ident=ident,local=True,trusted_html=True)+'<span class="pds-press-hint">按住 0.55 秒</span></div>'
        else:markup=fab('展开快捷操作',actions,ident=ident,local=True)
        if n in [7,9] and background:
            fragment=html.fromstring(markup);viewport=fragment.xpath('.//*[contains(concat(" ",@class," ")," '+('pds-overlay-viewport' if n==7 else 'pds-toast-viewport')+' ")]')[0];viewport.insert(0,html.fromstring(background));markup=etree.tostring(fragment,encoding='unicode',method='html')
        return markup
    if case['number'] in [1,2,3]:
        source=html.fromstring(case['stageHTML']);n=case['number'];ident='pds-'+case['id']+'-overlay'
        background=''.join(etree.tostring(el,encoding='unicode',method='html') for el in source.xpath('.//*[@class="page"]/*'))
        if n==1:markup=drawer('筛选条件',checkbox('仅显示收藏',name='favorites',checked=True,extra_class='demo-choice'),trigger='打开抽屉',close_label='完成筛选',ident=ident,background=background,local=True,trusted_html=True)
        elif n==2:markup=dialog('确认删除？',''.join(etree.tostring(el,encoding='unicode',method='html') for el in source.xpath('.//*[@class="card"]/*[self::i]')),ident=ident,background=background,trigger='打开对话框',confirm_label='删除',action='demo-delete',danger=True,local=True,trusted_html=True)
        else:markup=sheet('分享到',checkbox('附带项目说明',name='include-description',checked=True,extra_class='demo-choice'),trigger='拉起面板',close_label='完成分享',ident=ident,background=background,local=True,trusted_html=True)
        el=html.fromstring(markup);el.set('data-node',{1:'d-drawer',2:'d-modal',3:'d-sheet'}[n]);viewport=el.xpath('./div[@class="pds-overlay-viewport"]')[0];viewport.set('class','pds-overlay-viewport stage')
        for button in el.xpath('.//button'):button.set('class',button.get('class')+' btn')
        return etree.tostring(el,encoding='unicode',method='html')
    # Only these five retain text from the original specimen. Use the actual controls.
    source=html.fromstring(case['stageHTML'])
    prefix='pds-'+case['id']
    n=case['number']
    if n==4:
        items=[]
        for section in source.xpath('./div'):
            body=section.xpath('./div[@class="acc-b"]/div')[0]
            items.append(dict(label=section.find('button').text.strip(),
                              content=''.join(etree.tostring(child,encoding='unicode',method='html') for child in body),
                              open='open' in section.get('class','').split()))
        content=accordion(items,ident=prefix+'-accordion',trusted_html=True)
    elif n==18:
        texts=['先确定真实内容、层级与共同语言，再组合页面。','从同一份参数和素材实现取用；具体框架由项目决定。',
               '指示条连续移动，内容保持稳定；快速反向从当前位置接续。']
        items=[dict(label=b.text,value=str(i),content=texts[i]) for i,b in enumerate(source.iter('button'))]
        node=html.fromstring(tabs(items,label='演示内容',ident=prefix+'-d-tabs'))
        node.set('class',node.get('class')+' d-tabs')
        node.set('data-node','d-tabs')
        content=etree.tostring(node,encoding='unicode',method='html')
    elif n==52:
        content=switch('通知开关',name='notifications',visible_label=False)
    elif n==53:
        content=('<div class="d-cb" data-shared-checkbox="remember-device">'+
                 checkbox('记住这台设备',name='remember-device',checked=True)+'</div>')
    elif n==62:
        items=[dict(label=b.text,value=str(i)) for i,b in enumerate(source.iter('button'))]
        node=html.fromstring(segment(items,label='时间范围',name='time-range',value='0'))
        node.set('class',node.get('class')+' d-seg')
        node.set('id',prefix+'-d-seg')
        node.set('data-node','d-seg')
        content=etree.tostring(node,encoding='unicode',method='html')
    else:
        raise ValueError(f'动效 {n} 缺少演示工厂')
    return f'<div class="{source.get("class")}" id="{prefix}-stage">{content}</div>'


def channel_labels(via):
    labels = {'check':'静态线索', 'checkGeometry':'页面测量', 'manual':'人工复查'}
    return ' · '.join(labels[key] for key in via)


def experience_document(lessons, feedback):
    """Generate the case guide from the same index consumed by brief and check."""
    rules = lessons['rules']
    lines = ['# 经验与纠错', '', '<!-- 由 source/lessons.json 生成 -->', '', lessons['priority'], '',
             '## 按影响复查', '', '| 范围 | 何时使用 | 查什么 |', '| --- | --- | --- |']
    for level in lessons['levels']:
        lines.append('| {name} | {trigger} | {checks} |'.format(**level))
    lines += ['', '## 按问题定位', '', '用 `brief` 查任务、通用规则（如 G03）、场景规则（如 C02）或案例（如 U12）。返回的 `checks` 列出复查方式。`check` 查静态线索，`PersonalDesign.checkGeometry()` 测当前可见状态，`manual` 需人工复查。实测时触发相应操作，画面取舍由任务决定。', '',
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
            via = channel_labels(feedback[u['id']]['via'])
            lines += ['', '#### {id} {problem}'.format(**u), '', via, '',
                      '**原因**　{cause}。'.format(**u), '', '**修法**　{fix}。'.format(**u),
                      '', f"**复查**　{u['check']}。"]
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
    examples=portable_examples(catalog['cases'])
    for case in catalog['cases']:
        entry = {key: value for key, value in case.items() if key not in {'stageHTML', 'source'}}
        entry['implementation'] = case['implementation'].replace('source/', '')
        entry['names'] = effect_names(case['portable'])
        entry['intents'] = list(dict.fromkeys(case['intents']+case.get('direct',[])))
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
    """Qualify selector lists, leaving declarations, keyframes and at-rule preludes alone."""
    try:
        import tinycss2 as parser
    except ImportError as exc:
        raise ValueError('重建 CSS 需要 tinycss2，请运行 python3 -m pip install -r 工具/requirements-dev.txt。') from exc

    root = '.pds[data-pds-project]'
    scope = parser.parse_component_value_list(f':where({root},{root} *)')
    page = parser.parse_component_value_list(f':where(:has(>body{root}))')
    groups = {'media','supports','container','layer','scope','starting-style','document'}

    def qualify(tokens):
        # Keep page preferences on html. Only a project mounted on body owns the page scrollbar.
        i = next((i for i,t in enumerate(tokens) if t.type not in ('whitespace','comment')), None)
        if i is None:
            raise ValueError('CSS 存在空选择器。')
        if tokens[i].type == 'ident' and tokens[i].lower_value == 'html':
            if parser.serialize(tokens[i:i+3]) == 'html:has(>body.pds)':
                tokens[i+2].arguments = parser.parse_component_value_list('>body'+root)
                return tokens
            if i+1 < len(tokens) and tokens[i+1].type == '[] block' and tokens[i+1].serialize().startswith('[data-pds-scroll'):
                return tokens[:i+1] + page + tokens[i+1:]
            # Attribute and :not(...) flags precede the first descendant selector.
            space = next((j for j in range(i+1,len(tokens)) if tokens[j].type == 'whitespace'), None)
            if space is not None:
                i = next((j for j in range(space,len(tokens)) if tokens[j].type not in ('whitespace','comment')
                          and tokens[j] != '>'), i)
        # A type or universal selector must precede pseudo-classes in its compound.
        if tokens[i] == '|':
            i += 1
        elif i+1 < len(tokens) and tokens[i+1] == '|':
            i += 2
        if i == len(tokens):
            raise ValueError('CSS 命名空间后缺少选择器。')
        if tokens[i].type == 'ident' or tokens[i] == '*':
            i += 1
        return tokens[:i] + scope + tokens[i:]

    def walk(rules):
        for rule in rules:
            if rule.type == 'error':
                raise ValueError(f'CSS 第 {rule.source_line} 行第 {rule.source_column} 列：{rule.message}')
            if rule.type == 'at-rule' and rule.lower_at_keyword in groups and rule.content is not None:
                rule.content = walk(parser.parse_blocks_contents(rule.content))
            if rule.type == 'qualified-rule':
                # Functions and attribute blocks are already single tokens, including any commas.
                head, start, result = rule.prelude, 0, []
                for i, token in enumerate(head):
                    if token == ',':
                        result.extend(qualify(head[start:i]))
                        result.append(token)
                        start = i+1
                rule.prelude = result + qualify(head[start:])
        return rules

    return parser.serialize(walk(parser.parse_stylesheet(css)))


def release_assets(portable):
    css, js = material_files(portable)
    return sorted({*CORE_FILES, *PREVIEW_FILES, *css, *js, 'catalog.json'}), js


def source_stamp(files):
    """The source checkout also tracks documentation, tools and previews."""
    base = ROOT.parent
    inputs = {ROOT/name for name in ('build.py','export.py',*TOOLS,'templates/DESIGN.md','templates/project.json',
              'materials/catalog.json','source/lessons.json','source/system.json','source/site-navigation.json',
              'source/stage-preview.css')}
    inputs.update(ROOT/'source'/p.name for p in files
                  if p.parent == ROOT/'dist' and p.name != 'tokens.css' and p.suffix != '.json')
    inputs.update(p for p in inside(ROOT, ROOT/'examples').iterdir() if p.suffix in ('.py','.js'))
    inputs.update(base/host/'skills/personal-frontend/scripts/pds.py' for host in ('.agents','.workbuddy'))
    inputs.add(base/'LICENSE')
    content = {p.relative_to(base).as_posix():inside(base,p).read_text(encoding='utf-8') for p in inputs}
    guide = inside(base, base/'AGENTS.md').read_text(encoding='utf-8')
    # Both the short creation prompt and the installed rules can change independently.
    content['AGENTS.md'] = marked(guide,'rules')[1].strip()
    content.update((p.relative_to(base).as_posix(), text) for p,text in files.items())
    return stamp(content)+'\n'


def query_snapshot():
    """Validate the existing build without importing development dependencies or rebuilding."""
    out = ROOT/'dist'
    path = out/'portable.json'
    try:
        files = {path:inside(ROOT,path).read_text(encoding='utf-8')}
        names, _ = release_assets(json.loads(files[path]))
        for path in [ROOT/'经验与纠错.md', *(out/name for name in names)]:
            if path not in files:
                files[path] = inside(ROOT,path).read_text(encoding='utf-8')
        path = out/'source.stamp'
        if inside(ROOT,path).read_text(encoding='utf-8') == source_stamp(files):
            return files, []
    except OSError as exc:
        path = Path(exc.filename)
    except (ValueError, TypeError, KeyError, AttributeError):
        pass
    return {}, [path.relative_to(ROOT if path.is_relative_to(ROOT) else ROOT.parent).as_posix()]


def release_files():
    """Compile assets and indexes only during an explicit rebuild."""
    from pds_knowledge import validate

    system = json.loads((ROOT/'source/system.json').read_text(encoding='utf-8'))
    for item in system['foundations']:
        for control in item.get('controls',[]):
            control['terms'] = list(dict.fromkeys(control['terms']+control.get('aliases',[])))
        terms = [word for control in item.get('controls',[]) for word in control['terms']]
        if terms:
            item['intents'] = list(dict.fromkeys(terms + item['intents']))
    for name, value in control_geometry(system, system['tokens']['button-height']['value']).items():
        system['tokens'][name]['value'] = value
    catalog = json.loads((ROOT/'materials/catalog.json').read_text(encoding='utf-8'))
    samples = json.loads((ROOT/'source/site-navigation.json').read_text(encoding='utf-8'))['samples']
    covers = {name: f"整页样板/{page.get('folder','03_动效素材库')}/{page.get('cover','桌面.jpg')}"
              for name,page in samples.items()}
    lessons = json.loads((ROOT/'source/lessons.json').read_text(encoding='utf-8'))
    system['rules'] = [{k: rule[k] for k in ('id','title','when','terms','rule','check')}
                       for rule in lessons['rules']]
    signals = channels(ROOT)
    system['feedback'] = {u['id']: {**{k:u[k] for k in ('rule','targets','problem','cause','fix','check','terms') if k in u},
                                    'via':signals[u['id']]} for u in lessons['feedbackRecords']}
    files = {ROOT/'经验与纠错.md': experience_document(lessons,system['feedback'])}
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
    for foundation in system['foundations']:
        if 'effect' in foundation:
            effect=next(c for c in cases if c['id']==foundation['effect'])
            effect['intents']=list(dict.fromkeys(effect['intents']+foundation['intents']))
    portable = {c['id']:c['portable'] for c in cases}
    names, js_files = release_assets(portable)
    for name in names:
        if name == 'tokens.css' or name.endswith('.json'):
            continue
        text = inside(ROOT, ROOT/'source'/name).read_text(encoding='utf-8')
        if name=='foundation-preview.css':
            text=(ROOT/'source/stage-preview.css').read_text(encoding='utf-8')+'\n'+text
        if name.endswith('.css'):
            text = scope_css(text)
        elif name=='runtime.js':
            text += RUNTIME_EXPORT
        elif name in js_files:
            text = RUNTIME_IMPORT+text
        files[out/name] = text.replace('__PDS_RELEASE__', system['version'])
    # The catalog and other guidance travel with the toolkit but never enter an app's asset hashes.
    system['fingerprints'] = {p.name:stamp(text) for p,text in files.items() if p.parent == out}
    compiled_catalog = {'version':system['version'], 'chapters':catalog['chapters'], 'cases':cases,
                        'covers':covers, 'workflows':catalog['workflows'], 'knowledge':catalog['knowledge']}
    validate(system, compiled_catalog)
    for name, data in [('catalog',compiled_catalog), ('system',system), ('portable',portable)]:
        files[out/(name+'.json')] = json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    release = dict(version=system['version'], revision=implementation_revision(system, portable))
    files[out/'release.json'] = json.dumps(release,ensure_ascii=False,indent=2)+'\n'
    files[out/'source.stamp'] = source_stamp(files)
    return files


def main(showcase=False):
    out = inside(ROOT, ROOT/'dist')
    out.mkdir(exist_ok=True)
    for path, text in release_files().items():
        write(ROOT, path, text)
    system = json.loads((out/'system.json').read_text(encoding='utf-8'))
    catalog = json.loads((ROOT/'materials/catalog.json').read_text(encoding='utf-8'))
    print('已构建同调', system['version'], len(catalog['cases']), '项动效')
    if not showcase:
        return
    write(ROOT, out/'effects.css', (ROOT/'materials/effects.css').read_text(encoding='utf-8')+'\n'+(ROOT/'materials/harmony.css').read_text(encoding='utf-8')+'\n'+scope_css((ROOT/'source/stage-preview.css').read_text(encoding='utf-8')))
    dump(out/'fragments.json', {case['id']: stage(case) for case in catalog['cases']})
    dump(out/'portable-fragments.json', portable_examples(catalog['cases']))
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
        via = channel_labels(system['feedback'][ident]['via'])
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

    # The site has a fixed reading order. Match Markdown sections by heading, not position.
    adopt = dict(title='采用与接入', id='handbook-adopt', label='接入项目', symbol='code',
                 related=('项目基准','design/reference.html'))
    principles = [
        dict(title='页面怎样延续同一种风格', id='handbook-guidance', label='页面布局', symbol='window',
             related=('整页样板','../动效演示台-v1/comparison.html'), detail_id='handbook-guide-details',
             summary='侧栏、行宽与信息层级',
             graphic='<div class="guide-wire"><i></i><i></i><i></i><i></i></div>'),
        dict(title='中文、配色与轮廓', id='guide-visual', label='文字与配色', symbol='type',
             related=('主题与排版','design/reference.html#foundation-semantic-tokens'),
             summary='字号、色彩与连续圆角',
             graphic='<div class="guide-type">Aa<span>字</span></div><div class="guide-colors"><i></i><i></i><i></i><i></i></div>'),
        dict(title='每个动作解决什么问题', id='guide-motion', label='交互动效', symbol='motion',
             related=('动效库','../动效演示台-v1/index.html'),
             summary='切换、反馈与减少动效',
             graphic='<svg class="guide-curve" viewBox="0 0 180 84" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path opacity=".34" stroke-dasharray="3 4" d="M16 12v58h149M16 70l39-54M165 15H55"/><path d="M16 70C55 16 55 15 165 15" stroke-width="2.4"/><circle cx="55" cy="16" r="3"/><circle cx="16" cy="70" r="4.5" fill="currentColor"/><circle cx="165" cy="15" r="4.5" fill="currentColor"/></svg>'),
        dict(title='容易被局部修复破坏的细节', id='guide-details', label='细节检查', symbol='list',
             related=('经验与纠错','#lessons'),
             summary='焦点、边界与异常状态',
             graphic='<div class="guide-corner"><b></b><i></i><span></span></div>')]
    chapters = [adopt, *principles]
    by_title = {chapter['title']: chapter for chapter in chapters}
    lines=[];inlist=False;incode=False
    for line in handbook.splitlines():
        if line.startswith('```'):
            lines.append('</code></pre>' if incode else '<pre><code>');incode=not incode;continue
        if incode:lines.append(esc.escape(line)+'\n');continue
        if inlist and not line.startswith('- '): lines.append('</ul>');inlist=False
        if line.startswith('#'):
            level = min(len(line)-len(line.lstrip('#')),4)
            title = line[level:].strip()
            if level == 2:
                if title not in by_title:
                    raise ValueError('手册.md 未知章节：'+title)
                if 'body' in by_title[title]:
                    raise ValueError('手册.md 重复章节：'+title)
                lines = by_title[title]['body'] = []
            else:
                lines.append(f'<h{level}>{esc.escape(title)}</h{level}>')
        elif line.startswith('- '):
            if not inlist:lines.append('<ul>');inlist=True
            lines.append('<li>'+handbook_inline(line[2:])+'</li>')
        elif line:lines.append('<p>'+handbook_inline(line)+'</p>')
    if inlist:lines.append('</ul>')
    missing = [chapter['title'] for chapter in chapters if 'body' not in chapter]
    if missing:
        raise ValueError('手册.md 缺少章节：'+'、'.join(missing))
    # The Markdown chapters supply the full text; the overview only routes to them.
    site=json.loads((ROOT/'source/site-navigation.json').read_text(encoding='utf-8'))
    nav=site_header(site,prefix='../',current='设计手册',
                    search=studio_search('搜索手册','搜索原则、组件或参数，如「圆角」'))
    def chapter_link(chapter):
        return chapter['id'], chapter['label'], chapter['symbol'], None
    counts=[len(system['foundations']),len(catalog['cases']),len(system['tokens'])]
    resources=[('foundations','基础材料','layers',counts[0]),('materials','动效索引','motion',counts[1]),
               ('handbook-parameters','参数速查','sliders',counts[2])]
    case_index, cases = handbook_cases(system)
    rail=studio_sidebar('handbook','手册目录',[
        ('',[('overview','手册概览','book',None),chapter_link(adopt)]),
        ('设计原则',[chapter_link(ch) for ch in principles]),('材料与参数',resources)],
        extra=case_index,footer=f'<a href="#lessons">{icon("list")}经验与纠错{icon("arrow")}</a>'
        f'<a href="#overview" hidden>{icon("book")}返回手册{icon("arrow")}</a>',trusted_html=True)
    cover='<img class="guide-cover-art" src="source/handbook-cover.jpg" alt="" width="2002" height="786" fetchpriority="high">'
    version=system['version']
    tiles=''.join(f'<a href="#{ch["id"]}"><div class="guide-sketch">{ch["graphic"]}</div>'
                  f'<h3>{ch["label"]}{icon("arrow")}</h3><p>{ch["summary"]}</p></a>'
                  for ch in principles)
    shortcuts=''.join(f'<a href="#{loc}">{icon(symbol)}<strong>{title}</strong><small>{count} 项</small>{icon("arrow")}</a>'
                       for loc,title,symbol,count in resources)
    home=f'''<section id="overview" data-studio-view>
      <div class="guide-cover">{cover}<div class="guide-cover-content">
       <div class="guide-edition">{esc.escape(site['brand'])} Common Tone <i></i> <span>v{version}</span></div>
       <h1>设计手册</h1>
       <p>查阅布局、配色与交互规则，<br>为新项目选取合适的组件和动效。</p>
       <div class="studio-actions"><a class="pds-button pds-button--primary" href="#{adopt["id"]}">{adopt["label"]}{icon("arrow")}</a>
       {studio_action("浏览整页样板","../动效演示台-v1/comparison.html","guide-showcase","external")}</div>
      </div></div>
      <header class="studio-section-head"><h2>设计原则</h2></header><div class="guide-tiles">{tiles}</div>
      <header class="studio-section-head"><h2>材料与参数</h2>{studio_action("查看项目基准","design/reference.html","guide-reference")}</header>
      <div class="guide-shortcuts">{shortcuts}</div></section>'''
    command='python3 -B .agents/skills/personal-frontend/scripts/pds.py brief'
    articles=[]
    for i, chapter in enumerate(chapters):
        ident, title = chapter['id'], esc.escape(chapter['title'])
        link_label, url = chapter['related']
        text = ''.join(chapter['body'])
        more=''
        if chapter is adopt:
            more='<p id="handbook-native-adopt">在库根目录按需运行一条命令。Windows 用 <code>py -3</code> 代替 <code>python3</code>。</p>'
            for key,label,option in [('guide-brief','自由构图，先读原题和材料，再按提示创作','--compose'),
                                     ('guide-list','方向已定，按构图情境选材','--list')]:
                more+=f'''<div class="guide-command">
                <div class="studio-bar"><h3>{label}</h3><div class="studio-actions"><div data-pds-copy-group>
                 <button class="pds-button" data-studio-copy="{key}" data-pds-copy>{icon('copy')}复制命令</button>
                </div></div></div><pre id="{key}">{command} {option}</pre></div>'''
        if 'detail_id' in chapter:
            text=f'<div id="{chapter["detail_id"]}">{text}</div>'
        next_id,next_label,*_=chapter_link(chapters[i+1]) if i+1<len(chapters) else resources[0]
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
    def token_role(token):
        parts=[token['role']]
        if token.get('common'):
            parts.append('常用参数')
        if 'heightRatio' in token:
            num,den=token['heightRatio']
            parts.append(f'随控件高度计算（× {num}/{den}）')
        return esc.escape(' · '.join(parts))
    params=''.join(f'''<tr data-find="{esc.escape(key)}" data-group="参数" id="token-{key}"><td><code>{esc.escape(key)}</code></td>
        <td><code data-pds-token-value="{key}">{esc.escape(token["value"])}</code></td><td>{token_role(token)}</td></tr>'''
        for key,token in system['tokens'].items())
    table='<div class="pds-table-wrap"><table class="pds-table"><thead><tr><th>参数</th><th>当前值</th><th>用途</th></tr></thead><tbody>'+params+'</tbody></table></div>'
    indexes=''.join(f'''<section data-studio-view hidden id="{ident}"><header class="studio-bar">
      <div class="studio-heading"><h1>{name}</h1><span>{count} 项</span></div></header>{items}</section>'''
      for (ident,name,_,count),items in zip(resources,[f'<div class="studio-inventory">{basics}</div>',f'<div class="studio-inventory">{categories}</div>',table]))
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
      <!--
{license_text()}-->
      <meta name="viewport" content="width=device-width,initial-scale=1">{site_favicon(site,'../')}
      <title>设计手册 · {esc.escape(site['brand'])}</title><link rel="stylesheet" href="design/index.css?v={version}">
      <link rel="stylesheet" href="dist/foundation-preview.css?v={version}"></head>
      <body class="pds pds-studio" data-pds-project="handbook">{nav}<div class="studio-shell">{rail}
      <main class="studio-main pds-scroll-region" tabindex="-1">{home}{"".join(articles)}{indexes}{cases}</main></div>
      <script type="module">import {{mount}} from "./design/index.js?v={version}"; import {{mountPreview}} from "./dist/foundation-preview.js?v={version}"; mountPreview(mount);</script></body></html>'''



if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--showcase', action='store_true', help='另生成本地开发预览')
    main(parser.parse_args().showcase)
