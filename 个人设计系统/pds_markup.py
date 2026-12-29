"""Canonical, framework-free foundation markup used by samples and adopters."""
from pathlib import Path
from copy import deepcopy
from functools import lru_cache
from html import escape
from pds_local import local_url
from uuid import uuid4
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent

@lru_cache(maxsize=2)
def _symbols(path, modified_ns, size):
    return {el.get('id'):el for el in ET.parse(path).getroot()}

def icon(name, css='pds-icon', *, check_frame=False, unit_path=False):
    icons = next((p for p in (ROOT/'icons.svg', ROOT/'source/icons.svg') if p.is_file()), ROOT/'dist/icons.svg')
    info = icons.stat()
    source = _symbols(icons, info.st_mtime_ns, info.st_size).get(name)
    if source is None:
        raise ValueError(f'未知图标：{name}')
    attrs = {k:v for k,v in source.attrib.items() if k != 'id'}
    attrs.update({'class':css, 'aria-hidden':'true', 'focusable':'false'})
    svg = ET.Element('svg', attrs)
    if check_frame:
        ET.SubElement(svg, 'rect', {'class':'pds-check-frame', 'x':'2', 'y':'2', 'width':'20', 'height':'20'})
    for child in source:
        node = deepcopy(child)
        for el in node.iter():
            el.tag = el.tag.split('}')[-1]
            if (check_frame or unit_path) and el.tag == 'path':el.set('pathLength','1')
        svg.append(node)
    return ET.tostring(svg, encoding='unicode')

def button(label, *, variant='secondary', symbol='', ident='', disabled=False, submit=False, result=''):
    """Use the existing pressed surface or the quiet label's sweep, never both."""
    if variant not in ('primary','secondary','quiet') or not isinstance(label,str) or not label.strip():
        raise ValueError('按钮需要文字和 primary、secondary 或 quiet 样式')
    classes = 'pds-button' + ('' if variant=='secondary' else ' pds-button--'+variant)
    attrs = ' id="'+escape(ident,quote=True)+'"' if ident else ''
    if result:
        attrs += ' data-pds-result="'+escape(result,quote=True)+'"'
    if _boolean(disabled):
        attrs += ' disabled'
    try:
        glyph = icon(symbol) if symbol else ''
    except StopIteration:
        raise ValueError('未找到按钮图标：'+str(symbol)) from None
    text = escape(label)
    if variant=='quiet' and glyph:
        text = '<span data-pds-sweep>'+text+'</span>'
    kind = 'submit' if _boolean(submit) else 'button'
    return f'<button type="{kind}" class="{classes}"{attrs}>{glyph}{text}</button>'

def search_field(label='搜索', *, placeholder='', clear_label='清空搜索', ident='', name='', shortcut='', keys='',
                 maxlength=None, value='', listbox='', extra_class='', required=False, disabled=False):
    """One search shell for content, toolbars and command lists. The caller owns filtering."""
    if not isinstance(label,str) or not label.strip():
        raise ValueError('搜索框需要可识别的名称')
    if maxlength is not None and (type(maxlength) is not int or maxlength < 1):
        raise ValueError('maxlength 须为正整数')
    attrs = {'id':ident, 'name':name, 'aria-label':label, 'placeholder':placeholder or label,
             'aria-keyshortcuts':keys, 'maxlength':maxlength, 'value':value}
    if listbox:
        attrs.update({'role':'combobox','aria-controls':listbox,'aria-expanded':'true','aria-autocomplete':'list'})
    extra = ''.join(f' {k}="{escape(str(v),quote=True)}"' for k,v in attrs.items() if v or v == 0)
    extra += _flags(required=required,disabled=disabled)
    hint = '<kbd>'+escape(shortcut)+'</kbd>' if shortcut else ''
    cls = 'pds-field pds-search'+(' '+escape(extra_class,quote=True) if extra_class else '')
    return ('<div class="'+cls+'" data-pds-search'+('' if listbox else ' role="search"')+'>'+icon('search')+
            '<input type="search" autocomplete="off" spellcheck="false"'+extra+(' autofocus' if listbox else '')+'>'+
            hint+'<button type="button" class="pds-button pds-button--quiet" data-search-clear aria-label="'+_label_text(clear_label)+'">'+
            icon('close')+'</button></div>')

def _label_text(label):
    if not isinstance(label,str) or not label.strip():
        raise ValueError('控件需要可识别的名称')
    return escape(label)

def _attrs(**attrs):
    """Only factory-defined attribute names. Preserve numeric zero and empty form values."""
    return ''.join(f' {k}="{escape(str(v),quote=True)}"' for k,v in attrs.items()
                   if v is not None and (v!='' or k=='value'))

def _flags(**flags):
    return ''.join(' '+k for k,v in flags.items() if _boolean(v))

def _labelled(label, control):
    return '<label class="pds-label">'+_label_text(label)+control+'</label>'

def text_input(label, *, input_type='text', ident='', name='', value='', placeholder='', autocomplete='',
               required=False, disabled=False, readonly=False, min=None, max=None, step=None):
    """Native single-line fields. Search has its own clearable shell."""
    if input_type not in ('text','email','tel','url','password','number','date','time','datetime-local','month'):
        raise ValueError('输入类型无效。搜索请用 field，多行请用 textarea')
    attrs=_attrs(type=input_type,id=ident,name=name,value=value,placeholder=placeholder,
                 autocomplete=autocomplete,min=min,max=max,step=step)
    flags=_flags(required=required,disabled=disabled,readonly=readonly)
    return _labelled(label,'<input class="pds-input"'+attrs+flags+'>')

def textarea(label, *, ident='', name='', value='', placeholder='', rows=3,
             required=False, disabled=False, readonly=False):
    if type(rows) is not int or rows<1:
        raise ValueError('rows 须为正整数')
    attrs=_attrs(id=ident,name=name,placeholder=placeholder,rows=rows)
    flags=_flags(required=required,disabled=disabled,readonly=readonly)
    # The HTML parser discards the first newline immediately after <textarea>.
    return _labelled(label,'<textarea class="pds-input"'+attrs+flags+'>\n'+escape(str(value))+'</textarea>')

def slider(label, *, name='', ident='', value=None, min=0, max=100, step=1, disabled=False):
    if _finite(min)>=_finite(max) or _finite(step)<=0:
        raise ValueError('滑块范围或步长无效')
    if value is not None:_finite(value,min,max)
    attrs=_attrs(id=ident,name=name,min=min,max=max,step=step,value=value)
    return _labelled(label,'<input class="pds-slider" type="range"'+attrs+_flags(disabled=disabled)+'>')

def radio(label, options, *, name, value=None, required=False, disabled=False):
    """Native groups share the caller's form name, including on reset and arrow keys."""
    if not isinstance(name,str) or not name.strip() or not isinstance(options,(list,tuple)) or not options:
        raise ValueError('单选组需要 name 和非空 options')
    rows=[]; seen=set()
    for option in options:
        if isinstance(option,str):option={'label':option,'value':option}
        _require_items([option],'label','value')
        key=str(option['value'])
        if key in seen:raise ValueError('单选组的选项值不能重复')
        seen.add(key)
        attrs=_attrs(name=name,value=key)+_flags(required=required,checked=value is not None and key==str(value),
                                                 disabled=option.get('disabled',False))
        rows.append('<label><input type="radio"'+attrs+'><span>'+_label_text(option['label'])+'</span></label>')
    if value is not None and str(value) not in seen:raise ValueError('单选组未找到初始值')
    return ('<fieldset class="pds-radio"'+_flags(disabled=disabled)+'><legend>'+_label_text(label)+
            '</legend><div>'+''.join(rows)+'</div></fieldset>')

def checkbox(label, *, ident='', name='', value='on', checked=False, disabled=False, extra_class=''):
    attrs=_attrs(id=ident,name=name,value=value if name or value!='on' else None)+_flags(checked=checked,disabled=disabled)
    return ('<label class="pds-checkbox '+escape(extra_class, quote=True)+'">'
            '<input type="checkbox"'+attrs+'>'+icon('check','pds-checkmark',check_frame=True)+
            '<span>'+_label_text(label)+'</span></label>')

def _content(value, trusted_html):
    """Only an explicit opt-in can turn a content slot into project markup."""
    if not isinstance(value,str):
        raise ValueError('内容须为字符串')
    return value if _boolean(trusted_html) else escape(value)


def _require_items(items, *fields):
    """Report incomplete component records where they enter the factory."""
    if not isinstance(items,(list,tuple)):
        raise ValueError('items 须为列表')
    for index,item in enumerate(items,1):
        if not isinstance(item,dict):
            raise ValueError(f'第 {index} 项须为对象')
        for field in fields:
            if field not in item:
                raise ValueError(f'第 {index} 项缺少 {field}')
            if field!='value' and not isinstance(item[field],str):
                raise ValueError(f'第 {index} 项的 {field} 须为字符串')


def _content_items(items, trusted_html, *, strings=False):
    if not isinstance(items,(list,tuple)):
        raise ValueError('items 须为列表')
    _boolean(trusted_html)
    rows=[]
    for item in items:
        if strings and isinstance(item,str):
            item={'content':item}
        if not isinstance(item,dict):
            raise ValueError('条目须为对象')
        rows.append(dict(item,content=_content(item['content'],trusted_html)) if 'content' in item else item)
    return rows


def _content_list(items, trusted_html):
    if not isinstance(items,(list,tuple)):
        raise ValueError('内容须为字符串列表')
    _boolean(trusted_html)
    return [_content(value,trusted_html) for value in items]


def disclosure(label, content, *, trusted_html=False, opened=False, ident=None, hint='', extra_class=''):
    content=_content(content,trusted_html)
    key=escape(ident or 'pds-disclosure-'+uuid4().hex,quote=True)
    return ('<details '+('open ' if _boolean(opened) else '')+'class="pds-disclosure '+escape(extra_class,quote=True)+'" id="'+key+'">'
            '<summary aria-controls="'+key+'-body"><span class="pds-disclosure-label">'+_label_text(label)+'</span>'+
            ('<span class="pds-disclosure-hint">'+escape(hint)+'</span>' if hint else '')+
            icon('chevron','pds-icon pds-disclosure-icon')+'</summary>'+
            '<div class="pds-reveal-body" id="'+key+'-body"><div class="pds-disclosure-content">'+content+'</div></div></details>')

def switch(label, *, ident='', name='', value='on', checked=False, disabled=False, visible_label=True):
    text=_label_text(label)
    attrs=(' id="'+escape(ident,quote=True)+'"' if ident else '')+' role="switch" aria-label="'+text+'"'
    attrs+=_attrs(name=name,value=value)+_flags(checked=checked,disabled=disabled)
    return '<label class="pds-switch"><input type="checkbox"'+attrs+'><span class="pds-switch-track sw" aria-hidden="true"><i></i></span>'+('<span>'+text+'</span>' if _boolean(visible_label) else '')+'</label>'

def accordion(items, *, trusted_html=False, ident=None, single=True):
    _require_items(items,'label','content')
    items=_content_items(items,trusted_html)
    key=escape(ident or 'pds-accordion-'+uuid4().hex,quote=True)
    children=[];opened=False
    for index,item in enumerate(items):
        active=bool(item.get('open')) and (not single or not opened);opened|=active
        body=key+'-body-'+str(index)
        expanded=str(active).lower()
        children.append('<section class="acc'+(' open' if active else '')+'" data-pds-disclosure>'+
                        '<button class="acc-h" type="button" data-disclosure-trigger aria-controls="'+body+'" aria-expanded="'+expanded+'"'+
                        (' disabled' if item.get('disabled') else '')+'>'+_label_text(item['label'])+icon('chevron','pds-icon')+'</button>'+
                        '<div class="acc-b pds-reveal-body" id="'+body+'" data-expanded="'+expanded+'"'+
                        ('' if active else ' inert')+'><div>'+item['content']+'</div></div></section>')
    return '<div class="pds-accordion" id="'+key+'" data-pds-accordion="'+('single' if single else 'multiple')+'">'+''.join(children)+'</div>'

def _options(items, value):
    if not items:raise ValueError('选择材料至少需要一个选项')
    values=[str(item['value']) for item in items]
    if len(values)!=len(set(values)):raise ValueError('同一选择材料的value不可重复')
    enabled=[str(item['value']) for item in items if not item.get('disabled')]
    return str(value) if value is not None and str(value) in enabled else next(iter(enabled),None)

def _choice_button(item, active, *, tab='', panel='', disabled=False):
    """Match the selection controller before mount, including its single Tab stop."""
    role,state=('tab','selected') if tab else ('radio','checked')
    attrs=f' role="{role}" data-value="{escape(str(item["value"]),quote=True)}"'
    if tab:attrs+=f' id="{tab}" aria-controls="{panel}"'
    attrs+=f' aria-{state}="{str(active).lower()}"'
    locked=disabled or item.get('disabled',False)
    attrs+=' tabindex="0"' if active and not locked else ' tabindex="-1"'
    if locked:attrs+=' disabled'
    return '<button type="button"'+attrs+'>'+_label_text(item['label'])+'</button>'

def tabs(items, *, trusted_html=False, label, ident=None, value=None):
    _require_items(items,'value','label','content')
    items=_content_items(items,trusted_html)
    key=escape(ident or 'pds-tabs-'+uuid4().hex,quote=True);selected=_options(items,value)
    buttons=[];panels=[]
    for index,item in enumerate(items):
        active=str(item['value'])==selected;tab=key+'-tab-'+str(index);panel=key+'-panel-'+str(index)
        buttons.append(_choice_button(item,active,tab=tab,panel=panel))
        panels.append('<div role="tabpanel" tabindex="0" id="'+panel+'" aria-labelledby="'+tab+'"'+(' hidden' if not active else '')+'>'+item['content']+'</div>')
    return '<div class="pds-content-tabs" data-pds-tabs id="'+key+'"><div class="bar" data-pds-selection="tabs" role="tablist" aria-label="'+_label_text(label)+'">'+''.join(buttons)+'<i class="ind" data-indicator aria-hidden="true"></i></div><div class="panes">'+''.join(panels)+'</div></div>'

def segment(items, *, label, name='', value=None, disabled=False):
    _require_items(items,'value','label')
    selected=_options(items,value)
    initial=escape(selected or '',quote=True)
    field='<input type="hidden" data-selection-value data-default-value="'+initial+'" value="'+initial+'"'+(' name="'+escape(name,quote=True)+'"' if name else '')+(' disabled' if disabled or selected is None else '')+'>'
    buttons=''.join(_choice_button(item,str(item['value'])==selected,disabled=disabled) for item in items)
    return '<div class="pds-content-segment" data-pds-selection="segment" role="radiogroup" aria-label="'+_label_text(label)+'">'+field+'<span class="thumb" data-indicator aria-hidden="true"></span>'+buttons+'</div>'


def theme_picker(system, default=None, *, label='配色主题'):
    items = [{'value':key, 'label':palette['label']} for key,palette in system['themes'].items()]
    return segment(items, label=label, value=default or system['project']['theme'])


def _overlay(kind, label, content, *, trigger, background='', ident=None, local=False, close_label='完成', confirm_label=None, cancel_label='取消', action='confirm', danger=False):
    if kind not in {'drawer','dialog','sheet'}:raise ValueError('未知浮层类型')
    key=escape(ident or 'pds-overlay-'+uuid4().hex,quote=True)
    attrs=' id="'+key+'" class="pds-overlay" data-pds-overlay="'+kind+'"'+(' data-overlay-local' if local else '')
    bg='<div class="pds-overlay-background" data-overlay-background>'+background+'</div>' if background else ''
    actions=('<button class="pds-button" type="button" data-overlay-dismiss="cancel">'+escape(cancel_label)+'</button><button class="pds-button'+(' pds-button--danger' if danger else ' pds-button--primary')+'" type="button" data-overlay-action="'+escape(action,quote=True)+'">'+escape(confirm_label)+'</button>') if confirm_label else '<button class="pds-button" type="button" data-overlay-dismiss="complete">'+escape(close_label)+'</button>'
    layer=('<div class="pds-overlay-layer" data-overlay-layer hidden aria-hidden="true"><div class="pds-overlay-scrim" data-overlay-dismiss="backdrop" aria-hidden="true"></div>'+
        '<section'+(' data-pds-danger-confirm' if danger else '')+' class="pds-overlay-panel pds-overlay-surface" id="'+key+'-panel" role="dialog" aria-modal="'+str(not local).lower()+'" aria-labelledby="'+key+'-title" tabindex="-1">'+
        ('<div class="pds-overlay-handle" aria-hidden="true"></div>' if kind=='sheet' else '')+'<h3 id="'+key+'-title">'+escape(label)+'</h3><div class="pds-overlay-content">'+content+'</div><p class="pds-overlay-status" data-overlay-status role="alert" hidden></p><div class="pds-overlay-actions">'+actions+'</div></section></div>')
    return '<div'+attrs+'><div class="pds-overlay-viewport">'+bg+layer+'</div><button class="pds-button" type="button" data-overlay-trigger aria-haspopup="dialog" aria-expanded="false" aria-controls="'+key+'-panel">'+escape(trigger)+'</button></div>'

def drawer(label, content, *, trusted_html=False, trigger='', close_label='完成', background='', ident=None, local=False):
    content=_content(content,trusted_html)
    background=_content(background,trusted_html)
    return _overlay('drawer',label,content,trigger=trigger or label,close_label=close_label,background=background,ident=ident,local=local)

def dialog(label, content, *, trusted_html=False, trigger='', confirm_label='确认', cancel_label='取消', action='confirm', danger=False, background='', ident=None, local=False):
    content=_content(content,trusted_html)
    background=_content(background,trusted_html)
    return _overlay('dialog',label,content,trigger=trigger or label,confirm_label=confirm_label,cancel_label=cancel_label,action=action,danger=danger,background=background,ident=ident,local=local)

def sheet(label, content, *, trusted_html=False, background='', trigger='', close_label='完成', ident=None, local=False):
    content=_content(content,trusted_html)
    background=_content(background,trusted_html)
    return _overlay('sheet',label,content,trigger=trigger or label,close_label=close_label,background=background,ident=ident,local=local)

# The remaining B2 factories share business structure with the human specimens.
def _key(ident, prefix):
    return escape(ident or prefix+'-'+uuid4().hex, quote=True)

def _actions(items, *, role='menuitem'):
    _require_items(items,'value','label')
    values=[str(item['value']) for item in items]
    if len(values)!=len(set(values)):raise ValueError('同一动作入口的value不可重复')
    return ''.join('<button type="button" role="'+role+'" data-pds-action="'+escape(str(item['value']),quote=True)+'"'+(' disabled' if item.get('disabled') else '')+'>'+escape(item['label'])+'</button>' for item in items)

def _anchor(kind, label, content, *, trigger, ident=None, local=False, placement='top-start', trigger_content='', quiet=False):
    if placement not in {'top-start','top-end','top','bottom-start','bottom-end','bottom','left','right'}:raise ValueError('未知锚点方向')
    key=_key(ident,'pds-anchor')
    tip=kind=='tooltip';menu=kind in {'dropdown','press'}
    semantics=(' aria-describedby="'+key+'-panel"') if tip else (' aria-haspopup="'+('menu' if menu else 'dialog')+'" aria-expanded="false" aria-controls="'+key+'-panel"')
    classes = {'press': 'pds-press-target', 'dropdown': 'pds-select'}.get(kind, 'pds-button')
    if quiet:
        classes += ' pds-button--quiet'
        trigger_content = icon('info')+'<span data-pds-sweep>'+escape(trigger)+'</span>'
    return ('<div class="pds-anchor pds-anchor--'+kind+'" data-pds-anchor="'+kind+'" data-placement="'+placement+'"'+(' data-anchor-local' if local else '')+' id="'+key+'">'+
            '<button class="'+classes+'" type="button" data-anchor-trigger'+semantics+' aria-label="'+escape(trigger,quote=True)+'">'+(trigger_content or escape(trigger))+'</button>'+
            '<div class="pds-anchor-panel" id="'+key+'-panel" data-anchor-panel popover="manual" role="'+('tooltip' if tip else 'menu' if menu else 'dialog')+'" aria-label="'+escape(label,quote=True)+'" hidden aria-hidden="true" tabindex="-1">'+content+('' if tip else '<p data-anchor-status class="pds-anchor-status" role="alert" hidden></p>')+'</div></div>')

def popover(label, content, *, trusted_html=False, trigger_symbol='', trigger='', ident=None, local=False, placement='top-start', quiet=False):
    content=_content(content,trusted_html)
    trigger=trigger or label
    return _anchor('popover',label,'<b>'+escape(label)+'</b>'+content,trigger=trigger,ident=ident,local=local,placement=placement,quiet=_boolean(quiet),
                   trigger_content=icon(trigger_symbol)+escape(trigger) if trigger_symbol else '')

def tooltip(label, content, *, ident=None, local=False, placement='top'):
    return _anchor('tooltip',label,escape(content),trigger=label,ident=ident,local=local,placement=placement)

def dropdown(label, items, *, trigger='更多操作', ident=None, local=False, placement='top-start'):
    content=escape(trigger)+icon('chevron','pds-icon pds-select-chevron')
    return _anchor('dropdown',label,_actions(items),trigger=trigger,ident=ident,local=local,placement=placement,trigger_content=content)

def press_menu(label, items, *, trusted_html=False, content='', ident=None, local=False):
    content=_content(content,trusted_html)
    return _anchor('press',label,_actions(items),trigger=label,ident=ident,local=local,trigger_content=content)

def _labels(**items):
    # The attribute names are fixed by the factory. Values are text, including translated copy.
    return {key.replace('_','-')+'-label':value for key,value in items.items() if value}


def _special_overlay(kind, label, content, triggers, *, ident, local=False, shortcut=None, labels=None):
    key=ident
    extra=' data-pds-'+kind
    for key_name,value in (labels or {}).items():
        extra+=f' data-{key_name}="{escape(value,quote=True)}"'
    if shortcut is not None:
        extra+=' data-shortcut="'+escape(shortcut.lower(),quote=True)+'"'
    return ('<div class="pds-overlay pds-'+kind+'" data-pds-overlay="'+kind+'"'+extra+(' data-overlay-local' if local else '')+' id="'+key+'"><div class="pds-overlay-viewport"><div class="pds-overlay-layer" data-overlay-layer hidden aria-hidden="true">'+
            '<div class="pds-overlay-scrim" data-overlay-dismiss="backdrop" aria-hidden="true"></div><section class="pds-overlay-panel pds-overlay-surface" role="dialog" aria-modal="'+str(not local).lower()+'" aria-labelledby="'+key+'-title" tabindex="-1">'+
            '<h3 class="pds-visually-hidden" id="'+key+'-title">'+escape(label)+'</h3><div class="pds-overlay-content">'+content+'</div><p class="pds-overlay-status" data-overlay-status role="alert" hidden></p></section></div></div>'+triggers+'</div>')

def command_palette(label, items, *, trigger='打开命令', shortcut='k', ident=None, local=False,
                    placeholder='搜索命令…', clear_label='清空搜索', empty_label='没有匹配的命令'):
    _require_items(items,'value','label')
    key=_key(ident,'pds-command')
    if len(shortcut)>1:raise ValueError('快捷键使用单个字符，空字符串表示关闭')
    rows=[];values=[]
    for i,item in enumerate(items):
        value=str(item['value']);values.append(value)
        rows.append('<li role="presentation"><button type="button" role="option" tabindex="-1" id="'+key+'-option-'+str(i)+'" data-command="'+escape(value,quote=True)+'" data-keywords="'+escape(' '.join(item.get('keywords',[])),quote=True)+'"'+(' disabled' if item.get('disabled') else '')+'><span>'+escape(item['label'])+'</span><small>'+escape(item.get('shortcut',''))+'</small></button></li>')
    if len(values)!=len(set(values)):raise ValueError('同一命令面板的value不可重复')
    inner=search_field(label,placeholder=placeholder,clear_label=clear_label,listbox=key+'-list')+'<ul role="listbox" id="'+key+'-list" aria-label="'+escape(label,quote=True)+'">'+''.join(rows)+'</ul><p class="pds-command-empty" data-command-empty hidden>'+escape(empty_label)+'</p>'
    button='<button class="pds-button" type="button" data-overlay-trigger aria-haspopup="dialog">'+escape(trigger)+'</button>'
    return _special_overlay('command',label,inner,button,ident=key,local=local,shortcut=shortcut)

def toast(message='', *, duration=3000, trigger='', ident=None, local=False):
    if not isinstance(duration,(int,float)) or not 0<=duration<=600000:raise ValueError('提示持续时间须在0至600000ms，0表示手动关闭')
    key=_key(ident,'pds-toast')
    surface='<div class="pds-toast-surface" data-toast-surface hidden aria-hidden="true"><span role="status" aria-live="polite" aria-atomic="true" data-toast-message>'+escape(message)+'</span><div class="pds-toast-progress" aria-hidden="true"></div></div>'
    return '<div class="pds-toast" data-pds-toast data-duration="'+str(duration)+'"'+(' data-toast-local' if local else '')+' id="'+key+'">'+('<div class="pds-toast-viewport">'+surface+'</div>' if local else surface)+('<button type="button" class="pds-button" data-toast-trigger>'+escape(trigger)+'</button>' if trigger else '')+'</div>'

def lightbox(label, items, *, ident=None, local=False, previous_label='上一张', next_label='下一张',
             close_label='关闭图片', retry_label='重新加载图片', loading_label='', error_label='', open_label='打开图片'):
    if not items:raise ValueError('灯箱至少需要一项实际图片')
    _require_items(items,'src')
    key=_key(ident,'pds-lightbox');thumbs=[]
    for i,item in enumerate(items):
        if not item.get('src'):raise ValueError('灯箱图片需要src')
        thumbs.append('<button type="button" class="pds-lightbox-thumb" data-overlay-trigger aria-haspopup="dialog" data-lightbox-index="'+str(i)+'" data-src="'+escape(local_url(item['src'], image=True),quote=True)+'" data-alt="'+escape(item.get('alt',''),quote=True)+'" data-caption="'+escape(item.get('caption',''),quote=True)+'" aria-label="'+escape(item.get('alt') or open_label+' '+str(i+1),quote=True)+'"><img src="'+escape(local_url(item.get('thumb',item['src']), image=True),quote=True)+'" alt="" loading="lazy"></button>')
    navigation=''
    if len(items)>1:
        navigation=''.join(
            f'<button type="button" class="pds-lightbox-nav" data-lightbox-{key_name} '
            f'aria-label="{escape(name,quote=True)}">{icon("chevron")}</button>'
            for key_name,name in [('prev',previous_label),('next',next_label)])
    inner=('<figure class="pds-lightbox-frame" data-overlay-dismiss="image">'
           '<img class="pds-lightbox-image" data-lightbox-image alt="">'
           '<figcaption aria-live="polite" aria-atomic="true"><b data-lightbox-caption></b>'
           '<span data-lightbox-count></span></figcaption></figure>'
           '<p class="pds-lightbox-load" data-lightbox-load role="status" hidden></p>'
           f'<button class="pds-button pds-lightbox-retry" type="button" data-lightbox-retry hidden>{escape(retry_label)}</button>'
           f'<button type="button" class="pds-lightbox-close" data-overlay-dismiss="close" aria-label="{escape(close_label,quote=True)}">'
           '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 2l8 8M10 2l-8 8" fill="none" stroke="currentColor" '
           'stroke-width="1.6" stroke-linecap="round"/></svg></button>'+navigation)
    return _special_overlay('lightbox',label,inner,''.join(thumbs),ident=key,local=local,
                            labels=_labels(loading=loading_label,error=error_label))


def fab(label, items, *, ident=None, local=False):
    key=_key(ident,'pds-fab')
    return '<div class="pds-fab" data-pds-fab'+(' data-fab-local' if local else '')+' id="'+key+'"><div class="pds-fab-actions" id="'+key+'-actions" data-fab-actions hidden aria-hidden="true">'+_actions(items,role='button')+'</div><button class="pds-fab-trigger" type="button" data-fab-trigger aria-label="'+escape(label,quote=True)+'" aria-expanded="false" aria-controls="'+key+'-actions"><svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M7 1v12M1 7h12" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button><p class="pds-fab-status" data-fab-status role="alert" hidden></p></div>'

# B3: labels, values and media attributes always remain plain text.
def _records(items):
    _require_items(items,'value','label')
    values=[str(item['value']) for item in items]
    if any(not v for v in values) or len(set(values))!=len(values):raise ValueError('对象value须非空且唯一')
    return list(zip(values,items))

def card_stack(items, *, trusted_html=False, label='卡片资料', ident=None):
    items=_content_items(items,trusted_html)
    rows=_records(items)
    cards=''.join('<div class="pds-stack-card" data-value="'+escape(v,quote=True)+'" role="button" tabindex="'+('0' if i==len(rows)-1 else '-1')+'" aria-label="'+escape(item['label'],quote=True)+'">'+item.get('content',escape(item['label']))+'</div>' for i,(v,item) in enumerate(rows))
    return '<div class="pds-stack" data-pds-stack id="'+_key(ident,'pds-stack')+'" role="group" aria-label="'+escape(label,quote=True)+'">'+cards+'</div>'

def reorder_list(items, *, trusted_html=False, label='调整资料顺序', keyboard_label='Alt 加上下键调整顺序', ident=None):
    items=_content_items(items,trusted_html)
    rows=''.join('<div class="pds-reorder-item" data-value="'+escape(v,quote=True)+'" role="button" tabindex="0" aria-label="'+escape(item['label'],quote=True)+'" aria-description="'+escape(keyboard_label,quote=True)+'">'+item.get('content',escape(item['label']))+'</div>' for v,item in _records(items))
    return '<div class="pds-reorder" data-pds-reorder id="'+_key(ident,'pds-reorder')+'" role="group" aria-label="'+escape(label,quote=True)+'">'+rows+'</div>'

def swipe_list(items, *, trusted_html=False, label='资料列表', delete_label='删除', empty='没有条目了', ident=None):
    items=_content_items(items,trusted_html)
    rows=''.join('<div class="pds-swipe-row" data-value="'+escape(v,quote=True)+'" role="listitem"><div class="pds-swipe-content" role="button" tabindex="0" aria-expanded="false" aria-label="'+escape(item['label'],quote=True)+'">'+item.get('content',escape(item['label']))+'</div><button class="pds-swipe-delete" type="button" disabled inert aria-hidden="true" aria-label="'+escape(delete_label+item['label'],quote=True)+'">'+escape(delete_label)+'</button></div>' for v,item in _records(items))
    return '<div class="pds-swipe" data-pds-swipe id="'+_key(ident,'pds-swipe')+'" role="list" tabindex="-1" aria-label="'+escape(label,quote=True)+'">'+rows+'<p class="pds-swipe-empty" data-swipe-empty'+(' hidden' if items else '')+'>'+escape(empty)+'</p><p class="pds-gesture-status" data-gesture-status role="alert" hidden></p></div>'

def double_like(content, *, trusted_html=False, label='双击点赞', value='', liked=False, disabled=False, ident=None):
    content=_content(content,trusted_html)
    return '<div class="pds-like" data-pds-like data-value="'+escape(str(value),quote=True)+'" id="'+_key(ident,'pds-like')+'"><div class="pds-like-target" role="button" tabindex="'+('-1' if disabled else '0')+'" aria-label="'+escape(label,quote=True)+'" aria-pressed="'+str(liked).lower()+'" aria-disabled="'+str(disabled).lower()+'">'+content+'</div><svg class="pds-like-heart" width="86" height="86" viewBox="0 0 24 24" aria-hidden="true"><path fill="white" d="M12 21s-7.5-4.6-9.3-9A5.2 5.2 0 0 1 12 6.6 5.2 5.2 0 0 1 21.3 12c-1.8 4.4-9.3 9-9.3 9z"/></svg></div>'

def compare_images(before, after, *, before_label='调整前', after_label='调整后', label='前后对比位置', value=50, name='', disabled=False, ident=None):
    value=float(value)
    if not 0<=value<=100:raise ValueError('对比位置须在0至100')
    def img(item):
        if not item.get('src') or not item.get('alt'):raise ValueError('对比图片须有src和alt')
        return '<img src="'+escape(local_url(item['src'], image=True),quote=True)+'" alt="'+escape(item['alt'],quote=True)+'" draggable="false">'
    return '<div class="pds-compare-images" data-pds-compare id="'+_key(ident,'pds-compare')+'" style="--pds-compare-position:'+str(value)+'%"><div class="pds-compare-after">'+img(after)+'</div><div class="pds-compare-before">'+img(before)+'</div><span class="pds-compare-line" aria-hidden="true"></span><span class="pds-compare-tag" style="left:8px" aria-hidden="true">'+escape(before_label)+'</span><span class="pds-compare-tag" style="right:8px" aria-hidden="true">'+escape(after_label)+'</span><input type="range" min="0" max="100" value="'+str(value)+'"'+(' name="'+escape(name,quote=True)+'"' if name else '')+' aria-label="'+escape(label,quote=True)+'"'+(' disabled' if disabled else '')+'></div>'

def pull_refresh(content, *, trusted_html=False, label='刷新资料', ident=None, disabled=False):
    content=_content(content,trusted_html)
    return '<div class="pds-refresh" data-pds-refresh id="'+_key(ident,'pds-refresh')+'" role="region" aria-label="'+escape(label,quote=True)+'" aria-busy="false" aria-disabled="'+str(disabled).lower()+'" tabindex="0"><span class="pds-refresh-spinner" aria-hidden="true"></span><div class="pds-refresh-content">'+content+'</div><p class="pds-gesture-status" data-gesture-status role="alert" hidden></p></div>'

# B4: viewport sizes are material inputs, not alternate page themes.
def _scroll_attrs(ident, prefix, label, height, *, area='scroll'):
    attrs=' id="'+_key(ident,prefix)+'" aria-label="'+escape(label,quote=True)+'"'
    if height is None:
        return attrs
    minimum=120 if area=='scroll' else 1
    if isinstance(height,bool) or not isinstance(height,(int,float)) or not minimum<=height<=2400:
        raise ValueError(f'高度须在{minimum}至2400px')
    return attrs+' style="--pds-'+area+'-height:'+str(height)+'px"'

def scroll_story(items, *, trusted_html=False, label='滚动章节', height=None, ident=None):
    items=_content_items(items,trusted_html)
    rows=_records(items)
    if not rows:raise ValueError('滚动章节至少一项')
    steps=[]
    for index,(value,item) in enumerate(rows):
        tone=item.get('tone',['ink','accent','success'][index%3])
        if tone not in ['ink','accent','success']:raise ValueError('章节色面须为已登记中性色角色')
        steps.append('<section class="pds-story-step" data-value="'+escape(value,quote=True)+'" data-marker="'+escape(str(item.get('marker',str(index+1).zfill(2))),quote=True)+'" data-tone="'+tone+'">'+item.get('content','<h4>'+escape(item['label'])+'</h4>')+'</section>')
    return '<div class="pds-scroll-story" data-pds-scroll-story tabindex="0" role="region"'+_scroll_attrs(ident,'pds-story',label,height)+'><div class="pds-story-inner"><div class="pds-story-marker" aria-hidden="true"></div><div class="pds-story-steps">'+''.join(steps)+'</div></div></div>'

def continuous_rows(rows, *, label='连续滚动资料', height=None, durations=None, ident=None):
    if not rows or any(not isinstance(row,str) or not row.strip() for row in rows):raise ValueError('连续滚动须提供非空文字行')
    if durations is None:durations=[16 if i%2==0 else 20 for i in range(len(rows))]
    if len(durations)!=len(rows) or any(not isinstance(v,(int,float)) or isinstance(v,bool) or not 1<=v<=600 for v in durations):raise ValueError('每行须提供1至600秒周期')
    markup=''.join('<div class="pds-loop-row" data-duration="'+str(durations[i])+'" data-reverse="'+str(i%2==1).lower()+'"><div class="pds-loop-track"><span class="pds-loop-group" data-loop-original>'+escape(text)+'</span></div></div>' for i,text in enumerate(rows))
    return '<div class="pds-continuous" data-pds-continuous tabindex="0" role="region"'+_scroll_attrs(ident,'pds-continuous',label,height)+'>'+markup+'</div>'

def snap_carousel(items, *, trusted_html=False, label='资料轮播', height=None, ident=None,
                  previous_label='上一张', next_label='下一张', role_label='轮播', slide_label='幻灯片'):
    items=_content_items(items,trusted_html)
    rows=_records(items)
    if not rows:raise ValueError('轮播至少需要一张卡片')
    cards=[]
    for i,(value,item) in enumerate(rows):
        tone=item.get('tone','paper')
        if tone not in ['paper','line','ink']:raise ValueError('轮播色面须为已登记中性色角色')
        cards.append('<div class="pds-carousel-slide" role="group" aria-roledescription="'+escape(slide_label,quote=True)+'" aria-label="'+escape(item['label'],quote=True)+'" data-value="'+escape(value,quote=True)+'" data-tone="'+tone+'">'+item.get('content',escape(item['label']))+'</div>')
    return '<div class="pds-carousel" data-pds-carousel role="region" aria-roledescription="'+escape(role_label,quote=True)+'"'+_scroll_attrs(ident,'pds-carousel',label,height)+'><div class="pds-carousel-track" tabindex="0">'+''.join(cards)+'</div><span class="pds-carousel-count" aria-live="polite"></span><div class="pds-carousel-nav"><button class="pds-button" type="button" data-carousel-prev aria-label="'+escape(previous_label,quote=True)+'">←</button><button class="pds-button" type="button" data-carousel-next aria-label="'+escape(next_label,quote=True)+'">→</button></div></div>'

def scroll_header(label, content, *, trusted_html=False, mode='shrink', height=None, ident=None):
    content=_content(content,trusted_html)
    if mode not in ['shrink','hide']:raise ValueError('滚动导航模式须为shrink或hide')
    return '<div class="pds-scroll-header" data-pds-scroll-header="'+mode+'" role="region" tabindex="0"'+_scroll_attrs(ident,'pds-scroll-header',label,height)+'><div class="pds-scroll-heading"><b>'+escape(label)+'</b></div><div class="pds-scroll-body">'+content+'</div></div>'

def scroll_progress(content, *, trusted_html=False, label='阅读进度', height=None, ident=None):
    content=_content(content,trusted_html)
    return '<div class="pds-scroll-progress" data-pds-scroll-progress'+_scroll_attrs(ident,'pds-scroll-progress',label,height)+'><div class="pds-progress-viewport" role="region" tabindex="0" aria-label="'+escape(label,quote=True)+'"><div class="pds-progress-content">'+content+'</div></div><div class="pds-progress-track" role="progressbar" aria-label="'+escape(label,quote=True)+'" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></div></div>'

def scroll_reveal(items, *, trusted_html=False, label='滚动内容', height=None, ident=None):
    items=_content_list(items,trusted_html)
    if not items:raise ValueError('滚动驱动至少一项')
    return '<div class="pds-scroll-reveal" data-pds-scroll-reveal role="region" tabindex="0"'+_scroll_attrs(ident,'pds-scroll-reveal',label,height)+'><div class="pds-reveal-items">'+''.join('<p class="pds-scroll-reveal-item">'+text+'</p>' for text in items)+'</div></div>'

def _feed_template(value='', index='', body=''):
    return (f'<div class="pds-infinite-item" data-value="{escape(value,quote=True)}">'
            f'<i data-feed-index>{index}</i><span data-feed-content>{body}</span></div>')

def infinite_list(items, *, trusted_html=False, label='持续加载资料', cursor='', done=False, height=None, manual=True, ident=None):
    if not isinstance(done,bool) or not isinstance(manual,bool):raise ValueError('done和manual须为布尔值')
    rows=_records(items);template=_feed_template();markup=[]
    allow_markup=_boolean(trusted_html)
    for i,(value,item) in enumerate(rows):
        body = item.get('text', item.get('content', item['label']))
        if not allow_markup or 'text' in item or 'content' not in item:
            body=escape(body)
        markup.append(_feed_template(value,str(i+1).zfill(2),body))
    return '<div class="pds-infinite" data-pds-infinite data-cursor="'+escape(str(cursor),quote=True)+'" data-done="'+str(done).lower()+'" data-manual="'+str(manual).lower()+'" role="region" aria-busy="false" tabindex="0"'+_scroll_attrs(ident,'pds-infinite',label,height)+'><div class="pds-infinite-items" role="list">'+''.join(markup)+'</div><div class="pds-infinite-footer"><span class="pds-infinite-loader" hidden aria-hidden="true"><i></i><i></i><i></i></span><button class="pds-button pds-button--quiet" type="button" data-feed-load'+(' hidden' if done or not manual else '')+'>加载更多</button><p class="pds-infinite-status" data-feed-status role="status" hidden></p></div><template data-feed-template>'+template+'</template></div>'

def parallax_scene(items, *, trusted_html=False, label='分层资料', height=None, background='', ident=None):
    items=_content_list(items,trusted_html)
    background=_content(background,trusted_html)
    return '<div class="pds-parallax" data-pds-parallax role="region" tabindex="0"'+_scroll_attrs(ident,'pds-parallax',label,height)+'><div class="pds-parallax-layers" aria-hidden="true"><div class="pds-parallax-bg">'+background+'</div><div class="pds-parallax-mid"></div></div><div class="pds-parallax-content">'+''.join('<div class="pds-parallax-card">'+content+'</div>' for content in items)+'</div></div>'

def sticky_actions(label, content, actions, *, trusted_html=False, height=None, ident=None):
    content=_content(content,trusted_html)
    buttons=[]
    for value,item in _records(actions):
        buttons.append('<button class="pds-button'+(' pds-button--primary' if item.get('primary') else '')+'" type="button" data-sticky-action="'+escape(value,quote=True)+'"'+(' disabled' if item.get('disabled') else '')+'>'+escape(item['label'])+'</button>')
    if not buttons:raise ValueError('吸底操作至少一个动作')
    return '<div class="pds-sticky" data-pds-sticky role="region" tabindex="0"'+_scroll_attrs(ident,'pds-sticky',label,height)+'><div class="pds-sticky-content">'+content+'</div><div class="pds-sticky-actions"><div class="pds-sticky-buttons">'+''.join(buttons)+'</div><p data-sticky-status class="pds-sticky-status" role="alert" hidden></p></div></div>'

def scroll_hiding_header(label, content, *, trusted_html=False, height=None, ident=None):
    return scroll_header(label,content,mode='hide',height=height,ident=ident,trusted_html=trusted_html)


# B5: canonical surfaces keep the established recipes; consumers supply real content.
def _material_copy(content):
    return '<div data-material-copy>'+content+'</div>' if content else ''

def _material(body, kind, label, height, ident, *, controls='', active=False):
    if not isinstance(active,bool):raise ValueError('active须为布尔值')
    attrs=_scroll_attrs(ident,'pds-'+kind,label,height,area='material')
    return '<div class="pds-material-block" data-pds-material="'+kind+'" data-active="'+str(active).lower()+'" role="region"'+attrs+'><div class="pds-material">'+body+'</div>'+('<div class="pds-material-controls">'+controls+'</div>' if controls else '')+'</div>'

def surface_elevation(layers, *, trusted_html=False, label='分层内容', height=None, ident=None):
    layers=_content_list(layers,trusted_html)
    if not isinstance(layers,list) or len(layers)!=3 or not all(isinstance(v,str) for v in layers):raise ValueError('layers须为三层内容')
    body='<div class="d-el" tabindex="0" data-material-target><div class="stack">'+''.join('<div class="s s'+str(i)+'"><div data-material-content>'+v+'</div></div>' for i,v in enumerate(layers,1))+'</div></div>'
    return _material(body,'elevation',label,height,ident)

def inner_highlight(content, *, trusted_html=False, label='内高光内容', active=False, controls=False, height=None, ident=None, control_label='切换内高光'):
    content=_content(content,trusted_html)
    return _material('<div class="d-in'+(' lit' if active else '')+'"><div class="box">'+_material_copy(content)+'</div></div>','inner-highlight',label,height,ident,active=active,controls='<button class="pds-button" type="button" data-material-toggle aria-pressed="'+str(active).lower()+'">'+escape(control_label)+'</button>' if _boolean(controls) else '')

def ambient_shadow(content, *, trusted_html=False, label='阴影层次', active=True, controls=False, height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-sh'+(' layered' if active else '')+'"><div class="b">'+_material_copy(content)+'</div></div>','ambient-shadow',label,height,ident,active=active,controls='<button class="pds-button" type="button" data-material-toggle aria-pressed="'+str(active).lower()+'">'+('切换为单层阴影' if active else '切换为多层阴影')+'</button>' if _boolean(controls) else '')

def glass_panel(content, *, trusted_html=False, background='', label='毛玻璃内容', active=True, controls=False, height=None, ident=None):
    content=_content(content,trusted_html)
    background=_content(background,trusted_html)
    return _material('<div class="d-glass'+('' if active else ' off')+'"><div class="pds-material-backdrop">'+background+'</div><div class="p">'+content+'</div></div>','glass',label,height,ident,active=active,controls='<button class="pds-button" type="button" data-material-toggle aria-pressed="'+str(active).lower()+'">'+('关掉模糊' if active else '打开模糊')+'</button>' if _boolean(controls) else '')

def grain_surface(content, *, trusted_html=False, label='噪点材质', active=False, controls=False, height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-grain'+(' on' if active else '')+'"><div data-material-content>'+_material_copy(content)+'</div></div>','grain',label,height,ident,active=active,controls='<button class="pds-button" type="button" data-material-toggle aria-pressed="'+str(active).lower()+'">'+('去掉噪点' if active else '叠加噪点')+'</button>' if _boolean(controls) else '')

def aurora_surface(content, *, trusted_html=False, label='极光内容', height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-aur"><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i><span>'+content+'</span></div>','aurora',label,height,ident)

def gradient_border(content, *, trusted_html=False, label='渐变描边内容', height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-gb"><div class="b">'+content+'</div></div>','gradient-border',label,height,ident)

def spotlight(content, *, trusted_html=False, label='聚光内容', height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-spot"><div class="c" tabindex="0" data-material-target>'+content+'</div></div>','spotlight',label,height,ident)

def tilt_card(content, *, trusted_html=False, label='倾斜卡片', height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-tilt" tabindex="0" data-material-target><div class="c">'+content+'</div></div>','tilt',label,height,ident)

def neumorphic_button(label, *, value='press', active=False, disabled=False, height=None, ident=None):
    return _material('<div class="d-neu"><button class="pad'+(' is-active' if active else '')+'" type="button" data-material-target data-material-toggle data-value="'+escape(str(value),quote=True)+'" aria-pressed="'+str(active).lower()+'"'+(' disabled' if disabled else '')+'>'+escape(label)+'</button></div>','neumorphic',label,height,ident,active=active)

def gradient_text(text, *, label='渐变文字', height=None, ident=None):
    return _material('<div class="d-gt"><b>'+escape(text)+'</b></div>','gradient-text',label,height,ident)

def shine_surface(content, *, trusted_html=False, label='光泽内容', height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-shine"><div class="b">'+content+'</div></div>','shine',label,height,ident)

def clip_reveal(before, after, *, trusted_html=False, label='擦除对照', active=False, height=None, ident=None):
    before=_content(before,trusted_html)
    after=_content(after,trusted_html)
    return _material('<div class="d-clip"><div class="w'+(' is-active' if active else '')+'" tabindex="0" role="button" data-material-target aria-expanded="'+str(active).lower()+'"><div class="base" data-material-face="before">'+_material_copy(before)+'</div><div class="rev" data-material-face="after">'+_material_copy(after)+'</div><div class="tag2">'+escape(label)+'</div></div></div>','clip-reveal',label,height,ident,active=active)

def cursor_surface(content, *, trusted_html=False, label='自定义指针区域', height=None, ident=None):
    content=_content(content,trusted_html)
    return _material('<div class="d-cursor" data-node="d-cursor"><div class="cur" aria-hidden="true"></div><div class="hint3">'+content+'</div></div>','cursor',label,height,ident)

def magnetic_button(label, *, value='open', disabled=False, height=None, ident=None):
    return _material('<div class="d-mag"><button class="m" type="button" data-material-target data-value="'+escape(str(value),quote=True)+'"'+(' disabled' if disabled else '')+'>'+escape(label)+'</button></div>','magnetic',label,height,ident)

def flip_card(front, back, *, trusted_html=False, label='双面内容', active=False, height=None, ident=None):
    front=_content(front,trusted_html)
    back=_content(back,trusted_html)
    return _material('<div class="d-flip"><div class="fc'+(' is-active' if active else '')+'" tabindex="0" role="button" data-material-target aria-expanded="'+str(active).lower()+'"><div class="face f" data-material-face="before">'+front+'</div><div class="face b" data-material-face="after">'+back+'</div></div></div>','flip',label,height,ident,active=active)

def hover_zoom(src, alt, caption, *, active=False, height=None, ident=None):
    image='<img src="'+escape(local_url(src, image=True),quote=True)+'" alt="'+escape(alt,quote=True)+'" loading="lazy">' if src else '<i aria-hidden="true"></i>'
    return _material('<div class="d-zoom"><div class="ph'+(' is-active' if active else '')+'" tabindex="0" role="button" data-material-target aria-expanded="'+str(active).lower()+'">'+image+'<span>'+escape(caption)+'</span></div></div>','hover-zoom',alt,height,ident,active=active)


# B6: actual values/results, using the existing surface and compact-control recipes.
def _feedback(body, kind, label, height, ident, *, data=None, controls=''):
    attrs=_scroll_attrs(ident,'pds-'+kind,label,height,area='feedback')
    values=''.join(' data-'+k+'="'+escape(str(v).lower() if isinstance(v,bool) else str(v),quote=True)+'"' for k,v in (data or {}).items())
    return '<div class="pds-feedback-block" data-pds-feedback="'+kind+'" role="region" tabindex="-1"'+attrs+values+'><div class="pds-feedback">'+body+'</div>'+('<div class="pds-feedback-controls">'+controls+'</div>' if controls else '')+'<p class="pds-copy-status pds-feedback-status" data-feedback-status role="status" hidden></p></div>'

def _finite(value, lower=-9007199254740991, upper=9007199254740991):
    from math import isfinite
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(value) or not lower<=value<=upper:raise ValueError('数值超出有效范围')
    return value

def _boolean(value):
    if not isinstance(value,bool):raise ValueError('状态须为布尔值')
    return value

def _feedback_button(label, attr, *, disabled=False, submit=False, inline=False, result='', kind=''):
    classes='pds-button '+('' if _boolean(inline) else 'pds-button--compact ')+'btn'
    attrs=' disabled' if _boolean(disabled) else ''
    if result:
        attrs+=f' data-pds-result="{escape(result,quote=True)}"'
    body=escape(label)
    if kind:
        attrs+=f' aria-label="{escape(label,quote=True)}"'
        body=f'<span>{body}</span>'
        if kind=='loading':
            body+='<i class="spin" aria-hidden="true"></i>'
        elif kind=='copy':
            body=icon('check','ck pds-checkmark',unit_path=True)+body
    return f'<button class="{classes}" type="{"submit" if submit else "button"}" {attr}{attrs}>{body}</button>'


def count_up(value, label, *, from_value=0, decimals=0, auto=True, height=None, ident=None):
    _finite(value);_finite(from_value)
    if isinstance(decimals,bool) or not isinstance(decimals,int) or not 0<=decimals<=6:raise ValueError('decimals须为0至6')
    return _feedback('<div class="d-count"><div><b data-count-value>'+format(value,',.'+str(decimals)+'f')+'</b><span>'+escape(label)+'</span></div></div>','count-up',label,height,ident,data={'value':value,'from':from_value,'decimals':decimals,'auto':_boolean(auto)})

def skeleton_card(content, *, trusted_html=False, avatar='', label='加载资料', loaded=False, controls=False, height=None, ident=None, control_label='加载'):
    loaded=_boolean(loaded)
    if not _boolean(trusted_html):
        content=escape(content)
        avatar=escape(avatar)
    source=('<div class="real-avatar" aria-hidden="true">'+avatar+'</div>' if avatar else '')+'<div class="real-copy">'+content+'</div>'
    body='<div class="d-sk'+(' done' if loaded else '')+'"'+(' data-simple' if not avatar else '')+'><div class="av shim" aria-hidden="true"></div><div class="lines" aria-hidden="true">'+''.join('<i class="ln shim '+('s ' if i else '')+'w'+str(w)+'"></i>' for i,w in enumerate([70,90,50,80]))+'</div><div class="real" data-skeleton-content'+('' if loaded else ' inert aria-hidden="true"')+'>'+source+'</div></div>'
    return _feedback(body,'skeleton',label,height,ident,data={'loaded':loaded},controls=_feedback_button(control_label,'data-feedback-run') if _boolean(controls) else '')

def confetti_action(label, *, value='submit', disabled=False, height=None, ident=None):
    return _feedback('<div class="d-conf">'+_feedback_button(label,'data-feedback-run',disabled=disabled,inline=True)+'</div>','confetti',label,height,ident,data={'value':value})

def progress_ring(value, *, label='进度', auto=True, controls=False, height=None, ident=None, control_label='跑一次'):
    _finite(value,0,100)
    initial=0 if _boolean(auto) else value
    body='<div class="d-ring" role="progressbar" aria-label="'+escape(label,quote=True)+'" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+str(initial)+'"><svg width="96" height="96" viewBox="0 0 96 96" aria-hidden="true"><circle class="bg" cx="48" cy="48" r="42"></circle><circle class="fg" cx="48" cy="48" r="42"></circle></svg><b>'+str(round(initial))+'%</b></div>'
    return _feedback(body,'progress-ring',label,height,ident,data={'value':value,'auto':_boolean(auto)},controls=_feedback_button(control_label,'data-feedback-replay') if _boolean(controls) else '')

def _feedback_input(label, field, name, value, input_type, required, disabled, *, floating=False):
    if input_type=='search':
        return search_field(label,ident=field,name=name,value=value,placeholder=' ' if floating else label,
                            disabled=disabled,required=required)
    if input_type not in ('text','email','url','tel','password'):
        raise ValueError('不支持的输入类型')
    attrs=_attrs(id=field,type=input_type,name=name,value=value,placeholder=' ' if floating else '')
    attrs+=_flags(required=required,disabled=disabled)
    if not floating:attrs+=' aria-label="'+_label_text(label)+'"'
    return '<input class="pds-input"'+attrs+'>'

def validation_field(label, *, name='email', value='', input_type='email', required=True, disabled=False, visible_label=True, message='邮箱格式不正确', action_label='', height=None, ident=None):
    key=_key(ident,'pds-validation');field=key+'-input';error=key+'-error'
    caption='<label class="pds-label" for="'+field+'">'+_label_text(label)+'</label>' if _boolean(visible_label) else ''
    start='<form class="d-shake" novalidate>' if action_label else '<div class="d-shake">'
    end=(_feedback_button(action_label,'data-field-submit',disabled=disabled,submit=True)+'</form>'
         if action_label else '</div>')
    body=(start+'<div class="field">'+caption+
          _feedback_input(label,field,name,value,input_type,required,disabled)+
          '<span class="err" id="'+error+'" data-field-error aria-live="polite"></span></div>'+
          end)
    return _feedback(body,'validation-field',label,height,key,data={'message':message})

def loading_button(label, *, value='submit', disabled=False, height=None, ident=None, inline=True, result='',
                   success_label='', error_label=''):
    button=_feedback_button(label,'data-feedback-run',disabled=disabled,inline=inline,result=result,kind='loading')
    data={'value':value,**_labels(success=success_label,error=error_label)}
    if inline:
        data['pds-inline']=True
    return _feedback('<div class="d-load">'+button+'</div>','loading-button',label,height,ident,data=data)


def copy_button(text, *, label='复制链接', disabled=False, height=None, ident=None, inline=True,
                success_label='', error_label=''):
    button=_feedback_button(label,'data-feedback-run',disabled=disabled,inline=inline,kind='copy')
    data={'copy-text':text,**_labels(success=success_label,error=error_label)}
    if inline:
        data['pds-inline']=True
    return _feedback('<div class="d-copy">'+button+'</div>','copy-button',label,height,ident,data=data)


def stepper(items, *, index=0, name='step', label='办理步骤', previous_label='上一步', next_label='下一步', controls=False, height=None, ident=None):
    rows=_records(items)
    if not rows or isinstance(index,bool) or not isinstance(index,int) or not 0<=index<len(rows):raise ValueError('步骤或index无效')
    nodes=''.join('<div class="st'+(' on' if i<=index else '')+'" data-value="'+escape(value,quote=True)+'"'+(' aria-current="step"' if i==index else '')+'><b>'+str(i+1)+'</b><span>'+escape(item['label'])+'</span></div>' for i,(value,item) in enumerate(rows))
    actions=((_feedback_button(previous_label,'data-step-previous') if previous_label else '')+_feedback_button(next_label,'data-step-next')) if _boolean(controls) else ''
    return _feedback('<div class="d-step"><div class="track" aria-hidden="true"><i></i></div><div class="nodes">'+nodes+'</div><input type="hidden" name="'+escape(name,quote=True)+'" value="'+escape(rows[index][0],quote=True)+'" data-step-value></div>','stepper',label,height,ident,data={'index':index},controls=actions)

def autocomplete_field(label, items, *, loading_label='', empty_label='', error_label='', name='selection', value='', selected_value='', minimum=2, disabled=False, height=None, ident=None):
    import json
    rows=_records(items)
    if isinstance(minimum,bool) or not isinstance(minimum,int) or not 1<=minimum<=100:raise ValueError('minimum须为1至100')
    key=_key(ident,'pds-autocomplete');data=[{'value':v,'label':item['label'],'disabled':_boolean(item.get('disabled',False))} for v,item in rows]
    source=json.dumps(data,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    body='<div class="d-auto"><div class="ip"><input id="'+key+'-input" role="combobox" aria-label="'+escape(label,quote=True)+'" aria-autocomplete="list" aria-controls="'+key+'-list" aria-expanded="false" value="'+escape(value,quote=True)+'" autocomplete="off"'+(' disabled' if _boolean(disabled) else '')+'></div><ul id="'+key+'-list" role="listbox" hidden></ul><p class="pds-copy-status" data-query-status role="status" hidden></p><input type="hidden" data-auto-value name="'+escape(name,quote=True)+'" value="'+escape(selected_value,quote=True)+'"><script type="application/json" data-auto-items>'+source+'</script></div>'
    return _feedback(body,'autocomplete',label,height,key,data={'minimum':minimum,**_labels(loading=loading_label,empty=empty_label,error=error_label)})

def floating_field(label, *, name='email', value='', input_type='email', required=False, disabled=False, height=None, ident=None):
    key=_key(ident,'pds-floating');field=key+'-input'
    body=('<div class="d-float"><div class="fw">'+
          _feedback_input(label,field,name,value,input_type,required,disabled,floating=True)+
          '<label for="'+field+'">'+_label_text(label)+'</label></div></div>')
    return _feedback(body,'floating-field',label,height,key)

def password_strength(level=0, description='', *, labels=None, next_label='变强一档', label='密码强度', controls=False, height=None, ident=None):
    _finite(level,0,4)
    if not isinstance(level,int):raise ValueError('level须为整数')
    data={'level':level,'description':description}
    if labels is not None:
        if not isinstance(labels,(list,tuple)) or len(labels)!=5 or not all(isinstance(v,str) and v.strip() for v in labels):
            raise ValueError('labels 须为五档强度文案')
        data.update({f'level-{n}':text for n,text in enumerate(labels)})
    current=labels[level] if labels else ('待评估','弱','中','强','很强')[level]
    body='<div class="d-pass" role="meter" aria-label="'+escape(label,quote=True)+'" aria-valuemin="0" aria-valuemax="4" aria-valuenow="'+str(level)+'"><div class="bars" aria-hidden="true"><i></i><i></i><i></i><i></i></div><div class="plabel"><b>'+escape(current)+'</b><span>'+escape(description)+'</span></div>'+(_feedback_button(next_label,'data-strength-next') if _boolean(controls) else '')+'</div>'
    return _feedback(body,'password-strength',label,height,ident,data=data)

def notification_badge(count=0, *, label='通知', maximum=99, disabled=False, height=None, ident=None):
    _finite(count,0);_finite(maximum,1)
    if not isinstance(count,int) or not isinstance(maximum,int):raise ValueError('数量和显示上限须为整数')
    bell='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M6 9a6 6 0 1 1 12 0c0 4 1.5 5.5 2 6H4c.5-.5 2-2 2-6Z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"></path><path d="M10 19a2 2 0 0 0 4 0" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"></path></svg>'
    return _feedback('<div class="d-badge"><button class="bell" type="button" data-badge-action aria-label="'+escape(label,quote=True)+'"'+(' disabled' if _boolean(disabled) else '')+'>'+bell+'<i class="bd" aria-hidden="true"'+(' hidden' if count==0 else '')+'>'+str(count if count<=maximum else str(maximum)+'+')+'</i></button></div>','notification-badge',label,height,ident,data={'count':count,'maximum':maximum,'label':label})

# B7: real compositions and time relationships; original illustrations use the same factories.
def _sequence(body, kind, label, height, ident, *, controls='', data=None):
    attrs=_scroll_attrs(ident,'pds-'+kind,label,height,area='sequence')
    attrs+=''.join(' data-'+k+'="'+escape(str(v).lower() if isinstance(v,bool) else str(v),quote=True)+'"' for k,v in (data or {}).items())
    return '<div class="pds-sequence-block" data-pds-sequence="'+kind+'" role="region"'+attrs+'><div class="pds-sequence"'+(' data-natural' if height is None else '')+'>'+body+'</div>'+('<div class="pds-sequence-controls">'+controls+'</div>' if controls else '')+'</div>'

def _composition_items(items, illustration, *, classes='pds-grid-item'):
    if not isinstance(items,(list,tuple)):raise ValueError('items须为内容列表')
    out=[]
    for item in items:
        height=item.get('height');style=''
        if height is not None:
            _finite(height,1,2400)
            style=' style="min-height:'+str(height)+'px'+(';height:'+str(height)+'px' if illustration else '')+'"'
        tag='i' if illustration else 'div'
        out.append('<'+tag+('' if illustration else f' class="{classes}"')+style+'>'+item.get('content','')+'</'+tag+'>')
    return ''.join(out)

def bento_grid(items, *, layout='lead', trusted_html=False, label='资料网格', height=None, ident=None):
    if layout not in ('lead', 'equal'):raise ValueError('layout 须为 lead 或 equal')
    if not isinstance(items,(list,tuple)):raise ValueError('items 须为列表')
    _boolean(trusted_html)
    rows=[]
    peak=0
    for item in items:
        if isinstance(item,str):item={'content':item}
        if not isinstance(item,dict):raise ValueError('条目须为字符串或对象')
        series=item.get('series')
        if series is None:series=[]
        if not isinstance(series,(list,tuple)):raise ValueError('series 须为非负数值列表')
        for n in series:peak=max(peak,_finite(n,0))
        value=item.get('content','')
        number=isinstance(value,(int,float))
        content=_content(str(_finite(value)) if number else '—' if value is None else value,trusted_html)
        title,note,unit=(_content(item.get(k) or '',False) for k in ('label','note','unit'))
        if title or note or unit or series or number:
            if unit:content+=f'<span class="pds-bento-unit">{unit}</span>'
            content=f'<div class="pds-bento-value">{content}</div>'
            if title:content=f'<span class="pds-bento-label">{title}</span>'+content
            if note:content+=f'<span class="pds-bento-note">{note}</span>'
        rows.append(dict(content=content,height=item.get('height'),series=series))
    for row in rows:
        series=row['series']
        if not series:continue
        values='、'.join(map(str,series))
        bars=''.join(f'<i style="height:{n/(peak or 1):.4%}" title="{n}"></i>' for n in series)
        row['content']+=(f'<div class="pds-bento-series" role="img" aria-label="{values}" '
                         f'style="gap:{.28/len(series):.4%}">{bars}</div>')
    grid=f'--pds-grid-rows:{max(1,len(rows)-1)}' if layout=='lead' else f'--pds-grid-columns:{max(1,min(4,len(rows)))}'
    panels=_composition_items(rows,False,classes='pds-grid-item pds-panel')
    body=f'<div class="d-bento" data-layout="{layout}" style="{grid}">{panels}</div>'
    return _sequence(body,'bento-grid',label,height,ident)

def hairline_grid(items, *, trusted_html=False, label='资料栅格', columns=3, show_lines=False, controls=False, height=None, illustration=False, ident=None):
    items=_content_items(items,trusted_html,strings=True)
    if isinstance(columns,bool) or not isinstance(columns,int) or not 1<=columns<=8:raise ValueError('列数须为1至8')
    body='<div class="d-swiss'+(' on' if _boolean(show_lines) else '')+'"'+(' data-illustration' if _boolean(illustration) else '')+'><div class="blocks" style="--pds-grid-columns:'+str(columns)+'">'+_composition_items(items,illustration)+'</div><div data-grid-lines aria-hidden="true"></div></div>'
    controls=_feedback_button('隐藏网格线' if show_lines else '显示网格线','data-grid-toggle') if _boolean(controls) else ''
    return _sequence(body,'hairline-grid',label,height,ident,controls=controls,data={'lines':show_lines})

def masonry_layout(items, *, trusted_html=False, label='资料瀑布流', columns=4, height=None, illustration=False, ident=None):
    items=_content_items(items,trusted_html,strings=True)
    if isinstance(columns,bool) or not isinstance(columns,int) or not 1<=columns<=8:raise ValueError('列数须为1至8')
    panels=_composition_items(items,_boolean(illustration),classes='pds-grid-item pds-panel')
    return _sequence('<div class="d-mas" style="--pds-grid-columns:'+str(columns)+'"'+(' data-illustration' if illustration else '')+'>'+panels+'</div>','masonry-layout',label,height,ident)

def easing_compare(items, *, trusted_html=False, label='缓动对比', controls=False, height=None, ident=None, control_label='开跑'):
    items=_content_items(items,trusted_html)
    curves={'linear':1,'ease-in-out':2,'quintic-out':3,'back-out':4};rows=[]
    if not isinstance(items,(list,tuple)) or not items:raise ValueError('至少提供一条缓动内容')
    for item in items:
        if not isinstance(item,dict) or item.get('easing') not in curves:raise ValueError('缓动须为linear/ease-in-out/quintic-out/back-out')
        rows.append('<div class="lane l'+str(curves[item['easing']])+'"><div class="nm">'+escape(item.get('label',item['easing']))+'</div><div class="rail"><div class="ball"'+(' data-real-object' if item.get('content') else '')+'>'+item.get('content','')+'</div></div></div>')
    return _sequence('<div class="d-race">'+''.join(rows)+'</div>','easing-compare',label,height,ident,controls=_feedback_button(control_label,'data-sequence-replay') if _boolean(controls) else '')

def spring_drop(content, *, trusted_html=False, label='对象回弹', controls=False, height=None, ident=None, control_label='落下'):
    content=_content(content,trusted_html)
    return _sequence('<div class="d-spring"><div class="ball"'+(' data-real-object' if content else '')+'>'+content+'</div></div>','spring-drop',label,height,ident,controls=_feedback_button(control_label,'data-sequence-replay') if _boolean(controls) else '')

def stagger_reveal(items, *, trusted_html=False, label='内容依次进入', auto=True, controls=False, height=None, illustration=False, ident=None, control_label='重播'):
    items=_content_items(items,trusted_html,strings=True)
    if not isinstance(items,(list,tuple)):raise ValueError('items须为内容列表')
    rows=[]
    for i,item in enumerate(items):
        opacity=item.get('opacity',1);h=item.get('height',50)
        _finite(opacity,0,1)
        _finite(h,0,100)
        tag='i' if _boolean(illustration) else 'div';rows.append('<'+tag+('' if illustration else ' class="pds-stagger-item"')+' style="--i:'+str(i)+';--o:'+str(opacity)+(' ;height:'+str(h)+'%' if illustration else '')+'">'+item.get('content','')+'</'+tag+'>')
    return _sequence('<div class="d-stag"'+(' data-illustration' if illustration else '')+'>'+''.join(rows)+'</div>','stagger-reveal',label,height,ident,controls=_feedback_button(control_label,'data-sequence-replay') if _boolean(controls) else '',data={'auto':_boolean(auto)})

def _sequence_url(value):
    return local_url(value)

def shared_object(src, alt, content, *, trusted_html=False, label='资料详情', opened=False, height=None, ident=None, close_label='关闭详情'):
    content=_content(content,trusted_html)
    key=ident or 'pds-shared-'+uuid4().hex
    image='<img src="'+escape(local_url(src, image=True),quote=True)+'" alt="'+escape(alt,quote=True)+'">' if src else ''
    body='<div class="d-share'+(' open' if _boolean(opened) else '')+'"><div class="detail" id="'+escape(key,quote=True)+'-detail"'+('' if opened else ' inert aria-hidden="true"')+'>'+content+'</div><button class="thumb" type="button" data-share aria-label="'+escape(alt or label,quote=True)+'" aria-expanded="'+str(opened).lower()+'" aria-controls="'+escape(key,quote=True)+'-detail">'+image+'</button><button class="close-shared" type="button" aria-label="'+escape(close_label,quote=True)+'"'+('' if opened else ' inert')+'>'+'×</button></div>'
    return _sequence(body,'shared-object',label,height,key,data={'open':opened})

def text_scramble(text, *, label='文字揭示', auto=True, height=None, ident=None):
    if not isinstance(text,str):raise ValueError('text须为文字')
    return _sequence('<button class="d-scr" type="button" aria-label="'+escape(text,quote=True)+'"><span aria-hidden="true">'+escape(text)+'</span></button>','text-scramble',label,height,ident,data={'text':text,'auto':_boolean(auto)})

def ripple_button(label, *, value='activate', disabled=False, height=None, ident=None):
    return _sequence('<div class="d-ripple"><button type="button" class="r"'+(' disabled' if _boolean(disabled) else '')+'>'+escape(label)+'</button></div>','ripple-button',label,height,ident,data={'value':value})

def masked_lines(lines, *, label='文字蒙版揭示', auto=True, height=None, ident=None):
    if not isinstance(lines,(list,tuple)) or not all(isinstance(s,str) for s in lines):raise ValueError('lines须为文字列表')
    body='<div class="d-rev" role="button" tabindex="0" aria-label="'+escape('，'.join(lines),quote=True)+'">'+''.join('<span><b style="--i:'+str(i)+'">'+escape(s)+'</b></span>' for i,s in enumerate(lines))+'</div>'
    return _sequence(body,'masked-lines',label,height,ident,data={'auto':_boolean(auto)})

def underline_links(items, *, label='资料链接', height=None, ident=None, inline=True):
    if not isinstance(items,(list,tuple)):raise ValueError('items须为链接列表')
    rows=[]
    for item in items:
        if not isinstance(item,dict) or not isinstance(item.get('label'),str):raise ValueError('链接须提供label和href')
        attrs=' target="_blank" rel="noopener"' if item.get('new_tab') else ''
        if item.get('detail'):
            attrs+=' data-detail aria-controls="'+escape(item['detail'],quote=True)+'" aria-expanded="false"'
        symbol=icon(item['symbol']) if item.get('symbol') else ''
        href=escape(_sequence_url(item.get('href')),quote=True)
        rows.append(f'<a class="lk"{attrs} href="{href}">{escape(item["label"])}{symbol}</a>')
    if _boolean(inline):
        key=_key(ident,'pds-underline')
        return (f'<span class="pds-sequence-block" data-pds-sequence="underline-links" id="{key}">'
                '<span class="pds-sequence" data-natural><span class="d-link">'+''.join(rows)+'</span></span></span>')
    return _sequence('<div class="d-link">'+''.join(rows)+'</div>','underline-links',label,height,ident)


def typewriter(text, *, label='逐字文字', auto=True, width=None, steps=None, height=None, ident=None):
    if not isinstance(text,str):raise ValueError('text须为文字')
    if width is not None:
        _finite(width,1,4000)
    if steps is not None and (isinstance(steps,bool) or not isinstance(steps,int) or not 1<=steps<=4000):raise ValueError('steps须为1至4000')
    return _sequence('<div class="d-type"><button class="tw" type="button" aria-label="'+escape(text,quote=True)+'"><span aria-hidden="true">'+escape(text)+'</span></button></div>','typewriter',label,height,ident,data={'text':text,'auto':_boolean(auto),'text-width':width or 0,'steps':steps or 0})


def empty_state(message, *, action='', href=''):
    """A quiet result, optionally with a real way back. Do not invent filler."""
    if bool(action)!=bool(href):raise ValueError('恢复入口需同时提供 action 和 href')
    link=('<div class="pds-page-actions"><a href="'+escape(local_url(href))+'"><span data-pds-sweep>'+
          _label_text(action)+'</span></a></div>') if action else ''
    return '<div class="pds-empty-state"><span role="status">'+_label_text(message)+'</span>'+link+'</div>'

def progress(label, value, *, max=100, ident=''):
    if _finite(max)<=0:raise ValueError('进度上限须大于零')
    attrs=_attrs(id=ident,max=max,value=_finite(value,0,max))
    return _labelled(label,'<progress class="pds-progress"'+attrs+'></progress>')

def _trail(label, items, kind, current):
    _require_items(items,'label')
    if type(current) is not int or not 0<=current<len(items):
        raise ValueError('请提供有效的当前项索引，从 0 开始')
    rows=[]
    for index,item in enumerate(items):
        text=_label_text(item['label'])
        if index==current:
            body='<span aria-current="page">'+text+'</span>'
        else:
            href=escape(local_url(item.get('href')))
            body='<a href="'+href+'"><span data-pds-sweep>'+text+'</span></a>'
        rows.append('<li>'+body+'</li>')
    return '<nav aria-label="'+_label_text(label)+'"><ol class="pds-'+kind+'">'+''.join(rows)+'</ol></nav>'

def breadcrumb(items, *, label='当前位置'):
    _require_items(items,'label')
    return _trail(label,items,'breadcrumb',len(items)-1)

def pagination(items, *, current, label='分页'):
    """The caller supplies the visible page window and real local destinations."""
    return _trail(label,items,'pagination',current)

def page_navigation(items, *, label='项目导航', extra_class='', sliding=False):
    """Shared page navigation; native links and explicit current-page semantics."""
    _require_items(items,'href','label')
    links=[]
    for item in items:
        href=_sequence_url(item['href'])
        current=item.get('current',False)
        if current not in (False,True,'page','location'):raise ValueError('无效当前导航状态')
        attr=' aria-current="'+('page' if current is True else current)+'"' if current else ''
        links.append('<a'+(' data-value="'+escape(href,quote=True)+'"' if sliding else '')+' href="'+escape(href,quote=True)+'"'+attr+(' target="_blank" rel="noopener"' if item.get('new_tab') else '')+'>'+escape(str(item['label']))+'</a>')
    return '<nav class="pds-page-nav'+(' pds-tabs' if sliding else '')+(' '+escape(extra_class,quote=True) if extra_class else '')+'"'+(' data-pds-selection="navigation"' if sliding else '')+' aria-label="'+escape(label,quote=True)+'">'+('<i data-indicator aria-hidden="true"></i>' if sliding else '')+''.join(links)+'</nav>'


def page_header(items, *, home='#pds-home', brand='个人设计系统', theme_group='', search=None):
    """Quiet site chrome; native navigation stays shared and task content remains local."""
    picker = '<div data-pds-theme-picker="'+escape(theme_group,quote=True)+'"></div>'
    return '<header class="pds-site-header"'+(' id="pds-home"' if home=='#pds-home' else '')+'><div class="pds-site-header-inner"><div class="pds-site-identity"><a class="pds-site-brand" href="'+escape(_sequence_url(home),quote=True)+'">'+icon('layers')+'<span>'+escape(brand)+'</span></a>'+picker+'</div>'+(search_field(**search) if search else '')+page_navigation(items,sliding=True)+'</div></header>'


def page_intro(title, description, *, eyebrow='', meta=''):
    """One static title and a bounded reading line; metadata is secondary."""
    return '<header class="pds-page-intro">'+('<p class="pds-eyebrow">'+escape(eyebrow)+'</p>' if eyebrow else '')+'<h1>'+escape(title)+'</h1><p class="pds-page-lead">'+escape(description)+'</p>'+('<p class="pds-page-meta">'+escape(meta)+'</p>' if meta else '')+'</header>'


def select_control(options=(), *, label, ident='', name='', selected=None, disabled=False):
    """Native form state and shared chevron. Effect 08 enhances the open list on mount."""
    attrs=' class="pds-select" aria-label="'+_label_text(label)+'"'
    if ident:attrs+=' id="'+escape(ident,quote=True)+'"'
    if name:attrs+=' name="'+escape(name,quote=True)+'"'
    if _boolean(disabled):attrs+=' disabled'
    rows=[]
    for i,item in enumerate(options,1):
        if isinstance(item,dict) and not {'label','value'}<=item.keys():
            raise ValueError(f'第 {i} 个选项须提供 label 和 value')
        value,text=(str(item['value']),str(item['label'])) if isinstance(item,dict) else (str(item),str(item))
        chosen=' selected' if selected is not None and value==str(selected) else ''
        locked=' disabled' if isinstance(item,dict) and _boolean(item.get('disabled',False)) else ''
        rows.append('<option value="'+escape(value,quote=True)+'"'+chosen+locked+'>'+escape(text)+'</option>')
    return '<span class="pds-select-wrap"><select'+attrs+'>'+''.join(rows)+'</select>'+icon('chevron','pds-icon pds-select-chevron')+'</span>'
