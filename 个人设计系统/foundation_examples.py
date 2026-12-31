"""Human-readable specimens; controls use the actual foundation implementation."""
from html import escape
import re
from urllib.parse import quote

import pds_markup as _markup
from pds_markup import checkbox, disclosure, icon


def site_favicon(manifest, prefix):
    if not manifest.get('logo'):
        return '<link rel="icon" href="data:,">'
    return f'<link rel="icon" href="{escape(prefix+manifest["logo"])}" type="image/svg+xml">'


def site_header(manifest, *, prefix='', current=None, search=None):
    """Compose a stable site's header from its own shared navigation manifest."""
    items=[{**item,'href':prefix+item['href'],'current':item['label']==current} for item in manifest['items']]
    header=_markup.page_header(items,home=prefix+manifest['home'],brand=manifest['brand'],theme_group='pds-library',search=search)
    if not manifest.get('logo'):
        return header
    # Only the library masthead uses the site's mark. Tint it with the active theme.
    logo=escape(prefix+manifest['logo'])
    mark=f"""<i class="pds-icon" aria-hidden="true" style="background:var(--pds-accent);mask:url('{logo}') center/contain no-repeat"></i>"""
    return header.replace(icon('layers'),mark,1)


def studio_action(label, href, ident, symbol='arrow'):
    """Inline 47 link with its original motion, plus a direction glyph."""
    link=_markup.underline_links([{'label':label,'href':href,'symbol':symbol}],label=label,ident=ident)
    return '<div class="studio-action">'+link+'</div>'


def studio_sidebar(key, label, groups, *, trusted_html=False, footer='', extra=''):
    """Native links support direct URLs, history and the same resizable rail on each page."""
    footer=_markup._content(footer,trusted_html)
    extra=_markup._content(extra,trusted_html)
    parts=[]
    for title, entries in groups:
        if not entries: continue
        group=['<h2>'+escape(title)+'</h2>'] if title else []
        for ident, name, symbol, count in entries:
            number='' if count is None else '<small>'+escape(str(count))+'</small>'
            group.append(f'<a href="#{escape(ident)}" data-studio-link>{icon(symbol)}'
                         f'<span class="pds-title"><span>{escape(name)}</span></span>{number}</a>')
        parts.append('<div class="studio-group">'+''.join(group)+'</div>')
    return (f'<aside class="studio-side" data-pds-sidebar="{escape(key)}" aria-label="{escape(label)}">'
            f'<div class="studio-index pds-scroll-region" data-pds-title-list><nav>{"".join(parts)}</nav>{extra}</div>'
            + ('<footer>'+footer+'</footer>' if footer else '')+'</aside>')


def studio_search(label, placeholder):
    return dict(label=label,placeholder=placeholder,ident='studio-search',maxlength=128,shortcut='/',keys='/')


def reference_media():
    # Real, local SVG images retain the three pre-existing thumbnail palettes.
    palettes=[('#C6C0AF','#8E8878'),('#D33A1E','#8E3A24'),('#dadada','#484848')]
    result=[]
    for i,(a,b) in enumerate(palettes,1):
        thumb='<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="'+a+'"/><stop offset="1" stop-color="'+b+'"/></linearGradient></defs><path fill="url(#g)" d="M0 0h600v400H0z"/></svg>'
        scene='<svg xmlns="http://www.w3.org/2000/svg" width="900" height="400"><defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="#3E5C86"/><stop offset=".44" stop-color="#7E6E86"/><stop offset=".62" stop-color="#C9864A"/><stop offset="1" stop-color="#3A3228"/></linearGradient></defs><path fill="url(#s)" d="M0 0h900v400H0z"/><circle cx="684" cy="120" r="36" fill="#F7E2B4"/></svg>'
        result.append({'thumb':'data:image/svg+xml,'+quote(thumb),'src':'data:image/svg+xml,'+quote(scene),'alt':'渐层风景 '+str(i),'caption':'预览 '+str(i).zfill(2)})
    return result


def reference_bar(title, meta='', source=''):
    actions=''
    if source:
        actions=f'''<div class="studio-actions"><div data-pds-copy-group>
          <button type="button" class="pds-button pds-button--primary" data-pds-copy data-studio-copy="{source}">{icon("copy")}复制 CSS</button>
        </div></div>'''
    return f'''<header class="studio-bar"><div class="studio-heading"><h1>{escape(title)}</h1>
           <span>{escape(meta)}</span></div>{actions}</header>'''


def palette(tokens):
    names={
        'ink':'正文','muted':'辅助文字','accent':'强调色','control-line':'输入边界','soft':'当前项',
        'canvas':'页面与侧栏','paper':'内容纸面','primary':'主按钮底色','on-primary':'主按钮文字','button-fill':'次按钮底色',
        'search-fill':'搜索底色','search-line':'搜索边界','control-track':'分段轨道','segment-fill':'分段选中底板',
        'checked':'多选底色','on-accent':'勾选标记','hover':'悬停薄层','switch-off':'关闭轨道',
        'switch-thumb':'关闭圆钮','switch-thumb-on':'开启圆钮','line':'内容分隔','stage':'展示底色','stage-line':'展示边界',
        'danger':'危险与错误','on-danger':'危险按钮文字','danger-soft':'错误背景','success':'成功结果','warning':'警示状态',
        'celebration-coral':'珊瑚红','celebration-gold':'金黄','celebration-blue':'雾蓝',
        'celebration-violet':'浅紫','celebration-rose':'玫瑰','cursor-blend-source':'反色圆点'}
    roles={key for key,t in tokens.items() if t['kind']=='color' and key!='button-line'}
    groups=[
        ('base','界面配色',['ink','muted','accent','control-line','soft','canvas','paper']),
        ('controls','控件与表面',['primary','on-primary','button-fill','hover',
                           'search-fill','search-line','control-track','segment-fill',
                           'on-accent','switch-off','switch-thumb','switch-thumb-on',
                           'checked','line','stage','stage-line']),
        ('feedback','状态反馈',['danger','on-danger','danger-soft','success','warning']),
        ('special','专题动效',[k for k in names if k.startswith('celebration-')]+['cursor-blend-source'])]
    listed={key for _,_,keys in groups for key in keys}
    custom=[key for key in tokens if key in roles and key not in listed]
    if custom:
        groups.insert(1,('project','项目配色',custom))
    parts=[]
    for group,title,keys in groups:
        items=[]
        prefix='project-color' if group=='project' else 'color'
        for key in keys:
            token=tokens[key]
            label=escape(names.get(key,token['role']))
            detail=escape(token['role'],quote=True)
            items.append(f'''<button type="button" class="color-sample" id="{prefix}-{key}" data-color-token="{key}"
             title="{detail} · 点击复制色值" data-find="{label}" data-group="{title}" data-keywords="{key} {detail}">
             <i aria-hidden="true" style="background:var(--pds-{key})"></i>
             <span>{label}</span><code data-pds-token-value="{key}">{escape(token['value'])}</code>{icon('copy')}</button>''')
        status='<span role="status" id="color-status"></span>' if group=='base' else ''
        parts.append(f'''<section class="color-group"><header><h2>{title}</h2>{status}</header>
                    <div class="color-list color-{group}">{"".join(items)}</div></section>''')
    return '<div id="palette">'+''.join(parts)+'</div>'


def typography(tokens):
    output=[]
    for title,examples in [
        ('阅读层级',[('display','海边的候船室'),('display-small','退潮以后，路从海里露出来'),('heading','沿岸手记'),
                     ('subheading','窗边的位置'),('body','船还在两道窗框之间，白得像一块刚从信封上揭下来的邮票。'),
                     ('small','下一班船还有四十分钟。'),('caption','六月十二日　·　626 字')]),
        ('工具与控件',[('ui-body','三层会议室空调送风异常'),('control-font','新建工单'),('field-font','搜索工单、位置或负责人'),
                       ('choice-font','待分派'),('choice-body-font','提交验收后，通知负责人。')])]:
        rows=[]
        for key,sample in examples:
            token=tokens[key];label=escape(token['role'])
            rows.append(f'''<li id="type-{key}" data-type-token="{key}" data-find="{label}" data-group="中文排版">
             <span class="pds-reference-type-label">{label}<code>{key}</code></span>
             <span class="pds-reference-type-text" style="font-size:var(--pds-{key})">{sample}</span>
             <code data-pds-token-value="{key}">{escape(token['value'])}</code></li>''')
        output.append(f'<h2>{title}</h2><ul class="pds-reference-type-scale">{"".join(rows)}</ul>')
    return '<div class="ref-type" id="type-scale">'+''.join(output)+'</div>'


def dimensions(tokens):
    def spec(key):
        return f'<code data-pds-token-value="{key}">{escape(tokens[key]["value"])}</code>'
    rows=[]
    for key in sorted((k for k in tokens if k.startswith('space-')),key=lambda k:int(k[6:])):
        rows.append(f'''<li id="size-{key}" data-find="{key}" data-group="间距"><code>{key}</code>
          <span><i style="width:var(--pds-{key})"></i></span>{spec(key)}</li>''')
    units=[]
    for key,name,shape in [('button-height','控件高度','control'),('radius-control','控件圆角','control'),
                           ('radius-surface','容器圆角','surface'),('radius-nested','嵌套圆角','nested')]:
        units.append(f'''<div id="size-{key}" data-find="{name}" data-group="尺寸"><div class="size-sample">
          <i style="border-radius:var(--pds-corner-{shape})"></i></div><h3>{name}{spec(key)}</h3></div>''')
    return f'''<div id="dimensions"><div class="size-list">{"".join(units)}</div>
     <div class="size-rule"><h2>内外轮廓</h2><p>同一项目的控件共用基准高度。连续圆角的内半径按外半径减去等距内缩计算。圆形滑块配胶囊轨道。</p></div>
     <h2>间距</h2><ul class="size-scale">{"".join(rows)}</ul></div>'''


def icon_sheet():
    labels={'search':'搜索','check':'勾选','copy':'复制','chevron':'展开','layers':'层级','book':'阅读',
            'arrow':'前往','external':'打开','close':'关闭','motion':'动效','grid':'目录','window':'布局',
            'palette':'配色','type':'排版','measure':'间距','sliders':'调节','list':'检查','code':'代码',
            'orders':'工单','info':'信息'}
    return '<div class="ref-icons">'+''.join(
        f'<div id="icon-{key}" data-find="{label}" data-group="图标">{icon(key)}<span>{label}</span><code>{key}</code></div>'
        for key,label in labels.items())+'</div>'



def _catalog_sample(foundations,allowed):
    """Browse real, locally available examples, including an empty search and return."""
    rows=[]
    for item in foundations:
        key=item['id']
        if key not in allowed:continue
        group='controls' if key in ('button','field','selection','checkbox','switch','context-actions') else 'layout'
        rows.append(f'<li data-category="{group}" data-terms="{escape(" ".join(item["intents"]))}">'
                    f'<a href="#foundation-{key}"><span data-pds-sweep>{escape(item["name"])}</span></a></li>')
    pages=[{'label':str(p+1),'href':f'?page={p+1}#reference-directory'} for p in range((len(rows)+4)//5)]
    nav=''.join('<div hidden data-list-page="'+str(i+1)+'">'+_markup.pagination(pages,current=i)+'</div>'
                for i in range(len(pages))) if len(pages)>1 else ''
    return ('<div class="pds-layout-sample pds-catalog" id="reference-directory">'+
            _markup.breadcrumb([{'label':'项目基准','href':'#foundations'},{'label':'材料目录'}])+
            '<div class="pds-catalog-tools">'+_markup.search_field('目录布局样例搜索',placeholder='按名称或用途查找材料')+'</div>'
            '<div class="pds-catalog-category"><div class="pds-tabs" data-pds-selection="tabs" aria-label="目录布局样例分类">'
            '<i data-indicator aria-hidden="true"></i><button type="button" data-value="all" aria-selected="true">全部材料</button>'
            '<button type="button" data-value="controls" aria-selected="false">常用控件</button>'
            '<button type="button" data-value="layout" aria-selected="false">视觉与布局</button></div></div>'
            '<ul class="ref-directory-list">'+''.join(rows)+'</ul><div hidden data-no-results>'+
            _markup.empty_state('没有匹配的材料',action='查看全部材料',href='#reference-directory')+'</div>'+nav+'</div>')

def render(system, *, catalog=None, materials=()):
    allowed={f['id'] for f in system['foundations']} if not materials else set(materials)|{'semantic-tokens','linear-icons','page-layouts'}
    segment=_markup.segment([{'label':'本周事项','value':'week'},{'label':'全部记录','value':'all'}],
                            label='查看范围',name='reference-range')
    tabs=_markup.tabs([{'label':'待处理','value':'inbox','content':'<p>三层会议室空调送风异常</p>'},
                       {'label':'已完成','value':'done','content':'<p>屋面新风机组滤网更换</p>'}],
                      label='工单状态',ident='reference-content-tabs',trusted_html=True)
    samples = {
        'semantic-tokens': (palette(system['tokens']), ''),
        'linear-icons': (icon_sheet(),''),
        'button': ('<div class="pds-reference-actions"><button type="button" class="pds-button pds-button--primary" data-reference-copy>复制示例说明</button><button type="button" class="pds-button" data-reference-feedback>查看反馈</button><button type="button" class="pds-button" disabled>暂不可用</button><p class="pds-copy-status" data-reference-result role="status"></p></div>', '按住主按钮或次按钮观察内凹效果，松开或移出后复原。也可用 Tab 聚焦，再按住空格。'),
        'field': ('<div class="ref-fields"><div class="pds-label"><label for="reference-search">搜索设计材料</label>'+
                  _markup.search_field('搜索设计材料',ident='reference-search',placeholder='输入名称或用途')+'</div>'+
                  _markup.text_input('材料名称',name='title',placeholder='例如，工单状态标签')+
                  _markup.textarea('使用说明',name='description',placeholder='说明适用场景',rows=2)+
                  _markup.slider('预览音量',name='volume',value=40)+'</div>',
                  '搜索框可按 Esc 清空。单行输入与按钮等高，多行输入可纵向调整。'),
        'selection': ('<div class="ref-switches"><section><h3>分段控件</h3>'+segment+'</section><section><h3>内容标签</h3>'+tabs+'</section></div>'+
                      _markup.radio('更新频率',['实时','每日汇总',{'label':'每周汇总','value':'weekly','disabled':True}],name='frequency',value='实时'),
                      '分段控件切换设置，标签页切换内容。表单单选组可用方向键切换，跳过禁用项。'),
        'table': ('<div class="pds-table-wrap"><table class="pds-table"><thead><tr><th>任务</th><th>当前状态</th></tr></thead><tbody>'
                  '<tr data-id="01" aria-current="true"><td>'+_markup.checkbox('整理项目基准')+'</td><td>进行中</td></tr>'
                  '<tr data-id="02"><td>'+_markup.checkbox('核对材料来源',checked=True)+'</td><td>已完成</td></tr>'
                  '<tr data-id="03"><td>'+_markup.checkbox('复核选中状态')+'</td><td>待处理</td></tr></tbody></table></div>',
                  '底色标明当前行，勾选当前行时才加侧标。'),
        'specimen': ('<div class="pds-specimen"><div class="pds-reference-surface">'+checkbox('预览中的真实控件',checked=True)+'</div><div><h3>预览与说明相邻</h3><p>左右对照，便于一边操作一边查看说明。</p></div></div>', '预览使用真实材料，说明解释用途与状态；不另外绘制控件。'),
        'panel-notice': ('<div class="pds-panel"><strong>结果已保存</strong><p>状态以文字明确表达，成功无需绿色。</p></div><p class="pds-notice">补充说明进入安静提示区，与正文保持层次。</p>', '表面、圆角、描边与提示使用共用配方。'),
        'context-actions': ('<div data-reference-context><div class="pds-field-heading"><label for="reference-note">项目备注</label><div class="pds-field-actions"><button type="button" class="pds-button pds-button--quiet" data-reference-clear hidden>清空备注</button></div></div><input class="pds-input" id="reference-note" placeholder="输入后才出现清空动作"><p class="pds-caption" data-reference-context-status role="status">空值时没有清空动作。</p></div>', '输入文字后出现清空，清空后焦点回到输入；复用setVisible而非透明藏按钮。'),
        'checkbox': ('<div class="pds-reference-choices">'+checkbox('点击或空格，观察沿路径画勾',name='reference-choice')+checkbox('初始已勾选，静态显示',checked=True)+checkbox('禁用状态',disabled=True)+'</div>', '源于53的同一结构、路径、样式和时序。表单值即时更新，反馈不阻塞状态。'),
        'disclosure': (disclosure('查看这项材料的采用说明','<p>内容顺文档流连续展开，再次点击可反向收起；这与案例04及资料区使用同一控制核心。</p><button type="button" class="pds-button" data-reference-feedback>查看反馈</button><p class="pds-copy-status" data-reference-result role="status"></p>',ident='reference-disclosure-demo',hint='点击体验连续开合',trusted_html=True), '点击入口体验展开、收起与快速反向；支持键盘和减少动效。'),
        'overlay-panel': ('<div class="pds-overlay-panel pds-reference-overlay"><strong>面板内的实际控件</strong><p>面板和表单沿用当前主题的配色。</p>'+checkbox('附带项目说明',checked=True)+'</div><p class="pds-caption">如已采用 01 抽屉或 03 底部面板，可在对应示例中查看开合与焦点变化。</p>', '切换主题时，留意面板边界和勾选标记是否清晰。'),
    }
    scroll_rows=''.join('<tr><td>'+title+'</td><td>按实际内容核对</td></tr>' for title in ['真实资料来源','字体与中文换行','颜色角色','内缩和轮廓','默认与焦点','展开与退出','滚动及恢复','问题回修来源'])
    samples['table']=(samples['table'][0]+'<div class="pds-table-wrap pds-scroll-region" tabindex="0" role="region" aria-label="滚动条静默与操作示例" style="max-height:140px"><table class="pds-table"><thead><tr><th>检查对象</th><th>处理依据</th></tr></thead><tbody>'+scroll_rows+'</tbody></table></div>',samples['table'][1]+'悬停与勾选不改变当前项。表格局部滚动，指向、键盘定位或滚动时显示滚动条，轨道透明，内容宽度不跳动。')
    samples['disclosure'] = (samples['disclosure'][0]+_markup.accordion([{'label':'项目材料说明','content':'<p>这是与04号同源的手风琴结构，实际内容由项目提供。</p>','open':True},{'label':'采用与维护','content':'<p>打开另一项时连续收起前一项；同一核心也服务原生资料展开。</p>'}],ident='reference-accordion',trusted_html=True), '资料展开与手风琴分别采用对应结构，共用disclosure核心；可操作、可快速反向。')
    samples['page-layouts'] = ('<div class="pds-layout-sample"><div class="pds-reading"><h3>阅读：内容有主次</h3><p>资料按用途分为项目说明、采用记录和归档来源。阅读时，中文正文保持舒适行长，读者可以沿章节找到需要的资料。</p></div></div><div class="pds-layout-sample"><h3>工作台：列表与表单协作</h3><div class="pds-task-grid"><div class="pds-table-wrap"><table class="pds-table"><tbody><tr><td>资料整理</td><td>进行中</td></tr><tr><td>设计接入</td><td>已完成</td></tr></tbody></table></div><div class="pds-task-form">'+_markup.text_input('下一步',value='补充来源',readonly=True)+_markup.progress('完成进度 · 1 / 2',1,max=2)+'</div></div></div>', '阅读与工作台分别用于内容阅读和任务操作。两者取用 layouts.css，按可用空间分配各栏宽度。')
    catalog_sample = _catalog_sample(system['foundations'],allowed)
    samples['switch'] = ('<div class="pds-reference-actions">'+_markup.switch('接收项目更新',name='reference-switch')+_markup.switch('禁用开关',disabled=True,checked=True)+'</div>', '轨道与圆钮随基准高度缩放。整行可点击，支持键盘切换。')
    samples['page-layouts'] = (samples['page-layouts'][0]+catalog_sample, '阅读页优先保证正文行宽，工作台并置列表和当前任务，目录把分类与检索放在内容之前。')
    effect_samples={}
    overlays=[]
    if 'effect-01' in materials:effect_samples['effect-01']=_markup.drawer('筛选资料',checkbox('仅显示已收藏资料',name='reference-favorites'),background='<p>资料列表与当前筛选条件</p>',ident='reference-drawer',local=True,trusted_html=True)
    if 'effect-02' in materials:effect_samples['effect-02']=_markup.dialog('确认当前选择？','<p>本例只演示确认与返回，不修改业务数据。</p>',background='<p>当前资料及其状态</p>',confirm_label='确认返回',action='reference-confirm',trigger='确认选择',ident='reference-dialog',local=True,trusted_html=True)
    if 'effect-03' in materials:effect_samples['effect-03']=_markup.sheet('分享资料',checkbox('附带资料说明',name='reference-description',checked=True),background='<p>分享前保留当前资料与页面关系。</p>',ident='reference-sheet',local=True,trusted_html=True)
    action_samples=[]
    if 'effect-05' in materials:effect_samples['effect-05']=_markup.popover('资料说明','<p>贴近触发器，按真实边界向外展开。</p>',quiet=True,ident='reference-popover',trusted_html=True)
    if 'effect-06' in materials:effect_samples['effect-06']=_markup.tooltip('保存位置','资料保存在当前项目。',ident='reference-tooltip')
    if 'effect-07' in materials:effect_samples['effect-07']=_markup.command_palette('搜索命令',[{'value':'reference-open','label':'查看使用记录'},{'value':'reference-help','label':'查看采用说明'}],ident='reference-command',shortcut='')
    if 'effect-08' in materials:effect_samples['effect-08']=_markup.dropdown('资料操作',[{'value':'reference-open','label':'查看资料'},{'value':'reference-help','label':'查看说明'}],ident='reference-dropdown')
    if 'effect-09' in materials:effect_samples['effect-09']=_markup.toast('实际状态由项目业务提供。',trigger='查看状态提示',ident='reference-toast',local=True)
    if 'effect-10' in materials:effect_samples['effect-10']=_markup.lightbox('图片预览',reference_media(),ident='reference-lightbox',local=True)
    if 'effect-11' in materials:effect_samples['effect-11']=_markup.press_menu('长按查看操作',[{'value':'reference-open','label':'查看资料'},{'value':'reference-help','label':'查看说明'}],content='长按查看资料操作',ident='reference-press',trusted_html=True)
    if 'effect-21' in materials:effect_samples['effect-21']=_markup.fab('展开资料操作',[{'value':'reference-open','label':'查看资料'},{'value':'reference-help','label':'查看说明'}],ident='reference-fab',local=True)
    if 'effect-04' in materials:effect_samples['effect-04']=_markup.accordion([{'label':'项目材料说明','content':'<p>从同一份基准开始采用。</p>','open':True},{'label':'采用与维护','content':'<p>通用问题修回材料来源。</p>'}],ident='reference-material-accordion',trusted_html=True)
    if 'effect-18' in materials:effect_samples['effect-18']=_markup.tabs([{'label':'内容概览','value':'overview','content':'<p>同源的内容型标签，保留正文退出与进入。</p>'},{'label':'状态记录','value':'states','content':'<p>按真实内容和项目基准组合。</p>'}],label='项目内容',ident='reference-material-tabs',trusted_html=True)
    if 'effect-52' in materials:effect_samples['effect-52']=_markup.switch('接收资料更新',name='reference-material-switch')
    if 'effect-53' in materials:effect_samples['effect-53']=checkbox('记住当前选择',name='reference-material-choice')
    if 'effect-62' in materials:effect_samples['effect-62']=_markup.segment([{'label':'本周事项','value':'week'},{'label':'全部记录','value':'all'}],label='项目范围',name='reference-material-range')
    for examples in [gesture_examples(),scroll_examples(),material_examples(),sequence_examples(),feedback_examples()]:
        effect_samples.update({k:v for k,v in examples.items() if k in materials})
    assert set(samples) == {f['id'] for f in system['foundations']}
    content,hint=samples['page-layouts']
    samples['page-layouts']=(_markup.page_navigation([item for item in [{'label':'布局基准','href':'#foundation-page-layouts','current':True},{'label':'按钮','href':'#foundation-button'},{'label':'展开','href':'#foundation-disclosure'}] if item['href'].split('#foundation-')[1] in allowed])+content,hint)
    lookup={f['id']:f for f in system['foundations']}
    controls=[
        ('foundation-group-controls','按钮与输入','sliders',['button','field','context-actions']),
        ('ref-select','选择与切换','list',['selection','checkbox','switch']),
        ('ref-table','数据表格','grid',['table']),
        ('ref-layers','展开与反馈','layers',['disclosure','panel-notice','overlay-panel'])]
    pages=[('foundation-group-composition','页面组合','window',['page-layouts','specimen'])]
    def menu(group):
        return [(code,title,symbol,None) for code,title,symbol,ids in group if allowed.intersection(ids)]
    tail=menu(pages)
    if effect_samples:tail.append(('project-materials','采用的动效','motion',len(effect_samples)))
    nav=studio_sidebar('reference','项目基准目录',[
        ('视觉语言',[('foundations','主题配色','palette',None),('reference-type','中文排版','type',None),
                    ('reference-sizes','间距与圆角','measure',None),('foundation-linear-icons','线性图标','grid',None)]),
        ('控件与状态',menu(controls)),('页面与动效' if effect_samples else '页面',tail)],
        footer=f'<a data-studio-link href="#project-source">{icon("info")}版本与来源{icon("arrow")}</a>',trusted_html=True)
    def source(ident):
        item=lookup[ident]
        detail='<p><code>'+escape(item['implementation'])+'</code></p><p>'+escape(item['boundary'])+'</p>'
        if ident=='page-layouts':
            # Show the optional wrapper as copyable text, never a viewport inside the demo.
            for line in item['example'].splitlines():
                if line.startswith('<div data-pds-fit='):
                    detail+='<p><code>'+escape(line)+'</code></p>'
        return disclosure('实现与使用边界',detail,ident='reference-source-'+ident,trusted_html=True)
    tokens=system['tokens']
    version='v'+system['version']
    sections=[f'''<section data-studio-view id="foundations">
      <div id="foundation-group-language"><article id="foundation-semantic-tokens" data-foundation="semantic-tokens">
        {reference_bar('项目基准',version,'palette')}{samples['semantic-tokens'][0]}{source('semantic-tokens')}
      </article></div></section>
      <section data-studio-view hidden id="reference-type">{reference_bar('中文排版',version,'type-scale')}{typography(tokens)}</section>
      <section data-studio-view hidden id="reference-sizes">{reference_bar('间距与圆角',version,'dimensions')}{dimensions(tokens)}</section>
      <section data-studio-view hidden id="foundation-linear-icons" data-foundation="linear-icons">
        {reference_bar('线性图标','24 × 24　/　1.5 px')}{samples['linear-icons'][0]}{source('linear-icons')}</section>''']
    for group,title,symbol,ids in controls+pages:
        cards=[]
        for ident in ids:
            if ident not in allowed:continue
            item=lookup[ident];sample,hint=samples[ident]
            label=escape(item['name'])
            cards.append(f'''<section class="ref-component" data-foundation="{ident}" id="foundation-{ident}"
                data-find="{label}" data-keywords="{escape(' '.join(item['intents']))}" data-group="{title}">
              <header><h2>{label}</h2><p>{hint}</p></header>
              <div class="pds-reference-preview">{sample}</div>
              {source(ident)}</section>''')
        if not cards:continue
        content=''.join(cards)
        if group=='foundation-group-composition':content=f'<div id="page-baseline">{content}</div>'
        sections.append(f'<section data-studio-view hidden id="{group}">{reference_bar(title,version)}{content}</section>')
    result=''.join(sections)

    if effect_samples:
        chapters=[]
        for chapter in catalog['chapters']:
            cards=[]
            for c in catalog['cases']:
                if c['chapter']!=chapter['id'] or c['id'] not in effect_samples:continue
                sample=effect_samples[c['id']]
                variants=variant_examples(c)
                if variants:
                    sample='<div class="pds-page-actions">'+sample+''.join(variants.values())+'</div>'
                out='<p class="pds-copy-status" '+('data-reference-scroll-result' if c['id']=='effect-72' else 'data-reference-action-result')+' role="status"></p>' if c['id'] in ['effect-05','effect-06','effect-07','effect-08','effect-09','effect-10','effect-11','effect-21','effect-72'] else ''
                cards.append('<article class="pds-material-reference" id="reference-material-'+c['id']+'" data-find="'+str(c['number']).zfill(2)+' '+escape(c['name'])+'" data-group="采用的动效"><header><span class="pds-eyebrow">'+str(c['number']).zfill(2)+'</span><h3>'+escape(c['name'])+'</h3><p>'+escape(c['request'])+'</p></header><div class="pds-reference-preview">'+re.sub(r'href="#foundation-([^"]+)"',lambda m:m[0] if m[1] in allowed else 'href="#foundation-page-layouts"',sample)+out+'</div></article>')
            if cards:chapters.append(disclosure(chapter['title'], '<div class="pds-material-reference-list">'+''.join(cards)+'</div>',ident='reference-chapter-'+chapter['id'],hint=str(len(cards))+' 项',extra_class='pds-material-chapter',trusted_html=True))
        result+='<section data-studio-view hidden id="project-materials">'+reference_bar('采用的动效',str(len(effect_samples))+' 项')+''.join(chapters)+'</section>'
    return nav,result


def gesture_examples(*, demo=False, prefix='reference-'):
    def media(a,b,label):
        svg='<svg xmlns="http://www.w3.org/2000/svg" width="464" height="256"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="'+a+'"/><stop offset="1" stop-color="'+b+'"/></linearGradient></defs><path fill="url(#g)" d="M0 0h464v256H0z"/></svg>'
        return {'src':'data:image/svg+xml,'+quote(svg),'alt':label}
    return {
      'effect-51':_markup.card_stack([{'value':str(i),'label':'卡片 '+str(i),'content':'<span>'+str(i).zfill(2)+'</span>'} for i in [3,2,1]],ident=prefix+'stack',trusted_html=True),
      'effect-55':_markup.reorder_list([{'value':str(i),'label':label,'content':'<span>'+str(i).zfill(2)+'</span>'+label} for i,label in enumerate(['交互结构','视觉层级','排版细节','动效质感'],1)],ident=prefix+'reorder',trusted_html=True),
      'effect-56':_markup.swipe_list([{'value':str(i),'label':'订单 #'+str(i),'content':'<b>订单 #'+str(i)+'</b><span>'+state+'</span>'} for i,state in zip([1042,1043,1044],['已发货','待付款','已完成'])],label='示例订单',ident=prefix+'swipe',trusted_html=True),
      'effect-57':_markup.double_like('<span>双击这块区域</span>',value='sample',ident=prefix+'like',trusted_html=True),
      'effect-69':_markup.compare_images(media('#D33A1E','#E8B44A','处理前的渐层'),media('#16150F','#4A463A','处理后的渐层'),label='对比滑杆',name='compare',ident=prefix+'compare'),
      'effect-70':_markup.pull_refresh(''.join('<i class="ln w'+str(n)+'"></i>' for n in [90,70,80,50,90]) if demo else '<p>资料来源已定位。</p><p>按 Enter 或向下拖动，重新载入当前样例。</p>',ident=prefix+'refresh',trusted_html=True)
    }


def scroll_examples(*, demo=False, prefix='reference-'):
    def body(number):
        widths={19:[90,70,80,50,90,60,80,40,70,90],20:[90,70,80,50,90,60,80,40,70,90,60],45:[90,70,80,50,90,60,80,40,70,90,60,80],72:[90,70,80,50,90,60,80,40,70,90,60]}[number]
        if demo:return ''.join('<i class="ln w'+str(widths[i%len(widths)])+'"></i>' for i in range(24 if number!=72 else len(widths)))
        return ''.join('<p>第'+str(i)+'条资料：中文内容、来源和使用记录一起核对，保留完整的阅读位置。</p>' for i in range(1,10))
    return {
      'effect-14':_markup.scroll_story([{'value':str(i),'label':title,'content':'<h4>'+title+'</h4><p>'+text+'</p>'} for i,title,text in [(1,'第一步 · 滚动','左侧 sticky 钉住视口，只有右边在动。'),(2,'第二步 · 切换','滚到下一段，左侧状态随之变化。'),(3,'第三步 · 收束','滚动进度驱动视觉，而不是时间轴。')]],ident=prefix+'story',trusted_html=True),
      'effect-16':_markup.continuous_rows(['DESIGN LEXICON · DRAWER · ACCORDION · POPOVER · BOTTOM SHEET ·','SPRING · STAGGER · FLIP · ELEVATION · GLASSMORPHISM · HAIRLINE ·'],ident=prefix+'continuous'),
      'effect-17':_markup.snap_carousel([{'value':str(i),'label':'资料 '+str(i),'content':str(i).zfill(2),'tone':'line' if i==2 else 'ink' if i==4 else 'paper'} for i in range(1,6)],ident=prefix+'carousel',trusted_html=True),
      'effect-19':_markup.scroll_header('产品文档',body(19),ident=prefix+'shrink',trusted_html=True),
      'effect-20':_markup.scroll_hiding_header('产品文档',body(20),ident=prefix+'hide',trusted_html=True),
      'effect-45':_markup.scroll_progress(body(45),ident=prefix+'progress',trusted_html=True),
      'effect-49':_markup.scroll_reveal(['滚动就是时间轴','不写一行 JS 监听','元素进场由滚动进度驱动','停在哪，动画就停在哪'],ident=prefix+'scroll-reveal',trusted_html=True),
      'effect-61':_markup.infinite_list([{'value':str(i),'label':title} for i,title in enumerate(['设计稿评审','组件库更新','动效走查','埋点核对','灰度发布'],1)],cursor='5',manual=not demo,ident=prefix+'infinite'),
      'effect-71':_markup.parallax_scene(['背景层移动 0.45×，中景 0.75×','前景保持 1×，于是产生纵深','数值越大，画面越「飘」'],ident=prefix+'parallax',trusted_html=True),
      'effect-72':_markup.sticky_actions('资料操作',body(72),[{'value':'save','label':'加入收藏'},{'value':'buy','label':'立即购买','primary':True}],ident=prefix+'sticky',trusted_html=True)
    }


def material_examples(*, demo=False, prefix='reference-'):
    return {
      'effect-22':_markup.surface_elevation(['','',''] if demo else ['归档来源','采用记录','当前资料'],ident=prefix+'elevation'),
      'effect-23':_markup.inner_highlight('' if demo else '资料内容与内高光',controls=True,ident=prefix+'inner-highlight'),
      'effect-24':_markup.ambient_shadow('' if demo else '当前资料',controls=True,ident=prefix+'ambient-shadow'),
      'effect-25':_markup.glass_panel('<b>BACKDROP BLUR 14px</b>' if demo else '<b>资料导航</b>',background='<i style="background:#16150F"></i><i style="background:#C6C0AF"></i><i style="background:#D33A1E"></i><i style="background:#8E8878"></i>',controls=True,ident=prefix+'glass',trusted_html=True),
      'effect-26':_markup.grain_surface('' if demo else '真实内容与原噪点材质',controls=True,ident=prefix+'grain'),
      'effect-27':_markup.aurora_surface('ANIMATED BLUR BLOBS' if demo else '资料专题 · 缓慢流动的色团',ident=prefix+'aurora'),
      'effect-28':_markup.gradient_border('CONIC-GRADIENT BORDER' if demo else '资料专题 · 流动描边',ident=prefix+'gradient-border'),
      'effect-29':_markup.spotlight('MOVE YOUR CURSOR' if demo else '资料焦点与局部光照',ident=prefix+'spotlight'),
      'effect-30':_markup.tilt_card('PERSPECTIVE 700' if demo else '项目资料卡片',ident=prefix+'tilt'),
      'effect-31':_markup.neumorphic_button('PRESS ME' if demo else '标记资料',value='mark',ident=prefix+'neumorphic'),
      'effect-32':_markup.gradient_text('Gradient' if demo else '资料专题',ident=prefix+'gradient-text'),
      'effect-33':_markup.shine_surface('PREMIUM' if demo else '重点资料',ident=prefix+'shine'),
      'effect-34':_markup.clip_reveal('' if demo else '<p>采用前资料</p>','' if demo else '<p>采用后资料</p>',label='HOVER TO REVEAL' if demo else '资料对照',ident=prefix+'clip-reveal',trusted_html=True),
      'effect-35':_markup.cursor_surface('把鼠标移到这块区域',ident=prefix+'cursor'),
      'effect-40':_markup.magnetic_button('HOVER ME' if demo else '查看资料',value='open',ident=prefix+'magnetic'),
      'effect-50':_markup.flip_card('<span>正面</span>' if demo else '<span>项目概览</span>','<span>背面</span>' if demo else '<span>采用版本与来源记录</span>',ident=prefix+'flip',trusted_html=True),
      'effect-68':_markup.hover_zoom('' if demo else reference_media()[0]['src'],'资料图片','VIEW DETAIL' if demo else '查看资料细节',ident=prefix+'hover-zoom')
    }


def feedback_examples(*, demo=False, prefix='reference-'):
    return {
      'effect-41':_markup.count_up(18420,'USERS / MONTH' if demo else '采用资料数量',ident=prefix+'count'),
      'effect-43':_markup.skeleton_card('<b>内容已就位</b><p>保持内容位置稳定，加载完成后再显示正文。</p>',trusted_html=True,avatar='设',controls=True,ident=prefix+'skeleton'),
      'effect-48':_markup.confetti_action('提交成功' if demo else '确认当前资料',value='preview-submit',ident=prefix+'confetti'),
      'effect-54':_markup.progress_ring(72,controls=True,ident=prefix+'ring'),
      'effect-58':_markup.validation_field('邮箱',value='abc@',visible_label=False,action_label='提交',ident=prefix+'validation'),
      'effect-59':_markup.loading_button('提交订单' if demo else '保存资料',value='preview-save',inline=False,ident=prefix+'loading'),
      'effect-60':_markup.copy_button('__CURRENT_PAGE__' if demo else '从共同基准采用真实内容。',inline=False,ident=prefix+'copy-feedback'),
      'effect-63':_markup.stepper([{'value':v,'label':label} for v,label in [('fill','填写'),('verify','验证'),('done','完成')]],previous_label='',controls=True,ident=prefix+'stepper'),
      'effect-64':_markup.autocomplete_field('搜索设计术语',[{'value':v,'label':v} for v in ['design system','design tokens','design lexicon']],value='de',ident=prefix+'autocomplete'),
      'effect-65':_markup.floating_field('邮箱地址',ident=prefix+'floating'),
      'effect-66':_markup.password_strength(1,'至少 8 位，加个大写字母',controls=True,ident=prefix+'strength'),
      'effect-67':_markup.notification_badge(3,ident=prefix+'notification')
    }

def _book_sales(prefix):
    # 同一周的每日销量、上一周合计。三张小图共用零点和上限。
    stores = [('湖滨店', [62,70,76,63,83,112,110], 480),
              ('文昌路店', [54,62,52,74,54,78,74], 500),
              ('南山店', [16,37,23,31,40,43,66], 200)]
    total = sum(sum(days) for _,days,_ in stores)
    previous = sum(last for _,_,last in stores)
    result = dict(label='本周净增',content=f'{total-previous:+,}',unit='册',
                  note=f'售出 {total:,} 册，较上周增长 {total/previous-1:.1%}')
    shops, changes = [], []
    for name,days,last in stores:
        sales = sum(days)
        rate = f'{sales/last-1:+.1%}'.replace('-', '−')
        shops.append(dict(label=name,content=sales,unit='册',series=days,note=f'上周 {last} 册　{rate}'))
        changes.append(dict(label=name,content=f'{sales-last:+,}'.replace('-', '−'),unit='册',
                            note=f'{last} → {sales} 册'))
    overview = _markup.bento_grid([result,*changes],label='本周销量变化',ident=prefix+'bento')
    compare = _markup.bento_grid(shops,layout='equal',label='本周各店销量',ident=prefix+'shops')
    modes = _markup.segment([dict(value='lead',label='本周增量'),dict(value='equal',label='七日对比')],label='销量视图')
    return (f'<div class="book-sales"><div class="pds-sequence-controls"><strong>折页书店</strong>{modes}</div>'
            f'{overview}{compare}</div>')


def sequence_examples(*, demo=False, prefix='reference-'):
    entries=[{'content':'<strong>'+label+'</strong><p>'+body+'</p>'} for label,body in [('采用范围','固定实际采用版本和材料。'),('字体','中文阅读与层级。'),('颜色','深浅模式共用一份项目色板。'),('间距','按内容关系安排内缩。'),('控件','同源结构与真实状态。'),('动效','保持方向、层次和收尾。'),('纠错','问题修回对应来源。')]]
    return {
      'effect-12':_book_sales(prefix),
      'effect-13':_markup.hairline_grid([{'content':''} for _ in range(6)] if demo else entries[:6],height=230 if demo else None,illustration=demo,controls=True,ident=prefix+'hairline',trusted_html=True),
      'effect-15':_markup.masonry_layout([{'content':'','height':h} for h in [30,42,26,38,34,48,28,40,24,36,32,44]] if demo else entries,height=230 if demo else None,illustration=demo,ident=prefix+'masonry',trusted_html=True),
      'effect-36':_markup.easing_compare([{'easing':e,'label':l} for e,l in [('linear','linear'),('ease-in-out','ease-in-out'),('quintic-out','quintic-out ★'),('back-out','back-out')]],controls=True,ident=prefix+'easing',trusted_html=True),
      'effect-37':_markup.spring_drop('' if demo else '已采用',controls=True,ident=prefix+'spring',trusted_html=True),
      'effect-38':_markup.stagger_reveal([{'content':'','opacity':.22+i*.08,'height':h} for i,h in enumerate([30,42,34,56,44,66,52,74,62,84])] if demo else [x['content'] for x in entries],height=230 if demo else None,illustration=demo,controls=True,ident=prefix+'stagger',trusted_html=True),
      'effect-39':_markup.shared_object('' if demo else reference_media()[0]['src'],'展开项目详情','<b style="font-size:13px">变成整页</b><i class="ln w80"></i><i class="ln w60"></i>' if demo else '<strong>同一对象，连续展开</strong><p>正文保持阅读尺寸，实际操作由项目提供。</p><a href="#foundation-specimen">查看同源材料</a>',ident=prefix+'shared',trusted_html=True),
      'effect-42':_markup.text_scramble('DESIGN IS A VERB' if demo else '设计落实在每一次真实使用中',ident=prefix+'scramble'),
      'effect-44':_markup.ripple_button('CLICK ANYWHERE' if demo else '标记这项资料',value='review-record',ident=prefix+'ripple'),
      'effect-46':_markup.masked_lines(['每一行文字','都从遮罩下面','推上来'] if demo else ['从既有基准开始','把问题修回来源','让项目保持一致'],ident=prefix+'mask'),
      'effect-47':_markup.underline_links([{'label':'查看完整案例','href':'#effect-47'},{'label':'阅读设计手册','href':'../个人设计系统/index.html#guide-motion'}] if demo else [{'label':'阅读项目采用说明','href':'#foundation-specimen'},{'label':'查看同源控件','href':'#foundation-button'}],height=230,inline=False,ident=prefix+'links'),
      'effect-73':_markup.typewriter('DESIGN IS A VERB' if demo else '从共同基准开始',width=158 if demo else None,steps=16 if demo else None,ident=prefix+'typewriter')
    }


def variant_examples(case):
    """Use the same public names and inputs as describe --example."""
    return {name:getattr(_markup, spec['factory'].rsplit('.',1)[-1])(**spec['props'])
            for name,spec in case['portable'].get('variants',{}).items()}


def portable_examples(cases):
    """Use only the registered business inputs. Preview controls belong to the demo."""
    return {row['id']: getattr(_markup, row['portable']['factory'].rsplit('.',1)[-1])(**row['props'])
            for row in cases if 'portable' in row}
