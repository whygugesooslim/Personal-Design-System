"""Advisory checks on literal markup. Browser observations are always separate."""
from collections import defaultdict
from html.parser import HTMLParser
import hashlib
import json
import re

from pds_local import inside


def stamp(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()[:24]


# Each entry has a concrete predicate below. Everything else needs a real page.
STATIC = {
    'U01': '贴边面板缺少统一裁切的容器',
    'U02': '浮层与对应触发器未放在同一定位容器内，或目标 ID 不一致',
    'U04': '长按触发器缺少独立按钮',
    'U09': '十项交错示例的末项延迟发生挤压',
    'U10': '勾线缺少路径或圆头描边',
    'U14': '刷新内容或图标缺失',
    'U15': '视差背景层缺失',
    'U16': '界面颜色参数为绿色或偏绿灰，核对是否为明确指定的例外',
    'U17': 'data-pds-result 未指向有效的提示或状态区域',
    'U19': '灯箱缺少承载区',
    'U20': '抽屉缺少统一裁切的容器',
    'U22': '悬浮操作缺少动作列',
    'U27': '标签页和滑动导航应共用一条指示线',
    'U28': '原生单选缺少共用外框或箭头',
    'U30': '标题被显式断成多行',
    'U31': '图文轻按钮未标记下划线扫过的文字范围',
    'U32': '局部控件高度与项目基准不同，请复核同排外高',
    'U33': '开关缺少原生输入、胶囊轨道或圆钮',
    'U34': '搜索缺少共用结构、图标或清空按钮',
    'U35': '分段控件应共用一个滑动底板',
    'U41': '会让内容图完全失去色彩，请切换主题，对照原图并核对图表的分类用色',
    'U42': '基准库应提供陶土浅色和深色，默认浅色',
    'U44': '轻提示缺少提示面、消息或倒计时线',
    'U46': '排序行缺少键盘焦点入口',
}


def channels(root):
    def read(name):
        return inside(root, root/'source'/name).read_text(encoding='utf-8')
    cases = {item['id'] for item in json.loads(read('lessons.json'))['feedbackRecords']}
    geometry = set(re.findall(r"""['"](U\d+)['"]""", read('check-geometry.js')))
    return {key: [name for name, ids in (('check', STATIC), ('checkGeometry', geometry), ('manual', cases))
                  if key in ids] for key in sorted(cases | geometry | STATIC.keys())}


VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
IGNORE = {'script', 'style', 'template', 'pre', 'code', 'noscript'}
HIDDEN = re.compile(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b', re.I)


class Node:
    def __init__(self, tag, attrs, parent, line):
        self.tag, self.a, self.parent, self.line = tag, attrs, parent, line
        self.classes = set(attrs.get('class', '').split())
        self.children = []
        self.skip = tag in IGNORE or bool(parent and parent.skip)
        self.hidden = (bool(parent and parent.hidden) or 'hidden' in attrs or 'inert' in attrs
                       or attrs.get('aria-hidden') == 'true' or bool(HIDDEN.search(attrs.get('style', ''))))
        self.root = 'pds' in self.classes and 'data-pds-project' in attrs
        self.owner = attrs['data-pds-project'] if self.root else parent.owner if parent else None

    def find(self, name):
        return next((c for c in self.children if name in c.a or name in c.classes), None)

    def where(self):
        return '#'+self.a['id'][:90] if self.a.get('id') else f'{self.tag} (第 {self.line} 行)'

    def control(self):
        if self.hidden or self.tag == 'input' and self.a.get('type', '').lower() == 'hidden':
            return False
        return (self.tag in ('button', 'input', 'textarea', 'select', 'summary') or
                self.tag == 'a' and 'href' in self.a or self.a.get('contenteditable') in ('', 'true') or
                self.a.get('role') in ('button', 'checkbox', 'combobox', 'link', 'menuitem', 'radio',
                                       'slider', 'switch', 'tab', 'textbox'))


class Markup(HTMLParser):
    """Shared by the catalog builder and the link checker."""
    def __init__(self):
        super().__init__()
        self.stack, self.nodes = [], []

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        node = Node(tag, {k: v or '' for k, v in attrs}, parent, self.getpos()[0])
        if tag not in VOID:
            self.stack.append(node)
        if not node.skip:
            self.nodes.append(node)
            if parent:
                parent.children.append(node)
        return node

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break


VISUAL_NOTE = ('整页交付时简述预期、第一眼看到的具体内容和比较结果，说明据此保留或调整了什么。'
               '在正常尺寸的完整视口比较主体本身和全页最抢眼的其他内容，等权时看有无一项意外突出。'
               '仅打开截图不算比较。未比较须注明“视觉主次未验证”。')


class Review:
    def __init__(self, index):
        self.index = index
        self.ran, self.warnings, self.manual = set(), [], defaultdict(dict)

    def observe(self, file, at, *codes):
        for code in codes:
            self.manual[code].setdefault(file, at)

    def check(self, code, file, at, valid, reason=None):
        self.ran.add(code)
        if not valid:
            info = self.index[code]
            self.warnings.append(dict(id=code, rule=info['rule'], file=file, at=at,
                                      reason=reason or STATIC[code], fix=info['fix']))

    def result(self):
        manual = []
        for code, targets in sorted(self.manual.items()):
            file = next(iter(targets))
            action = dict(id=code, file=file, at=targets[file], check=self.index[code]['check'])
            if len(targets) > 1:
                action['pages'] = list(targets)
            manual.append(action)
        result = dict(level='static-only')
        if manual:
            result['remaining'] = '静态检查未验证外观和操作。首次按 manual 实测，局部修改只查受影响处。'
        result.update(ran=sorted(self.ran), warnings=self.warnings, manual=manual)
        return result


# Only component markers qualify. Do not infer intent from button text, IDs or prose.
OBSERVE = {
    'data-pds-anchor': ('U29',), 'data-pds-anchor=dropdown': ('U28',),
    'data-pds-overlay': ('U29',), 'data-pds-overlay=command': ('U03',),
    'data-pds-overlay=drawer': ('U39',), 'data-pds-scroll-header': ('U05',),
    'data-pds-material=neumorphic': ('U06',), 'data-pds-material=gradient-text': ('U07',),
    'data-pds-material=cursor': ('U08',), 'data-pds-sequence=stagger-reveal': ('U09',),
    'data-pds-swipe': ('U11',), 'data-pds-feedback=copy-button': ('U12',),
    'data-pds-feedback=password-strength': ('U13',), 'data-pds-feedback=loading-button': ('U17',),
    'data-pds-material=elevation': ('U21',), 'data-pds-sequence=text-scramble': ('U23',),
    'data-pds-photo-grid': ('U25',), 'data-pds-selection=navigation': ('U26',),
    'data-pds-sweep': ('U31',), 'data-pds-theme-picker': ('U35',),
    'data-pds-feedback=stepper': ('U36',), 'data-pds-feedback=count-up': ('U38',),
    'data-pds-sidebar': ('U39', 'U51'), 'data-pds-side=right': ('U49',),
    'data-pds-table': ('U47', 'U50', 'U51'), 'data-pds-title-list': ('U50', 'U51'),
}


def content_image(node):
    if node.tag not in ('img', 'svg', 'canvas', 'image') and node.a.get('role') != 'img':
        return False
    return not ('data-icon' in node.a or re.search(r'\b(icon|checkmark|chevron)\b', node.a.get('class', ''), re.I)
                or node.tag == 'svg' and any(c.tag == 'use' for c in node.children))


def components(review, file, nodes, *, observe, materials):
    targets = {n.a['id']: n.a for n in nodes if n.a.get('id')}
    for n in nodes:
        a, tag, parent = n.a, n.tag, n.parent
        at = n.where()

        def watch(*codes):
            if observe:
                review.observe(file, at, *codes)

        def check(code, valid, reason=None):
            review.check(code, file, at, valid, reason)
            watch(code)

        if observe:
            for key, value in a.items():
                if key.startswith('data-pds-'):
                    watch(*OBSERVE.get(key, ()), *OBSERVE.get(key+'='+value, ()))
            if content_image(n):
                watch('U41')
            if tag in ('select', 'textarea', 'input') and n.control():
                watch('U11', 'U32')
            if 'pds-button' in n.classes:
                watch('U32', 'U43')
                if 'pds-button--quiet' not in n.classes:
                    watch('U40')
            if 'data-row-select' in a or 'data-select-all' in a or tag == 'input' and a.get('type') == 'checkbox':
                row = n.parent
                while row and 'data-pds-table' not in row.a:
                    row = row.parent
                if row or 'data-row-select' in a or 'data-select-all' in a:
                    watch('U37', 'U38', 'U52')
        if 'data-pds-result' in a:
            target = targets.get(a['data-pds-result'], {})
            check('U17', 'data-pds-toast' in target or target.get('role') in ('status', 'alert')
                  or target.get('aria-live') in ('polite', 'assertive'))
        if 'data-pds-toast' in a:
            face = (n.find('pds-toast-viewport') or n).find('data-toast-surface')
            check('U44', face and face.find('data-toast-message') and face.find('pds-toast-progress'))
        if 'data-pds-anchor' in a:
            button, panel = n.find('data-anchor-trigger'), n.find('data-anchor-panel')
            check('U02', button and panel and button.a.get('aria-controls', panel.a.get('id')) == panel.a.get('id'))
            if a['data-pds-anchor'] == 'press':
                check('U04', button and button.tag == 'button')
        overlay = a.get('data-pds-overlay')
        if overlay in ('sheet', 'drawer', 'lightbox'):
            check({'sheet': 'U01', 'drawer': 'U20', 'lightbox': 'U19'}[overlay], n.find('pds-overlay-viewport'))
        if 'data-pds-refresh' in a:
            check('U14', n.find('pds-refresh-content') and n.find('pds-refresh-spinner'))
        if 'data-pds-parallax' in a:
            check('U15', n.find('pds-parallax-layers'))
        if 'data-pds-fab' in a:
            check('U22', n.find('data-fab-actions'))
        if 'pds-reorder-item' in n.classes and parent and 'data-pds-reorder' in parent.a:
            check('U46', 'tabindex' in a or tag == 'button')
        if tag == 'svg' and 'pds-checkmark' in n.classes:
            check('U10', a.get('stroke-linecap') == 'round' and any(c.a.get('d') for c in n.children))
        if tag == 'select' and 'multiple' not in a and a.get('size', '1') in ('', '0', '1'):
            valid = ('pds-select' in n.classes and parent and 'pds-select-wrap' in parent.classes
                     and parent.find('pds-select-chevron'))
            if valid and materials is not None and 'effect-08' not in materials:
                check('U28', False, '项目未选用下拉菜单（08），核对单选展开和收起操作。')
            else:
                check('U28', valid)
        if tag == 'input' and a.get('type', '').lower() == 'search':
            check('U34', parent and 'pds-search' in parent.classes and 'data-pds-search' in parent.a
                  and parent.find('data-search-clear') and parent.find('pds-icon'))
        if 'pds-switch' in n.classes:
            track = n.find('pds-switch-track')
            check('U33', track and any(c.tag == 'i' for c in track.children)
                  and any(c.tag == 'input' and c.a.get('type') == 'checkbox' for c in n.children))
            watch('U21')
        elif a.get('role') == 'switch' and not (parent and 'pds-switch' in parent.classes):
            check('U33', False)
        selection = a.get('data-pds-selection')
        if selection in ('segment', 'tabs', 'navigation'):
            check('U35' if selection == 'segment' else 'U27', sum('data-indicator' in c.a for c in n.children) == 1)
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6') or 'pds-title' in n.classes or a.get('role') == 'heading':
            check('U30', all(c.tag != 'br' for c in n.children))
        if ('pds-button--quiet' in n.classes
                and not a.keys() & {'aria-pressed', 'data-pds-option', 'data-pds-copy', 'data-feedback-run'}
                and any(c.tag == 'svg' for c in n.children) and any(c.tag == 'span' for c in n.children)):
            check('U31', n.find('data-pds-sweep') or n.find('lk'))


def flat_rules(text):
    """Only unconditional declarations. Leave the cascade, media queries and nesting to the browser."""
    start = depth = 0
    for match in re.finditer(r"""(["'])(?:\\.|(?!\1).)*\1|[{}]""", text):
        if match[0] == '{':
            if not depth:
                selector = text[start:match.start()].rsplit(';', 1)[-1].strip()
                start = match.end()
            depth += 1
        elif match[0] == '}' and depth:
            depth -= 1
            if not depth:
                block = text[start:match.start()]
                start = match.end()
                if not selector.startswith('@') and '{' not in block:
                    yield selector, block


THEME = re.compile(r"""(html|body|:root|\.pds)?\[data-(?:pds-)?theme(?:\s*=\s*["']?[\w-]+["']?)?\](?:\s+(\S+))?""")
COLOR_FILTER = re.compile(r'(?<!\S)(grayscale|saturate)\(\s*(?:([+-]?(?:\d*\.)?\d+(?:e[+-]?\d+)?)(%?))?\s*\)(?!\S)')
MONO = re.compile(r'黑白|单色|灰度|图标|\b(icon|disabled|mono(?:chrome)?|gr[ae]yscale|black[- ](?:and[- ])?white|bw)\b', re.I)


def image_scopes(nodes, project):
    """Only literal tags, IDs and classes on a content image or its ancestors."""
    scopes = set()
    for node in nodes:
        if (project and node.owner != project) or not content_image(node):
            continue
        targets = {':root', 'html', 'body'}
        while node:
            a = node.a
            labels = ' '.join(a.get(k, '') for k in ('id', 'class', 'alt', 'aria-label', 'title'))
            if (node.tag == 'button' or 'disabled' in a or a.get('aria-disabled') == 'true'
                    or 'hidden' in a or HIDDEN.search(a.get('style', ''))
                    or MONO.search(labels) or 'data-icon' in a
                    or node.tag == 'svg' and any(a.get(k, '').strip().lower() == 'currentcolor' for k in ('fill','stroke'))):
                break
            targets.add(node.tag)
            for name in node.classes:
                targets.update(('.'+name, node.tag+'.'+name))
            if a.get('id'):
                targets.update(('#'+a['id'], node.tag+'#'+a['id']))
            node = node.parent
        else:
            scopes.update(targets)
    return scopes


def image_filter(review, file, selector, value, targets):
    if not targets or '(' in selector or 'var(' in value:
        return
    for name in map(str.strip, selector.split(',')):
        theme = THEME.fullmatch(name)
        if name not in targets and not (theme and all(t in targets for t in theme.groups() if t)):
            continue
        for match in COLOR_FILTER.finditer(value):
            effect, amount, percent = match.groups()
            ratio = float(amount or 1) / (100 if percent else 1)
            full = ratio == (1 if effect == 'grayscale' else 0)
            review.check('U41', file, name[:120], not full, match[0]+' '+STATIC['U41'])
            if full:
                break
        return


def literal_color(value):
    if not isinstance(value, str) or not re.fullmatch(r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})', value):
        return None
    digits = value[1:].lower()
    if len(digits) < 5:
        digits = ''.join(c*2 for c in digits)
    return digits if len(digits) == 8 else digits+'ff'


def search_fills(system, config):
    """Only compare a literal fill if every applicable mode has a known literal."""
    key = 'search-fill'
    if config.get('theme') == 'neutral':  # The 2.x search control was always white.
        return {'ffffffff'}
    default = system['tokens'].get(key, {}).get('value', '#fff')
    palette = config.get('palette', {}).get(key, {})
    return {literal_color(palette.get(mode, config.get('tokens', {}).get(key, theme['tokens'].get(key, default))))
            for mode, theme in system['themes'].items()}


def styles(review, site, pages, system, config):
    """Check a few literal overrides, never attempt to reproduce browser style resolution."""
    default = system['tokens']['button-height']['value']
    # An older project's density may no longer exist in the checking library.
    density = system['project']['densities'].get(config.get('density', 'comfortable'))
    height = config.get('tokens', {}).get('button-height')
    if config and height is None:
        if density is None:
            site.deferred.add('当前库未收录项目密度，已跳过 U32 的控件高度比较。请在项目页面实测同排外高。')
        else:
            height = density.get('button-height', default)
    fills = search_fills(system, config)
    geometry = []
    images = defaultdict(set)
    for page in pages:
        targets = image_scopes(site.docs[page].nodes, config.get('id'))
        for path in site.reachable([page], 'styles'):
            images[path].update(targets)
    for path, doc in sorted(site.docs.items()):
        if path in site.protected or not doc.css_blocks or path not in pages and path.suffix.lower() != '.css':
            continue
        file = path.relative_to(site.root).as_posix()
        for block in doc.css_blocks:
            for selector, body in flat_rules(block):
                scopes = re.findall(r"""\[data-pds-project=["']?([\w-]+)""", selector)
                if scopes and config.get('id') and config['id'] not in scopes:
                    continue
                names = {part.strip() for part in selector.split(',')}
                fields = []
                for decl in body.split(';'):
                    key, _, value = decl.partition(':')
                    key, value = key.strip(), value.split('!')[0].strip().lower()
                    if key.lower() in ('filter', '-webkit-filter'):
                        # An inline style without an ID is recorded under its bare tag.
                        if (selector.isalpha() and any(n.tag == selector and n.a.get('style') == body for n in doc.nodes)
                                and sum(n.tag == selector for n in doc.nodes) > 1):
                            continue
                        image_filter(review, file, selector, value, images[path])
                        continue
                    px = re.fullmatch(r'(?:\d+(?:\.\d+)?px|0)', value)
                    if key == '--pds-button-height' and height and px:
                        code, valid, reason = 'U32', value in (height, default), None
                    elif height and names & {'.pds-button', '.pds-field', '.pds-input', '.pds-select'} and key in ('height', 'block-size') and px:
                        code, valid, reason = 'U32', value == height, None
                    elif '.pds-switch-track' in names and key in ('width', 'height', 'inline-size', 'block-size') and px:
                        code, valid, reason = 'U33', False, '开关轨道使用固定尺寸，请核对能否随控件高度缩放'
                    elif (names & {'.pds-search', '[data-pds-search]'} and key in ('background', 'background-color')
                          and None not in fills and literal_color(value)):
                        code, valid, reason = 'U34', literal_color(value) in fills, '搜索底色与项目色板不符，请按模式核对 search-fill'
                    else:
                        continue
                    review.check(code, file, selector[:120], valid, reason)
                    if not valid:
                        fields.append(key)
                if fields:
                    geometry.append(dict(file=file, selector=selector[:120], properties=sorted(fields)))
    return geometry


def palette(review, tokens, system, file, mode=''):
    for key, value in tokens.items():
        digits = literal_color(value)
        if system['tokens'].get(key, {}).get('kind') != 'color' or not digits or not digits.endswith('ff'):
            continue
        r, g, b = (int(digits[i:i+2], 16) for i in (0, 2, 4))
        review.check('U16', file, f'{key}.{mode}' if mode else key, g <= max(r, b)+1)


def audit(site, pages, base, system, config, *, library=False, sample_pages=()):
    review = Review(system['feedback'])
    project = config.get('id') if config else None
    coverage = {}
    if library:
        name = (base/'system.json').relative_to(site.root).as_posix()
        review.check('U42', name, 'themes', set(system['themes']) == {'clay', 'dark'}
                     and system['project']['theme'] == 'clay')
        palette(review, {k: v['value'] for k, v in system['tokens'].items()}, system, name)
        for mode, theme in system['themes'].items():
            palette(review, theme['tokens'], system, name, mode)
        motion = system['motion']
        review.check('U09', name, 'stagger', 0 < motion['staggerGap'] * 9 <= motion['staggerCap'])
    elif config:
        colors = config.get('palette', {})
        palette(review, {k: v for k, v in config.get('tokens', {}).items()
                         if not system['themes'].keys() <= colors.get(k, {}).keys()}, system, 'design/project.json')
        for mode in system['themes']:
            palette(review, {k: v[mode] for k, v in colors.items() if mode in v}, system, 'design/project.json', mode)
    for page in pages:
        file = page.relative_to(site.root).as_posix()
        doc = site.docs[page]
        nodes = [n for n in doc.nodes if project is None or n.owner == project]
        if not library:
            coverage[file] = dict(controls=sum(n.control() for n in nodes))
            if project:
                coverage[file]['roots'] = sum(n.root for n in nodes)
                if doc.dynamic or site.profile == 'host' and not coverage[file]['controls']:
                    review.observe(file, '动态挂载', 'U45')
        observe = not library or page in sample_pages
        if observe:
            review.observe(file, '页面', 'U24', 'U42')
            if library:
                review.observe(file, '样板', 'U18')
                if page.parent.name == '动效演示台-v1':
                    review.observe(file, '资料栏', 'U48')
        components(review, file, nodes, observe=observe, materials=config['materials'] if project else None)
    if not library:
        geometry = styles(review, site, pages, system, config or {})
    result = review.result()
    if not library:
        result.update(staticCoverage=coverage, geometryReview=geometry)
    return result
