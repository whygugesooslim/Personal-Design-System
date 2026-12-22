"""Human-readable specimens; controls use the actual foundation implementation."""
from html import escape
from pathlib import Path
import importlib.util
import re
from urllib.parse import quote

_spec=importlib.util.spec_from_file_location('pds_reference_markup',Path(__file__).with_name('pds_markup.py'))
_markup=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_markup)
checkbox,disclosure,icon=_markup.checkbox,_markup.disclosure,_markup.icon



def reference_media():
    # Real, local SVG images retain the three pre-existing thumbnail palettes.
    palettes=[('#C6C0AF','#8E8878'),('#D33A1E','#8E3A24'),('#dadada','#484848')]
    result=[]
    for i,(a,b) in enumerate(palettes,1):
        thumb='<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="'+a+'"/><stop offset="1" stop-color="'+b+'"/></linearGradient></defs><path fill="url(#g)" d="M0 0h600v400H0z"/></svg>'
        scene='<svg xmlns="http://www.w3.org/2000/svg" width="900" height="400"><defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="#3E5C86"/><stop offset=".44" stop-color="#7E6E86"/><stop offset=".62" stop-color="#C9864A"/><stop offset="1" stop-color="#3A3228"/></linearGradient></defs><path fill="url(#s)" d="M0 0h900v400H0z"/><circle cx="684" cy="120" r="36" fill="#F7E2B4"/></svg>'
        result.append({'thumb':'data:image/svg+xml,'+quote(thumb),'src':'data:image/svg+xml,'+quote(scene),'alt':'渐层风景 '+str(i),'caption':'预览 '+str(i).zfill(2)})
    return result


def visual_language(tokens):
    colors = {key: token for key, token in tokens.items() if token['kind'] == 'color' and token['value'] != '#00000000'}
    feedback = ('danger', 'danger-soft', 'success', 'warning')
    special = tuple(key for key in colors if key.startswith('celebration-') or key == 'cursor-blend-source')
    ordinary = tuple(key for key in colors if key not in feedback and key not in special)
    names = {
        'ink': '正文', 'muted': '辅助文字',
        'accent': '选中与焦点', 'line': '分隔线', 'control-line': '输入边界',
        'control-track': '控件轨道', 'button-line': '透明占位', 'button-fill': '浅色按钮', 'danger': '危险与错误',
        'danger-soft': '错误背景', 'success': '成功结果', 'warning': '警示状态',
        'celebration-coral': '珊瑚红纸片', 'celebration-gold': '金色纸片',
        'celebration-blue': '蓝色纸片', 'celebration-violet': '紫色纸片',
        'celebration-rose': '玫瑰色纸片', 'cursor-blend-source': '反色圆点底色',
    }
    palette = ['<div class="pds-reference-language"><h4>颜色角色</h4>']
    for group, label, keys in [
        ('base', '基础与控件', ordinary), ('feedback', '结果与警示', feedback), ('special', '专题效果', special)
    ]:
        swatches = []
        for key in keys:
            token = colors[key]
            label_text = escape(names.get(key, token['role']))
            detail = escape(key + ' · ' + token['role'], quote=True)
            swatches.append(
                f'<li class="pds-reference-swatch" data-color-token="{key}" title="{detail}">'
                f'<i aria-hidden="true" style="background:var(--pds-{key})"></i>'
                f'<span>{label_text}</span><code data-pds-token-value="{key}">{escape(token["value"])}</code></li>'
            )
        palette.append(f'<h5>{label}</h5><ul class="pds-reference-swatches pds-reference-swatches--{group}">{"".join(swatches)}</ul>')

    hierarchy = {
        'display': '项目资料',
        'display-small': '项目资料',
        'heading': '本周更新',
        'subheading': '资料与来源',
        'body': '已整理三份资料，按更新时间排列。',
        'small': '可以在资料列表里查看来源。',
        'caption': '更新于今天',
    }
    controls = {
        'ui-body': '已显示全部资料',
        'control-font': '查看资料',
        'field-font': '搜索名称或编号',
        'choice-font': '使用说明',
        'choice-body-font': '资料保存在本项目内。',
    }
    palette.append('</div><div class="pds-reference-language"><h4>中文排版</h4>')
    for label, texts in [('阅读层级', hierarchy), ('工具与控件', controls)]:
        rows = []
        for key, sample in texts.items():
            token = tokens[key]
            rows.append(
                f'<li data-type-token="{key}"><span class="pds-reference-type-label">'
                f'{escape(token["role"])} <code>{escape(token["value"])}</code></span>'
                f'<span class="pds-reference-type-text" style="font-size:var(--pds-{key})">{sample}</span></li>'
            )
        palette.append(f'<h5>{label}</h5><ul class="pds-reference-type-scale">{"".join(rows)}</ul>')
    palette.append('</div>')
    return ''.join(palette)


def render(system, *, catalog=None, materials=()):
    allowed={f['id'] for f in system['foundations']} if not materials else set(materials)|{'semantic-tokens','linear-icons','page-layouts'}
    icons = ''.join('<span class="pds-reference-icon">'+icon(key)+'<span>'+name+'</span></span>' for key,name in [('search','搜索'),('check','勾选'),('copy','复制'),('chevron','展开'),('layers','层级'),('book','阅读')])
    segment = '<div class="pds-segment" data-pds-selection="segment" aria-label="样例查看范围"><i data-indicator aria-hidden="true"></i><button type="button" data-value="week" aria-checked="true">本周事项</button><button type="button" data-value="all" aria-checked="false">全部记录</button></div>'
    tabs = '<div data-pds-tabs><div class="pds-tabs" data-pds-selection="tabs" aria-label="样例材料说明"><i data-indicator aria-hidden="true"></i><button type="button" id="reference-tab-a" data-value="overview" aria-selected="true" aria-controls="reference-tab-panel-a">材料用途</button><button type="button" id="reference-tab-b" data-value="states" aria-selected="false" aria-controls="reference-tab-panel-b">交互状态</button></div><p id="reference-tab-panel-a" role="tabpanel" aria-labelledby="reference-tab-a">从已有材料选择用途，页面采用同一份实现。</p><p id="reference-tab-panel-b" role="tabpanel" aria-labelledby="reference-tab-b" hidden>选中线连续移动，键盘焦点与面板状态同步。</p></div>'
    samples = {
        'semantic-tokens': (visual_language(system['tokens'])+'<div class="pds-reference-spacing">'+''.join('<span><i style="width:var(--pds-space-'+str(n)+')"></i>'+escape(system['tokens']['space-'+str(n)]['value'])+'</span>' for n in [1,2,3,4,6,8])+'</div>', '在页头切换主题可对照界面色值。照片、状态反馈与专题动效保留自己的颜色。'),
        'linear-icons': ('<div class="pds-reference-icons">'+icons+'</div>', '实际图标采用24网格、1.5笔画，与页面调用同一源。'),
        'button': ('<div class="pds-reference-actions"><button type="button" class="pds-button pds-button--primary" data-reference-copy>复制示例说明</button><button type="button" class="pds-button" data-reference-feedback>查看反馈</button><button type="button" class="pds-button" disabled>暂不可用</button><p class="pds-copy-status" data-reference-result role="status"></p></div>', '按住深浅按钮观察内凹，松开或移出复原。也可用 Tab 聚焦，再按住空格。'),
        'field': ('<div class="pds-label"><label for="reference-search">搜索设计材料</label>'+_markup.search_field('搜索设计材料',ident='reference-search',placeholder='输入名称或用途')+'</div>', '输入后试试清空按钮和 Esc。清空后可以继续输入。'),
        'selection': (segment+tabs, '点击或用方向键切换，底板和指示线依真实宽度连续移动。标签导航与分段共用选择控制核心。'),
        'table': ('<div class="pds-table-wrap"><table class="pds-table"><thead><tr><th>任务</th><th>当前状态</th></tr></thead><tbody>'
                  '<tr data-id="01" aria-current="true"><td>'+_markup.checkbox('整理项目基准')+'</td><td>进行中</td></tr>'
                  '<tr data-id="02"><td>'+_markup.checkbox('核对材料来源',checked=True)+'</td><td>已完成</td></tr>'
                  '<tr data-id="03"><td>'+_markup.checkbox('复核选中状态')+'</td><td>待处理</td></tr></tbody></table></div>',
                  '侧标指向当前项，复选框独立勾选。'),
        'specimen': ('<div class="pds-specimen"><div class="pds-reference-surface">'+checkbox('预览中的真实控件',checked=True)+'</div><div><h3>预览与说明相邻</h3><p>左右对照，便于一边操作一边查看说明。</p></div></div>', '预览使用真实材料，说明解释用途与状态；不另外绘制控件。'),
        'panel-notice': ('<div class="pds-panel"><strong>结果已保存</strong><p>状态以文字明确表达，成功无需绿色。</p></div><p class="pds-notice">补充说明进入安静提示区，与正文保持层次。</p>', '表面、圆角、描边与提示使用共用配方。'),
        'context-actions': ('<div data-reference-context><div class="pds-field-heading"><label for="reference-note">项目备注</label><div class="pds-field-actions"><button type="button" class="pds-button pds-button--quiet" data-reference-clear hidden>清空备注</button></div></div><input class="pds-input" id="reference-note" placeholder="输入后才出现清空动作"><p class="pds-caption" data-reference-context-status role="status">空值时没有清空动作。</p></div>', '输入文字后出现清空，清空后焦点回到输入；复用setVisible而非透明藏按钮。'),
        'checkbox': ('<div class="pds-reference-choices">'+checkbox('点击或空格，观察沿路径画勾',name='reference-choice')+checkbox('初始已勾选，静态显示',checked=True)+checkbox('禁用状态',disabled=True)+'</div>', '源于53的同一结构、路径、样式和时序。表单值即时更新，反馈不阻塞状态。'),
        'disclosure': (disclosure('查看这项材料的采用说明','<p>内容顺文档流连续展开，再次点击可反向收起；这与案例04及资料区使用同一控制核心。</p><button type="button" class="pds-button" data-reference-feedback>查看反馈</button><p class="pds-copy-status" data-reference-result role="status"></p>',ident='reference-disclosure-demo',hint='点击体验连续开合'), '点击入口体验展开、收起与快速反向；支持键盘和减少动效。'),
        'overlay-panel': ('<div class="pds-overlay-panel pds-reference-overlay"><strong>面板内的实际控件</strong><p>浅色承载面，不为面板另造表单皮肤。</p>'+checkbox('附带项目说明',checked=True)+'</div><p class="pds-caption">完整的进入、退出与焦点可使用本项目选中的 01 抽屉或 03 底部面板查看。</p>', '这里展示承载面；完整开合使用对应效果，静态表面不冒充已迁移的浮层组件。'),
    }
    scroll_rows=''.join('<tr><td>'+title+'</td><td>按实际内容核对</td></tr>' for title in ['真实资料来源','字体与中文换行','颜色角色','内缩和轮廓','默认与焦点','展开与退出','滚动及恢复','问题回修来源'])
    samples['table']=(samples['table'][0]+'<div class="pds-table-wrap pds-scroll-region" tabindex="0" role="region" aria-label="滚动条静默与操作示例" style="max-height:140px"><table class="pds-table"><thead><tr><th>检查对象</th><th>处理依据</th></tr></thead><tbody>'+scroll_rows+'</tbody></table></div>',samples['table'][1]+'悬停与勾选不改变当前项。表格局部滚动，指向、键盘定位或滚动时显示滚动条，轨道透明，内容宽度不跳动。')
    samples['disclosure'] = (samples['disclosure'][0]+_markup.accordion([{'label':'项目材料说明','content':'<p>这是与04号同源的手风琴结构，实际内容由项目提供。</p>','open':True},{'label':'采用与维护','content':'<p>打开另一项时连续收起前一项；同一核心也服务原生资料展开。</p>'}],ident='reference-accordion'), '资料展开与手风琴分别采用对应结构，共用disclosure核心；可操作、可快速反向。')
    samples['selection'] = (samples['selection'][0]+_markup.tabs([{'label':'内容概览','value':'overview','content':'<p>与18号同源的内容标签。</p>'},{'label':'状态记录','value':'states','content':'<p>长中文内容与项目参数共同作用。</p>'}],label='内容型标签',ident='reference-content-tabs')+_markup.segment([{'label':'本周事项','value':'week'},{'label':'全部记录','value':'all'}],label='内容型分段',name='reference-range'), '目录导航与内容选择按用途采用版式，共同使用selection核心；内容型结构和18/62来自同一工厂。')
    samples['page-layouts'] = ('<div class="pds-layout-sample"><div class="pds-reading"><h3>阅读：内容有主次</h3><p>资料按用途分为项目说明、采用记录和归档来源。阅读时，中文正文保持舒适行长，读者可以沿章节找到需要的资料。</p></div></div><div class="pds-layout-sample"><h3>工作台：列表与表单协作</h3><div class="pds-task-grid"><div class="pds-table-wrap"><table class="pds-table"><tbody><tr><td>资料整理</td><td>进行中</td></tr><tr><td>设计接入</td><td>已完成</td></tr></tbody></table></div><div class="pds-task-form"><label class="pds-label">下一步<input class="pds-input" value="补充来源" readonly></label></div></div></div>', '阅读与工作台分别用于内容阅读和任务操作。两者取用 layouts.css，按可用空间分配各栏宽度。')
    catalog_sample = '<div class="pds-layout-sample pds-catalog"><header class="pds-catalog-top"><div class="pds-catalog-top-inner"><strong class="pds-catalog-brand">材料目录</strong><span class="pds-caption">同源布局样例</span></div></header><div class="pds-catalog-tools">'+_markup.search_field('目录布局样例搜索',placeholder='输入材料名称')+''+disclosure('目录工具',checkbox('附带使用说明',name='layout-usage-demo'),ident='reference-catalog-tools',hint='查看设置',extra_class='pds-disclosure--panel')+'</div><div class="pds-catalog-category"><div class="pds-tabs" data-pds-selection="tabs" aria-label="目录布局样例分类"><i data-indicator aria-hidden="true"></i><button type="button" data-value="all" aria-selected="true">全部材料</button><button type="button" data-value="panels" aria-selected="false">浮层与面板</button><button type="button" data-value="controls" aria-selected="false">常用控件</button></div></div><div class="pds-catalog-result"><p>按内容组织目录，分类保持可访问。</p></div></div>'
    comparison_sample = '<div class="pds-layout-sample pds-comparison"><div class="pds-compare-tools"><label class="pds-label">对照内容'+_markup.select_control(['面板与控件','布局与排版'],label='对照布局样例')+'</label></div><div class="pds-compare-grid"><section class="pds-compare-pane"><h2>参考内容</h2><div class="pds-compare-frame">'+checkbox('保持原有材料',checked=True)+'</div></section><section class="pds-compare-pane"><h2>采用后的内容</h2><div class="pds-compare-frame">'+checkbox('从共用源取用',checked=True)+'</div></section></div></div>'
    samples['switch'] = ('<div class="pds-reference-actions">'+_markup.switch('接收项目更新',name='reference-switch')+_markup.switch('禁用开关',disabled=True,checked=True)+'</div>', '与52同源的原生开关；沿用轨道、圆角和回弹，支持键盘及表单。')
    samples['page-layouts'] = (samples['page-layouts'][0]+catalog_sample+comparison_sample, '阅读、工作台、目录与对照外壳均来自layouts.css；输入、勾选、选择及展开使用真实共用控件。这里展示外壳组合，搜索与对照数据由采用项目连接。')
    effect_samples={}
    overlays=[]
    if 'effect-01' in materials:effect_samples['effect-01']=_markup.drawer('筛选资料',checkbox('仅显示已收藏资料',name='reference-favorites'),background='<p>资料列表与当前筛选条件</p>',ident='reference-drawer',local=True)
    if 'effect-02' in materials:effect_samples['effect-02']=_markup.dialog('确认当前选择？','<p>本例只演示确认与返回，不修改业务数据。</p>',background='<p>当前资料及其状态</p>',confirm_label='确认返回',action='reference-confirm',ident='reference-dialog',local=True)
    if 'effect-03' in materials:effect_samples['effect-03']=_markup.sheet('分享资料',checkbox('附带资料说明',name='reference-description',checked=True),background='<p>分享前保留当前资料与页面关系。</p>',ident='reference-sheet',local=True)
    action_samples=[]
    if 'effect-05' in materials:effect_samples['effect-05']=_markup.popover('资料说明','<p>贴近触发器，按真实边界向外展开。</p>',ident='reference-popover')
    if 'effect-06' in materials:effect_samples['effect-06']=_markup.tooltip('保存位置','资料保存在当前项目。',ident='reference-tooltip')
    if 'effect-07' in materials:effect_samples['effect-07']=_markup.command_palette('搜索命令',[{'value':'reference-open','label':'查看使用记录'},{'value':'reference-help','label':'查看采用说明'}],ident='reference-command',shortcut='')
    if 'effect-08' in materials:effect_samples['effect-08']=_markup.dropdown('资料操作',[{'value':'reference-open','label':'查看资料'},{'value':'reference-help','label':'查看说明'}],ident='reference-dropdown')
    if 'effect-09' in materials:effect_samples['effect-09']=_markup.toast('实际状态由项目业务提供。',trigger='查看状态提示',ident='reference-toast',local=True)
    if 'effect-10' in materials:effect_samples['effect-10']=_markup.lightbox('图片预览',reference_media(),ident='reference-lightbox',local=True)
    if 'effect-11' in materials:effect_samples['effect-11']=_markup.press_menu('长按查看操作',[{'value':'reference-open','label':'查看资料'},{'value':'reference-help','label':'查看说明'}],content='长按查看资料操作',ident='reference-press')
    if 'effect-21' in materials:effect_samples['effect-21']=_markup.fab('展开资料操作',[{'value':'reference-open','label':'查看资料'},{'value':'reference-help','label':'查看说明'}],ident='reference-fab',local=True)
    if 'effect-04' in materials:effect_samples['effect-04']=_markup.accordion([{'label':'项目材料说明','content':'<p>从同一份基准开始采用。</p>','open':True},{'label':'采用与维护','content':'<p>通用问题修回材料来源。</p>'}],ident='reference-material-accordion')
    if 'effect-18' in materials:effect_samples['effect-18']=_markup.tabs([{'label':'内容概览','value':'overview','content':'<p>同源的内容型标签，保留正文退出与进入。</p>'},{'label':'状态记录','value':'states','content':'<p>按真实内容和项目基准组合。</p>'}],label='项目内容',ident='reference-material-tabs')
    if 'effect-52' in materials:effect_samples['effect-52']=_markup.switch('接收资料更新',name='reference-material-switch')
    if 'effect-53' in materials:effect_samples['effect-53']=checkbox('记住当前选择',name='reference-material-choice')
    if 'effect-62' in materials:effect_samples['effect-62']=_markup.segment([{'label':'本周事项','value':'week'},{'label':'全部记录','value':'all'}],label='项目范围',name='reference-material-range')
    for examples in [gesture_examples(),scroll_examples(),material_examples(),sequence_examples(),feedback_examples()]:
        effect_samples.update({k:v for k,v in examples.items() if k in materials})
    assert set(samples) == {f['id'] for f in system['foundations']}
    content,hint=samples['page-layouts']
    samples['page-layouts']=(_markup.page_navigation([item for item in [{'label':'布局基准','href':'#foundation-page-layouts','current':True},{'label':'按钮','href':'#foundation-button'},{'label':'展开','href':'#foundation-disclosure'}] if item['href'].split('#foundation-')[1] in allowed])+content,hint)
    # Foundations are selected by the project; identity and page composition remain visible.
    selected=set(materials)
    allowed={f['id'] for f in system['foundations']} if not materials else selected|{'semantic-tokens','linear-icons','page-layouts'}
    groups=[('language','01','视觉语言',['semantic-tokens','linear-icons']),('controls','02','控件与状态',['button','field','selection','checkbox','switch','context-actions','table','disclosure','panel-notice','overlay-panel']),('composition','03','页面组合',['specimen','page-layouts'])]
    lookup={f['id']:f for f in system['foundations']}
    sections=[]
    for group,num,title,ids in groups:
        cards=[]
        for ident in ids:
            if ident not in allowed:continue
            f=lookup[ident];sample,hint=samples[ident]
            wide=' pds-reference--wide' if ident in ['semantic-tokens','selection','table','page-layouts','specimen'] else ''
            cards.append('<section class="pds-reference'+wide+'" data-foundation="'+ident+'" id="foundation-'+ident+'"><h3>'+escape(f['name'])+'</h3><div class="pds-reference-preview">'+sample+'</div><p class="pds-caption">'+hint+'</p>'+disclosure('实现与使用边界','<p><code>'+escape(f['implementation'])+'</code></p><p>'+escape(f['boundary'])+'</p>',ident='reference-source-'+ident)+'</section>')
        if cards:sections.append('<section class="pds-foundation-group" id="foundation-group-'+group+'"><header class="pds-section-heading"><span>'+num+'</span><div><h2>'+title+'</h2></div></header><div class="pds-foundation-grid">'+''.join(cards)+'</div></section>')
    result='<section id="foundations" class="pds-page-section"><header class="pds-section-title"><h2>基础材料</h2><p>看真实的颜色、字形与状态，再组合页面。</p></header>'+''.join(sections)+'</section>'
    if effect_samples:
        chapters=[]
        for chapter in catalog['chapters']:
            cards=[]
            for c in catalog['cases']:
                if c['chapter']!=chapter['id'] or c['id'] not in effect_samples:continue
                out='<p class="pds-copy-status" '+('data-reference-scroll-result' if c['id']=='effect-72' else 'data-reference-action-result')+' role="status"></p>' if c['id'] in ['effect-05','effect-06','effect-07','effect-08','effect-09','effect-10','effect-11','effect-21','effect-72'] else ''
                cards.append('<article class="pds-material-reference" id="reference-material-'+c['id']+'"><header><span class="pds-eyebrow">'+str(c['number']).zfill(2)+'</span><h3>'+escape(c['name'])+'</h3><p>'+escape(c['request'])+'</p></header><div class="pds-reference-preview">'+re.sub(r'href="#foundation-([^"]+)"',lambda m:m[0] if m[1] in allowed else 'href="#foundation-page-layouts"',effect_samples[c['id']])+out+'</div></article>')
            if cards:chapters.append(disclosure(chapter['title'], '<div class="pds-material-reference-list">'+''.join(cards)+'</div>',ident='reference-chapter-'+chapter['id'],hint=str(len(cards))+' 项',extra_class='pds-material-chapter'))
        result+='<section id="project-materials" class="pds-page-section"><header class="pds-section-title"><h2>本项目采用的效果</h2><p>按用途展开，直接体验同一份结构与动效。</p></header>'+''.join(chapters)+'</section>'
    return result


def gesture_examples(*, demo=False):
    def media(a,b,label):
        svg='<svg xmlns="http://www.w3.org/2000/svg" width="464" height="256"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="'+a+'"/><stop offset="1" stop-color="'+b+'"/></linearGradient></defs><path fill="url(#g)" d="M0 0h464v256H0z"/></svg>'
        return {'src':'data:image/svg+xml,'+quote(svg),'alt':label}
    return {
      'effect-51':_markup.card_stack([{'value':str(i),'label':'卡片 '+str(i),'content':'<span>'+str(i).zfill(2)+'</span>'} for i in [3,2,1]],ident='reference-stack'),
      'effect-55':_markup.reorder_list([{'value':str(i),'label':label,'content':'<span>'+str(i).zfill(2)+'</span>'+label} for i,label in enumerate(['交互结构','视觉层级','排版细节','动效质感'],1)],ident='reference-reorder'),
      'effect-56':_markup.swipe_list([{'value':str(i),'label':'订单 #'+str(i),'content':'<b>订单 #'+str(i)+'</b><span>'+state+'</span>'} for i,state in zip([1042,1043,1044],['已发货','待付款','已完成'])],label='示例订单',ident='reference-swipe'),
      'effect-57':_markup.double_like('<span>双击这块区域</span>',value='sample',ident='reference-like'),
      'effect-69':_markup.compare_images(media('#D33A1E','#E8B44A','处理前的渐层'),media('#16150F','#4A463A','处理后的渐层'),label='对比滑杆',name='compare',ident='reference-compare'),
      'effect-70':_markup.pull_refresh(''.join('<i class="ln w'+str(n)+'"></i>' for n in [90,70,80,50,90]) if demo else '<p>资料来源已定位。</p><p>按 Enter 或向下拖动，重新载入当前样例。</p>',ident='reference-refresh')
    }


def scroll_examples(*, demo=False):
    def body(number):
        widths={19:[90,70,80,50,90,60,80,40,70,90],20:[90,70,80,50,90,60,80,40,70,90,60],45:[90,70,80,50,90,60,80,40,70,90,60,80],72:[90,70,80,50,90,60,80,40,70,90,60]}[number]
        if demo:return ''.join('<i class="ln w'+str(widths[i%len(widths)])+'"></i>' for i in range(24 if number!=72 else len(widths)))
        return ''.join('<p>第'+str(i)+'条资料：中文内容、来源和使用记录一起核对，保留完整的阅读位置。</p>' for i in range(1,10))
    return {
      'effect-14':_markup.scroll_story([{'value':str(i),'label':title,'content':'<h4>'+title+'</h4><p>'+text+'</p>'} for i,title,text in [(1,'第一步 · 滚动','左侧 sticky 钉住视口，只有右边在动。'),(2,'第二步 · 切换','滚到下一段，左侧状态随之变化。'),(3,'第三步 · 收束','滚动进度驱动视觉，而不是时间轴。')]],ident='reference-story'),
      'effect-16':_markup.continuous_rows(['DESIGN LEXICON · DRAWER · ACCORDION · POPOVER · BOTTOM SHEET ·','SPRING · STAGGER · FLIP · ELEVATION · GLASSMORPHISM · HAIRLINE ·'],ident='reference-continuous'),
      'effect-17':_markup.snap_carousel([{'value':str(i),'label':'资料 '+str(i),'content':str(i).zfill(2),'tone':'line' if i==2 else 'ink' if i==4 else 'paper'} for i in range(1,6)],ident='reference-carousel'),
      'effect-19':_markup.scroll_header('产品文档',body(19),ident='reference-shrink'),
      'effect-20':_markup.scroll_hiding_header('产品文档',body(20),ident='reference-hide'),
      'effect-45':_markup.scroll_progress(body(45),ident='reference-progress'),
      'effect-49':_markup.scroll_reveal(['滚动就是时间轴','不写一行 JS 监听','元素进场由滚动进度驱动','停在哪，动画就停在哪'],ident='reference-scroll-reveal'),
      'effect-61':_markup.infinite_list([{'value':str(i),'label':title} for i,title in enumerate(['设计稿评审','组件库更新','动效走查','埋点核对','灰度发布'],1)],cursor='5',manual=not demo,ident='reference-infinite'),
      'effect-71':_markup.parallax_scene(['背景层移动 0.45×，中景 0.75×','前景保持 1×，于是产生纵深','数值越大，画面越「飘」'],ident='reference-parallax'),
      'effect-72':_markup.sticky_actions('资料操作',body(72),[{'value':'save','label':'加入收藏'},{'value':'buy','label':'立即购买','primary':True}],ident='reference-sticky')
    }


def material_examples(*, demo=False):
    return {
      'effect-22':_markup.surface_elevation(['','',''] if demo else ['归档来源','采用记录','当前资料'],ident='reference-elevation'),
      'effect-23':_markup.inner_highlight('' if demo else '资料内容与内高光',ident='reference-inner-highlight'),
      'effect-24':_markup.ambient_shadow('' if demo else '当前资料',ident='reference-ambient-shadow'),
      'effect-25':_markup.glass_panel('<b>BACKDROP BLUR 14px</b>' if demo else '<b>资料导航</b>',background='<i style="background:#16150F"></i><i style="background:#C6C0AF"></i><i style="background:#D33A1E"></i><i style="background:#8E8878"></i>',ident='reference-glass'),
      'effect-26':_markup.grain_surface('' if demo else '真实内容与原噪点材质',ident='reference-grain'),
      'effect-27':_markup.aurora_surface('ANIMATED BLUR BLOBS' if demo else '资料专题 · 缓慢流动的色团',ident='reference-aurora'),
      'effect-28':_markup.gradient_border('CONIC-GRADIENT BORDER' if demo else '资料专题 · 流动描边',ident='reference-gradient-border'),
      'effect-29':_markup.spotlight('MOVE YOUR CURSOR' if demo else '资料焦点与局部光照',ident='reference-spotlight'),
      'effect-30':_markup.tilt_card('PERSPECTIVE 700' if demo else '项目资料卡片',ident='reference-tilt'),
      'effect-31':_markup.neumorphic_button('PRESS ME' if demo else '标记资料',value='mark',ident='reference-neumorphic'),
      'effect-32':_markup.gradient_text('Gradient' if demo else '资料专题',ident='reference-gradient-text'),
      'effect-33':_markup.shine_surface('PREMIUM' if demo else '重点资料',ident='reference-shine'),
      'effect-34':_markup.clip_reveal('' if demo else '<p>采用前资料</p>','' if demo else '<p>采用后资料</p>',label='HOVER TO REVEAL' if demo else '资料对照',ident='reference-clip-reveal'),
      'effect-35':_markup.cursor_surface('把鼠标移到这块区域',ident='reference-cursor'),
      'effect-40':_markup.magnetic_button('HOVER ME' if demo else '查看资料',value='open',ident='reference-magnetic'),
      'effect-50':_markup.flip_card('<span>正面</span>' if demo else '<span>项目概览</span>','<span>背面</span>' if demo else '<span>采用版本与来源记录</span>',ident='reference-flip'),
      'effect-68':_markup.hover_zoom('' if demo else reference_media()[0]['src'],'资料图片','VIEW DETAIL' if demo else '查看资料细节',ident='reference-hover-zoom')
    }


def feedback_examples(*, demo=False):
    return {
      'effect-41':_markup.count_up(18420,'USERS / MONTH' if demo else '采用资料数量',ident='reference-count'),
      'effect-43':_markup.skeleton_card('<b>内容已就位</b><p>保持内容位置稳定，加载完成后再显示正文。</p>',avatar='设',ident='reference-skeleton'),
      'effect-48':_markup.confetti_action('提交成功' if demo else '确认当前资料',value='preview-submit',ident='reference-confetti'),
      'effect-54':_markup.progress_ring(72,ident='reference-ring'),
      'effect-58':_markup.validation_field('邮箱',value='abc@',visible_label=False,ident='reference-validation'),
      'effect-59':_markup.loading_button('提交订单' if demo else '保存资料',value='preview-save',ident='reference-loading'),
      'effect-60':_markup.copy_button('__CURRENT_PAGE__' if demo else '从共同基准采用真实内容。',ident='reference-copy-feedback'),
      'effect-63':_markup.stepper([{'value':v,'label':label} for v,label in [('fill','填写'),('verify','验证'),('done','完成')]],previous_label='',ident='reference-stepper'),
      'effect-64':_markup.autocomplete_field('搜索设计术语',[{'value':v,'label':v} for v in ['design system','design tokens','design lexicon']],value='de',ident='reference-autocomplete'),
      'effect-65':_markup.floating_field('邮箱地址',ident='reference-floating'),
      'effect-66':_markup.password_strength(1,'至少 8 位，加个大写字母',controls=True,ident='reference-strength'),
      'effect-67':_markup.notification_badge(3,ident='reference-notification')
    }

def sequence_examples(*, demo=False):
    entries=[{'content':'<strong>'+label+'</strong><p>'+body+'</p>'} for label,body in [('采用范围','固定实际采用版本和材料。'),('字体','中文阅读与层级。'),('颜色','中性角色共同生效。'),('间距','按内容关系安排内缩。'),('控件','同源结构与真实状态。'),('动效','保持方向、层次和收尾。'),('纠错','问题修回对应来源。')]]
    return {
      'effect-12':_markup.bento_grid([{'content':''} for _ in range(7)] if demo else entries,height=230 if demo else None,illustration=demo,ident='reference-bento'),
      'effect-13':_markup.hairline_grid([{'content':''} for _ in range(6)] if demo else entries[:6],height=230 if demo else None,illustration=demo,ident='reference-hairline'),
      'effect-15':_markup.masonry_layout([{'content':'','height':h} for h in [30,42,26,38,34,48,28,40,24,36,32,44]] if demo else entries,height=230 if demo else None,illustration=demo,ident='reference-masonry'),
      'effect-36':_markup.easing_compare([{'easing':e,'label':l} for e,l in [('linear','linear'),('ease-in-out','ease-in-out'),('quintic-out','quintic-out ★'),('back-out','back-out')]],ident='reference-easing'),
      'effect-37':_markup.spring_drop('' if demo else '已采用',ident='reference-spring'),
      'effect-38':_markup.stagger_reveal([{'content':'','opacity':.22+i*.08,'height':h} for i,h in enumerate([30,42,34,56,44,66,52,74,62,84])] if demo else [x['content'] for x in entries],height=230 if demo else None,illustration=demo,ident='reference-stagger'),
      'effect-39':_markup.shared_object('' if demo else reference_media()[0]['src'],'展开项目详情','<b style="font-size:13px">变成整页</b><i class="ln w80"></i><i class="ln w60"></i>' if demo else '<strong>同一对象，连续展开</strong><p>正文保持阅读尺寸，实际操作由项目提供。</p><a href="#foundation-specimen">查看同源材料</a>',ident='reference-shared'),
      'effect-42':_markup.text_scramble('DESIGN IS A VERB' if demo else '设计落实在每一次真实使用中',ident='reference-scramble'),
      'effect-44':_markup.ripple_button('CLICK ANYWHERE' if demo else '标记这项资料',value='review-record',ident='reference-ripple'),
      'effect-46':_markup.masked_lines(['每一行文字','都从遮罩下面','推上来'] if demo else ['从既有基准开始','把问题修回来源','让项目保持一致'],ident='reference-mask'),
      'effect-47':_markup.underline_links([{'label':'查看完整案例','href':'#effect-47'},{'label':'阅读更多文档','href':'comparison.html?case=47'}] if demo else [{'label':'阅读项目采用说明','href':'#foundation-specimen'},{'label':'查看同源控件','href':'#foundation-button'}],height=230,ident='reference-links'),
      'effect-73':_markup.typewriter('DESIGN IS A VERB' if demo else '从共同基准开始',width=158 if demo else None,steps=16 if demo else None,ident='reference-typewriter')
    }


def portable_examples():
    """Business markup examples, generated only on request."""
    return {
        **gesture_examples(),
        **scroll_examples(),
        **material_examples(),
        **feedback_examples(),
        **sequence_examples(),
        'effect-01':_markup.drawer('筛选资料',checkbox('仅显示已收藏资料',name='favorites'),ident='adopt-drawer'),
        'effect-02':_markup.dialog('确认移除这条资料？','<p>请核对对象；取消可保留当前资料。</p>',ident='adopt-dialog',confirm_label='移除资料',danger=True),
        'effect-03':_markup.sheet('分享资料',checkbox('附带资料说明',name='include-description',checked=True),background='<p>当前资料及其说明</p>',ident='adopt-sheet'),
        'effect-05':_markup.popover('资料说明','<p>实际内容和操作由项目提供。</p>',ident='adopt-popover'),
        'effect-06':_markup.tooltip('查看提示','资料会保存在本项目内。',ident='adopt-tooltip'),
        'effect-07':_markup.command_palette('搜索项目命令',[{'value':'new','label':'新建记录'},{'value':'export','label':'导出记录'}],ident='adopt-command'),
        'effect-08':_markup.dropdown('资料操作',[{'value':'rename','label':'重命名'},{'value':'share','label':'分享资料'}],ident='adopt-dropdown'),
        'effect-09':_markup.toast('状态由业务结果提供。',trigger='查看提示',ident='adopt-toast'),
        'effect-10':_markup.lightbox('项目图片',reference_media(),ident='adopt-lightbox'),
        'effect-11':_markup.press_menu('记录操作',[{'value':'save','label':'保存图片'},{'value':'copy','label':'复制链接'}],content='长按当前记录',ident='adopt-press'),
        'effect-21':_markup.fab('展开项目操作',[{'value':'share','label':'分享'},{'value':'save','label':'收藏'},{'value':'edit','label':'编辑'}],ident='adopt-fab'),
        'effect-04':_markup.accordion([{'label':'项目说明','content':'<p>先固定本项目的内容与设计基准，再组合页面。</p>','open':True},{'label':'使用与维护','content':'<p>共用问题修回材料来源，再由项目明确采用修复版本。</p>'}],ident='adopt-accordion'),
        'effect-18':_markup.tabs([{'label':'项目概览','value':'overview','content':'<p>本项目使用同一份字体、颜色角色与组件基准。</p>'},{'label':'使用记录','value':'records','content':'<p>记录实际问题、采用版本与修复来源。</p>'}],label='项目资料',ident='adopt-tabs'),
        'effect-52':_markup.switch('接收更新提醒',name='updates'),
        'effect-53':checkbox('记住这台设备',name='remember-device'),
        'effect-62':_markup.segment([{'label':'本周','value':'week'},{'label':'全部记录','value':'all'}],label='记录范围',name='range',value='week')
    }
