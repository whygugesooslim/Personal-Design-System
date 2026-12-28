"""Evidence-based, incremental design review. No browser or Git dependency."""
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from types import FunctionType
from urllib.parse import unquote, urlsplit
import ast
import colorsys
import hashlib
import json
import re
import time

from pds_local import inside, write
from pds_motion import actions, inspect_actions
from project import PREVIEW_FILES, script_body

CACHE = 'pds-review.json'
MAX_CACHE = 256 * 1024
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
IGNORE = {'script','style','template','pre','code','noscript'}


def stamp(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',',':')).encode()).hexdigest()[:24]


def source_rules(filename):
    """Index the original rules once per review, ignoring positions, comments and formatting."""
    try:
        tree=ast.parse(Path(filename).read_bytes())
    except (OSError,SyntaxError,ValueError):
        return {}
    rules=defaultdict(list)
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.Lambda)):
            decorators=getattr(node,'decorator_list',None)
            rules[decorators[0].lineno if decorators else node.lineno].append(node)
    return rules


def logic(probe, memo):
    """Follow referenced local helpers, including those inside comprehensions."""
    code=probe.__code__
    if code in memo:
        return memo[code]
    path=code.co_filename
    if path not in memo:
        memo[path]=source_rules(path)
    nodes=memo[path].get(code.co_firstlineno,())
    if len(nodes)!=1:
        return None  # Unavailable or ambiguous source: always run the probe.
    node=nodes[0]
    digest=memo[code]=stamp(ast.dump(node))
    names={n.id for n in ast.walk(node) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load)}
    helpers=[]
    for name in sorted(names):
        value=probe.__globals__.get(name)
        if isinstance(value,FunctionType) and value.__module__ in {__name__,'pds_motion',probe.__module__}:
            dependency=logic(value,memo)
            if dependency is None:
                memo[code]=None
                return None
            helpers.append((name,dependency,value.__defaults__))
        elif isinstance(value,re.Pattern):
            helpers.append((name,value.pattern,value.flags))
    memo[code]=stamp([digest,helpers]) if helpers else digest
    return memo[code]


def channels(root):
    """The references in executable checks also drive the case index."""
    def ids(name):
        code=inside(root,root/name).read_text(encoding='utf-8')
        return set(re.findall(r"""['"](U\d{2,})['"]""",code))
    static, browser = ids('pds_review.py') | ids('pds_motion.py'), ids('source/check-geometry.js')
    return {i:[label for label, group in (('check',static),('checkGeometry',browser)) if i in group]
            for i in static | browser}


class Review:
    def __init__(self, root, index):
        self.root, self.index = root, index
        self.samples = defaultdict(list)
        self.manual = defaultdict(dict)
        self.pages = {}
        self.controls = defaultdict(set)
        self.labelled_buttons = defaultdict(set)
        self.geometry = []

    def add(self, code, path, at, value, probe, *, observe=False):
        file = path.relative_to(self.root).as_posix()
        self.samples[code].append((file,at,value,probe))
        if observe:
            self.manual[code].setdefault(file,at)

    def run(self, full=False, cache=CACHE):
        # Store only signatures and diagnostics. Never keep page text, URLs or form values.
        path = self.root/'tmp/check'/cache if cache else None
        previous, prior_pages, note = {}, {}, None
        try:
            if path is not None:
                inside(self.root,path)
            if (path is not None and not full and path.is_file() and path.stat().st_size <= MAX_CACHE
                    and time.time()-path.stat().st_mtime <= 7*86400):
                saved = json.loads(path.read_text(encoding='utf-8'))
                if (isinstance(saved,dict) and saved.get('format') == 1 and isinstance(saved.get('cases'),dict)
                        and isinstance(saved.get('pages'),dict)):
                    previous = saved['cases']
                    prior_pages = saved['pages']
        except (OSError, ValueError):
            note = '无法复用上次结果，已重新检查。'
        # Case probes only see selected properties. A changed cascade or callback
        # can still affect a page even when every static probe is reusable.
        changes = {}
        if previous:
            for file,inputs in self.pages.items():
                prior = prior_pages.get(stamp(file))
                changed = [k for k,v in inputs.items() if not isinstance(prior,dict) or prior.get(k)!=v]
                if changed:
                    changes[file] = changed
        state, ran, alerts, manual, memo = {}, [], [], [], {}
        for code in sorted(self.index.keys() | self.samples.keys()):
            info = self.index.get(code,{})
            items = self.samples.get(code,[])
            rules=[(f,at,v,logic(p,memo),p.__defaults__) for f,at,v,p in items] if path else []
            targets=self.manual.get(code,{})
            pages=[f for f in targets if f in self.pages]
            scripts=[(f,self.pages[f]['script']) for f in pages]
            key=stamp([info,rules,scripts]) if path and all(row[3] for row in rules) else None
            last = previous.get(code)
            if (key and isinstance(last,dict) and last.get('stamp')==key and
                isinstance(last.get('findings'),list) and all(isinstance(m,dict) and
                set(m)=={'file','at','reason'} and all(isinstance(v,str) for v in m.values())
                for m in last['findings'])):
                findings = last['findings']
            else:
                findings = []
                if items or (isinstance(last,dict) and last.get('used')):
                    ran.append(code)
                for file,at,value,probe in items:
                    reason = probe(value)
                    if reason:
                        item = dict(file=file,at=at,reason=reason)
                        if item not in findings:
                            findings.append(item)
            # Rebuild the action list from current targets, including on cache hits.
            # A static warning or a second invocation cannot establish a user action.
            if targets and info:
                file=next((f for f in pages if f in changes and code in ran),next(iter(targets)))
                action=dict(id=code,file=file,at=targets[file],check=info['check'])
                if len(pages)>1:
                    action['pages']=pages
                manual.append(action)
            state[code] = dict(stamp=key,used=bool(items),findings=findings)
            for m in findings:
                alerts.append(dict(id=code,rule=info.get('rule',''),**m,
                                   fix=info.get('fix','补齐同编号的案例与复查方法')))
        data = json.dumps(dict(format=1,cases=state,pages={stamp(f):v for f,v in self.pages.items()}),
                          ensure_ascii=False,separators=(',',':'))
        try:
            if path is None:
                pass  # Embedded projects do not own a host's tmp/ directory.
            elif len(data.encode()) <= MAX_CACHE:
                inside(self.root,path)
                path.parent.mkdir(parents=True,exist_ok=True)
                write(self.root,path,data)
                if time.time()-path.stat().st_mtime > 86400 and path.stat().st_nlink == 1:
                    inside(self.root,path).touch()
            else:
                note = '自检摘要过大，本轮结果未缓存。'
        except (OSError,ValueError):
            note = '无法写入本项目的自检缓存，本轮结果仍有效。'
        result = dict(level='static-only',mode='full' if full or not previous else 'affected' if ran or changes else 'unchanged',
                      ran=ran, reused=sum(x['used'] for k,x in state.items() if k not in ran),
                      warnings=alerts, manual=manual, pageReview=changes)
        if note:
            result['notice']=note
        return result


def problem(condition, message):
    return message if condition else ''


class Markup(HTMLParser):
    """Collect component-local inputs. Script payloads and snippets are not live controls."""
    def __init__(self):
        super().__init__()
        self.stack, self.nodes = [], []

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        node = Node(tag,dict((k,v or '') for k,v in attrs),parent)
        if tag not in VOID:
            self.stack.append(node)
        if node.skip:
            return
        if parent:
            parent.children.append(node)
        self.nodes.append(node)

    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i].tag==tag:
                del self.stack[i:]
                break

    def handle_data(self,text):
        if self.stack and not self.stack[-1].skip and text.strip():
            self.stack[-1].text.append(text.strip()[:120])


class Node:
    def __init__(self,tag,a,parent):
        self.tag,self.a,self.parent = tag,a,parent
        self.classes = set(a.get('class','').split())
        self.skip = tag in IGNORE or bool(parent and parent.skip)
        self.children,self.text = [],[]

    def has(self,name):
        return name in self.a or name in self.classes

    def ancestor(self,name):
        n = self.parent
        while n:
            if n.has(name):
                return n
            n = n.parent

    def find(self,name):
        return next((n for n in self.children if n.has(name)),None)

    def contains(self,name):
        return self.has(name) or any(c.contains(name) for c in self.children)

    def label(self):
        return ''.join(self.text)+''.join(n.label() for n in self.children if n.tag!='svg')

    def selectors(self):
        names={self.tag,*('.'+c for c in self.classes)}
        if self.a.get('id'):
            names.add('#'+self.a['id'])
        return frozenset(names)

    def where(self):
        if self.a.get('id'):
            return '#'+self.a['id'][:90]
        part = self.tag+''.join('.'+v for v in sorted(self.classes)[:2])
        n=self.parent
        while n:
            if n.a.get('id'):
                return ('#'+n.a['id']+' '+part)[:114]
            n=n.parent
        return part[:114]


PANEL = re.compile(r'\b(?:aside|complementary|(?:detail|right)[-_]?(?:bar|panel|rail|pane)|inspector)\b',re.I)
COLLECTION = re.compile(r'\b(?:list|grid|row|cards?|table|tbody|tr|dialog|detail|toolbar|filters?|results?)\b',re.I)
CURRENT = re.compile(r"""\[(?:aria-(?:current|pressed|selected)|data-active)\s*=\s*["']?(?:true|page)["']?\s*\]|\.(?:is-)?(?:current|selected|active)\b""",re.I)


def layout_inputs(sample, n):
    """Only schedule measurements. Markup alone cannot establish visual density."""
    a=n.a
    names=' '.join((n.tag,a.get('class',''),a.get('id',''),a.get('role','')))
    def shape():
        return [stamp(a.get('style','')),len(n.children),stamp(n.label())]
    if (not n.has('data-pds-sidebar') or a.get('data-pds-side')=='right') and PANEL.search(names) and a.get('role')!='navigation':
        # Only changes to visible neighbours can crowd an otherwise unchanged sidebar.
        peers = [stamp([p.a,p.label(),len(p.children)]) for p in (n.parent.children if n.parent else [])
                 if p is not n and p.tag not in ('nav','aside','header','footer','script','style','template')
                 and 'hidden' not in p.a and not p.has('data-pds-sidebar')]
        sample('U49',[shape(),peers],lambda _: '',True)
    if (n.tag=='tr' and 'data-id' in a and n.ancestor('pds-table')) or n.has('data-pds-option'):
        sample('U51',[n.has('data-pds-sweep-row'),n.contains('data-pds-sweep'),n.contains('lk')],lambda _: '',True)
    if n.has('data-pds-feedback') or n.has('data-pds-sequence'):
        sample('U50',[shape(),a.get('data-pds-feedback'),a.get('data-pds-sequence')],lambda _: '',True)
    if COLLECTION.search(names) or n.tag in ('ol','ul','dl'):
        sample('U50',shape(),lambda _: '',True)
    states=('aria-current','aria-pressed','aria-selected','data-active')
    if (n.has('data-pds-sidebar') or n.has('data-pds-title-list') or n.tag=='nav'
            or a.get('role') in ('navigation','listbox') or 'aria-current' in a
            or (any(k in a for k in states) and (n.ancestor('data-pds-sidebar') or n.ancestor('data-pds-title-list')))):
        sample('U51',[sorted(n.classes),[a.get(k) for k in states],stamp(a.get('style',''))],lambda _: '',True)


def attributes(review, path, doc, navigation, business, images, *, require_scope=True):
    for n in doc.nodes:
        tag,a,at = n.tag,n.a,n.where()
        def sample(code,value,test,watch=False):
            review.add(code,path,at,value,test,observe=business and watch)
        if business:
            layout_inputs(sample,n)
            if n.has('pds-button') and not n.has('pds-button--quiet') and 'disabled' not in a and a.get('aria-disabled')!='true':
                sample('U40',sorted(n.classes),lambda _: '',True)
            if n.has('data-pds-theme-picker'):
                sample('U35','theme',lambda _: '',True)
            if tag=='td' and n.has('number') and n.ancestor('pds-table'):
                sample('U47',stamp(n.label()),lambda _: '',True)
            if tag=='select' or tag=='input' and a.get('type','text') in ('text','search'):
                sample('U11',tag,lambda _: '',True)
        if tag=='button' or n.has('pds-button') or a.get('role')=='button':
            label=n.label().strip()
            if label and (len(label)>1 or any(c.tag=='svg' for c in n.children)):
                chain=[]
                parent=n
                while parent:
                    chain.append(parent.selectors())
                    parent=parent.parent
                review.labelled_buttons[path].add(tuple(chain))
                sample('U43',[sorted(chain[0]),stamp(label)],lambda _: '')
        if n.has('data-pds-photo-grid'):
            sample('U25','photo-grid',lambda _: '',True)
        if n.has('data-pds-toast'):
            holder=n.find('pds-toast-viewport') or n
            face=holder.find('data-toast-surface')
            bar=face and face.find('pds-toast-progress')
            sample('U44',[a.get('data-duration'),bool(face and face.find('data-toast-message') and bar)],
                   lambda v:problem(not v[1],'轻提示（09）缺少提示面、消息或倒计时线，请复用 toast 结构'),True)
        if n.has('pds-button--quiet') and n.label().strip() and not any(n.has(k) for k in
                ('aria-pressed','data-pds-option','data-pds-copy','data-feedback-run','disabled')) and a.get('aria-disabled')!='true':
            sample('U31',not n.children or n.contains('data-pds-sweep') or n.contains('lk'),
                   lambda v:problem(not v,'图文轻按钮未标记下划线扫过（47）的范围，请只标记标签，避开图标和快捷键'),True)
        if n.has('data-pds-sweep'):
            sample('U31','sweep',lambda _: '',True)
        if a.get('id'):
            # Reuse the component type when a stylesheet addresses it only by ID.
            kinds={'.'+c for c in n.classes if c.startswith('pds-')}
            kinds.update('['+k+']' for k in ('data-indicator','data-pds-selection','data-search-clear',
                         'data-step-next','data-step-previous','data-pds-sidebar','data-pds-photo-row','data-pds-photo-grid') if k in a)
            if tag=='textarea':
                kinds.discard('.pds-input')
            if tag=='input' and a.get('type')=='search':
                kinds.add('.pds-search')
            if n.has('data-search-clear'):
                kinds.add('.pds-button')
            if kinds:
                review.controls[a['id']].update(kinds)
        if n.has('data-pds-anchor'):
            t,p = n.find('data-anchor-trigger'), n.find('data-anchor-panel')
            sample('U02',[t is not None,p is not None,t and t.a.get('aria-controls'),p and p.a.get('id')],
                   lambda v:problem(not all(v[:2]) or v[2] and v[2]!=v[3],'浮层和对应触发器未在同一定位容器内'))
            if a['data-pds-anchor']=='press':
                sample('U04',t.tag if t else '',lambda v:problem(v!='button','长按触发器缺少独立按钮'),True)
        if n.has('data-pds-command'):
            sample('U03',bool(re.search(r'(?<![a-z])esc(?:ape)?(?![a-z])',n.label(),re.I)),
                   lambda v:problem(v,'命令面板仍有常驻 Esc 提示'))
        if n.has('data-pds-scroll-header'):
            sample('U05',bool(re.search(r'向下滚动|下滑查看|\bscroll(?: down)?\b',n.label(),re.I)),
                   lambda v:problem(v,'滚动头部有常识性滚动提示'))
        if n.has('data-pds-overlay') or n.has('data-pds-anchor') or n.has('data-pds-fab'):
            sample('U29',a.get('data-pds-overlay') or a.get('data-pds-anchor') or 'fab',lambda _: '',True)
            if a.get('data-pds-overlay')=='drawer':
                sample('U39','drawer',lambda _: '',True)
        if n.has('data-pds-lightbox'):
            sample('U19',bool(n.find('pds-overlay-viewport')),lambda v:problem(not v,'灯箱缺少承载区'),True)
            if sum(child.has('data-lightbox-index') for child in n.children)>1:
                sample('U19',n.contains('data-lightbox-prev') and n.contains('data-lightbox-next'),
                       lambda v:problem(not v,'多图灯箱缺少内部翻页入口，核对方向键和首尾状态'))
        if a.get('data-pds-overlay') in ('sheet','drawer'):
            sample('U01' if a['data-pds-overlay']=='sheet' else 'U20',bool(n.find('pds-overlay-viewport')),
                   lambda v:problem(not v,'贴边面板缺少统一裁切的容器'))
        if a.get('data-pds-feedback')=='copy-button':
            sample('U12',stamp([n.label(),a.get('data-copy-text')]),lambda _: '',True)
        if n.has('ref-component'):
            sample('U25',bool(n.find('pds-reference-preview')),lambda v:problem(not v,'材料行缺少实际预览，请复查空位'))
        if n.has('pds-switch') and n.parent:
            sample('U21',sum(child.has('pds-switch') for child in n.parent.children),lambda _: '')
        if n.has('data-pds-swipe'):
            sample('U11',True,lambda _: '',True)
        if n.has('data-pds-reorder'):
            rows=[k for k in n.children if k.has('pds-reorder-item')]
            sample('U46',all('tabindex' in k.a or k.tag=='button' for k in rows),
                   lambda v:problem(not v,'排序行无法接收键盘焦点'),True)
        if n.has('data-pds-refresh'):
            sample('U14',bool(n.find('pds-refresh-content') and n.find('pds-refresh-spinner')),
                   lambda v:problem(not v,'刷新内容或图标缺失'),True)
        if n.has('data-pds-parallax'):
            sample('U15',bool(n.find('pds-parallax-layers')),lambda v:problem(not v,'视差背景层缺失'),True)
        if n.has('data-pds-fab'):
            sample('U22',bool(n.find('data-fab-actions')),lambda v:problem(not v,'悬浮操作缺少动作列'),True)
        if a.get('data-pds-material')=='cursor':
            sample('U08',True,lambda _: '',True)
        if a.get('data-pds-sequence')=='text-scramble':
            sample('U23',stamp(a.get('data-text','')),lambda _: '',True)
        if n.has('pds-checkmark') and tag=='svg':
            path_d=next((child.a.get('d','') for child in n.children if child.tag=='path'),'')
            sample('U10',[a.get('stroke-linecap'),path_d],lambda v:problem(v[0]!='round' or not v[1],'勾线缺少共用路径或圆头描边'))
        if n.has('pds-page-nav'):
            links=[v for v in n.children if v.tag=='a']
            if any(v.a.get('href','').split('#')[0] for v in links):
                def destination(href):
                    parsed=urlsplit(href)
                    if parsed.scheme or parsed.netloc or parsed.path.startswith('/'):
                        return href
                    return str((path.parent/unquote(parsed.path)).resolve().relative_to(review.root))
                targets=[(v.label(),destination(v.a.get('href',''))) for v in links]
                brand=next((v.label() for v in doc.nodes if v.has('pds-site-brand')),'')
                navigation.append((path,at,brand,targets,sum('aria-current' in v.a for v in links)))
                sample('U27',a.get('data-pds-selection')=='navigation' and n.find('data-indicator') is not None,
                       lambda v:problem(not v,'跨页导航缺少共用滑动指示条'),True)
        if tag=='select' and 'multiple' not in a and a.get('size','1') in ('','0','1'):
            sample('U28',n.has('pds-select') and bool(n.parent and n.parent.has('pds-select-wrap') and n.parent.find('pds-select-chevron')),
                   lambda v:problem(not v,'原生下拉未保留共用箭头和独立内缩'),True)
        if n.has('data-anchor-trigger') and n.contains('pds-select-chevron'):
            sample('U28',a.get('aria-haspopup')=='menu' and a.get('aria-expanded') in ('true','false') and
                   bool(n.find('pds-select-chevron') and n.parent and n.parent.a.get('data-pds-anchor')=='dropdown'),
                   lambda v:problem(not v,'带箭头的操作菜单需用下拉菜单（08）的触发结构和 aria-expanded'),True)
        elif (tag=='button' and n.has('data-anchor-trigger') and n.parent and
              n.parent.a.get('data-pds-anchor')=='dropdown' and n.label().strip() and
              not any(c.tag in ('svg','img') or c.a.get('role')=='img' for c in n.children)):
            sample('U28',False,lambda _: '纯文字下拉菜单缺少开合箭头，请用 render dropdown',True)
        if tag in ('h1','h2','h3','h4','h5','h6') or n.has('pds-title') or a.get('role')=='heading':
            sample('U30',[any(k.tag=='br' for k in n.children),stamp(n.label())],
                   lambda v:problem(v[0],'标题被显式断成多行'))
        if tag=='a' and (set(a.get('rel','').split()) & {'next','prev'} or
                         (not n.ancestor('data-pds-title-list') and any(
                             re.match(r'^\s*[上下]一(?:篇|文章)',label) for label in (n.label(),a.get('aria-label',''))))):
            sample('U31',n.contains('lk') or n.contains('data-pds-sweep') or bool(n.ancestor('d-link')),
                   lambda v:problem(not v,'篇章链接未发现下划线扫过（47）的结构'))
        if n.has('data-pds-selection') and a['data-pds-selection']=='segment':
            sample('U35',bool(n.find('data-indicator')),lambda v:problem(not v,'分段未使用滑动底板'),True)
        if n.has('data-step-next') or n.has('data-step-previous'):
            sample('U36',bool(n.ancestor('pds-feedback') or n.ancestor('d-step')),lambda v:problem(v,'步骤按钮挤进了步骤展示面'))
        if n.has('pds-anchor-preview') and n.contains('data-anchor-trigger') and not (
                n.has('pds-anchor-preview--tooltip') or n.has('pds-anchor-preview--press')):
            sample('U36',bool(n.find('stage') and n.find('pds-demo-controls')),lambda v:problem(
                not v,'锚点演示须分开预览区和下方操作行，与同排卡片对齐'))
        if n.has('pds-switch') or a.get('role')=='switch':
            if n.has('pds-switch'):
                track=n.find('pds-switch-track')
                sample('U33',bool(track and any(v.tag=='i' for v in track.children) and any(v.tag=='input' for v in n.children)),
                       lambda v:problem(not v,'开关缺少原生输入、胶囊轨道或圆钮'))
            elif n.ancestor('pds-switch') is None:
                sample('U33',False,lambda v:problem(not v,'独立开关未使用共用结构，需复核轨道与点击区'))
        if tag=='input' and a.get('type','').lower()=='search':
            p=n.parent
            sample('U34',bool(p and p.has('pds-search') and p.has('data-pds-search') and p.find('data-search-clear') and p.find('pds-icon')),
                   lambda v:problem(not v,'搜索缺少白底共用结构、图标或清空按钮'))
        if n.has('data-pds-sidebar'):
            sample('U39',bool(re.search('拖动(此处|边界|侧栏)|拖拽调宽',n.label())),
                   lambda v:problem(v,'常驻侧栏出现了可见拖动说明'),True)
        elif tag=='aside' and n.classes & {'sidebar','side-bar','pds-sidebar','left-rail','right-rail','right-sidebar'}:
            sample('U39',bool(n.ancestor('data-pds-sidebar')),lambda v:problem(not v,'疑似常驻侧栏未接入拖边调宽'))
        if n.has('pds-demo') and business:
            sample('U17',a.get('data-material',''),lambda _: '业务页面直接嵌入了演示舞台')
        if tag=='img' and (any(re.search(r'(hero|cover|banner|masthead)',v,re.I) for v in n.classes) or a.get('fetchpriority')=='high'):
            src=urlsplit(a.get('src',''))
            # Use the same validated, web-root-aware target as the link graph.
            asset=images.get(a.get('src'))
            # A replacement image can keep the same name. No image or data URL in the cache.
            signature=hashlib.sha256(asset.read_bytes()).hexdigest() if asset and asset.is_file() else ''
            sample('U41',[src.path.lower().endswith('.svg') or src.path.startswith('image/svg+xml'),stamp(a.get('src')),signature],
                   lambda v:problem(v[0],'主图使用矢量文件，请核对是否为临时示意图'),True)
        if a.get('data-pds-feedback')=='count-up':
            label=' '.join(a.get(key,'') for key in ('aria-label','id','class'))
            sample('U38',label[:100],lambda v:problem(re.search(r'搜索|筛选|勾选|已选|选中|search|filter|selected|checked',v,re.I),
                                                      '即时结果计数使用了滚动数字'))
        if tag=='main':
            sample('U24',bool(n.children or n.text),lambda v:problem(not v,'静态主区为空，请确认渲染后的内容与恢复路径'))
        if require_scope and tag=='body' and (business or n.has('pds')):
            sample('U17',any(v.has('data-pds-project') and v.has('pds') for v in doc.nodes),
                   lambda v:problem(not v,'真实页面缺少共用样式作用域'))


# Extract actual colour literals, not ID selectors, comments, strings or embedded images.
PAINT = re.compile(r"""#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?)\([^()]*\)|\b(?:green|lime|seagreen|darkgreen|lightgreen|forestgreen|teal|mediumseagreen|springgreen|limegreen)\b""",re.I)
QUOTED = re.compile(r"""url\([^)]*\)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""",re.I)
COLORS = re.compile(r'color|background|fill|shadow|border|outline|stroke|gradient|^--',re.I)


def rgb(literal):
    c=literal.strip().lower()
    if c.startswith('#'):
        s=c[1:]
        if len(s) in (3,4):
            s=''.join(i*2 for i in s)
        if len(s) not in (6,8) or len(s)==8 and s[6:]=='00':
            return None
        return tuple(int(s[i:i+2],16) for i in (0,2,4))
    if '(' not in c:
        return (0,128,0) if c!='teal' else (0,128,128)
    tokens=re.split(r'[\s,/]+',c[c.index('(')+1:-1].strip())
    try:
        if len(tokens) not in (3,4) or len(tokens)==4 and float(tokens[3].rstrip('%'))<=0:
            return None
        if c.startswith('rgb'):
            return tuple(round(float(v.rstrip('%'))*(2.55 if '%' in v else 1)) for v in tokens[:3])
        h,s,l=tokens[:3]
        return tuple(round(v*255) for v in colorsys.hls_to_rgb(float(h.removesuffix('deg'))%360/360,
                     float(l.rstrip('%'))/100,float(s.rstrip('%'))/100))
    except (ValueError,OverflowError):
        return None


def tint(literals, neutral=False):
    for token in literals:
        color=rgb(token)
        if color:
            r,g,b=color
            if neutral and max(color)-min(color)>3:
                return '中性浮雕的阴影含有色偏 '+token
            if not neutral and (g>max(r,b)+1 or g==b and g>r+5):
                return '界面存在绿色或偏绿灰 '+token+'，核对是否为用户指定'


def paint(review,path,at,values):
    literals = sorted({v.lower() for k,x in values.items() if COLORS.search(k)
                       for v in PAINT.findall(QUOTED.sub('',x))})
    if literals:
        review.add('U16',path,at,literals,tint)
        if 'd-neu' in at or any('neumorphic' in k for k in values):
            shadows = [s for k,x in values.items() if 'neumorphic' in k or k=='box-shadow' for s in PAINT.findall(x)]
            if shadows:
                review.add('U06',path,at,shadows,lambda x:tint(x,True))


CONTROL = re.compile(r'\.pds-(?:content-segment|segment|switch(?:-track)?|button|field|search|input|select|tabs)(?![\w-])|\[data-(?:indicator|pds-theme-picker|pds-selection|pds-search|search-clear|pds-option)\b')
GEOMETRY = re.compile(r'(?:min-|max-)?(?:height|block-size)|border(?:-[\w-]+)?-radius|corner-shape|padding(?:-[\w-]+)?|translate|top|bottom|left|inset|background(?:-color)?')
TRACK = re.compile(r'(?:min-|max-)?width|inline-size|block-size|scale|transform')
TOKEN_CASE = { '--pds-'+k:code for code,keys in {
    'U28':'field-pad-x',
    'U32':'button-height field-height field-shell-height tabs-height segment-height radius-control selection-inset corner-profile corner-factor corner-inner corner-control',
    'U33':'switch-width switch-height switch-inset switch-off', 'U34':'search-line',
    'U35':'control-track stage', 'U37':'checked hover soft', 'U39':'rail rail-cap'
}.items() for k in keys.split() }


def button_width(review,path,selector,props):
    # Only infer a square constraint for a matching text button. The browser
    # resolves the cascade, complex selectors and actual glyph widths.
    widths=('width','inline-size','max-width','max-inline-size','flex-basis')
    sizes={k:v for k,v in props.items() if k in (*widths,'min-width','padding-inline','gap')}
    if not sizes or not review.labelled_buttons:
        return
    groups=review.labelled_buttons
    candidates=[groups[path]] if path.suffix in ('.html','.htm') else groups.values()
    def matches(chain,parts):
        parents=iter(chain[1:])
        return parts[0]<=chain[0] and all(any(p<=ancestor for ancestor in parents) for p in parts[1:])
    for part in selector.split(','):
        if not part.strip() or not re.fullmatch(r'[\s\w.#-]+',part):
            continue
        parts=[set(re.findall(r'^[\w-]+|[.#][\w-]+',item)) for item in reversed(part.split())]
        if any(matches(chain,parts) for group in candidates for chain in group):
            review.add('U43',path,selector.strip()[:120],sizes,lambda v,keys=widths:problem(
                any(v.get(k) in ('var(--pds-button-height)','42px') for k in keys),
                '带文字的按钮使用图标按钮的固定宽度，检查图文是否超出点击区'))
            break


def split_selectors(text):
    parts=[]; depth=start=0
    for token in re.finditer(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[][(),]''',text):
        char=token[0]
        if char in '([': depth+=1
        elif char in ')]': depth=max(0,depth-1)
        elif char==',' and not depth:
            parts.append(text[start:token.start()].strip()); start=token.end()
    parts.append(text[start:].strip())
    return [p for p in parts if p]


def css_rules(text):
    """Yield (selector, props, at_stack) for style rules, including @media/@container and CSS nesting."""
    clean=re.sub(r"""(?:/\*[\s\S]*?\*/)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""",
                 lambda m:'' if m[0].startswith('/*') else m[0],text)
    skip_at=('@keyframes','@-webkit-keyframes','@font-face','@property','@page','@counter-style')
    def combine(parent, child):
        if not parent:
            return child
        out=[]
        for p in split_selectors(parent):
            for c in split_selectors(child):
                out.append(c.replace('&',p) if '&' in c else f'{p} {c}')
        return ', '.join(out)
    stack=[['root','',[]]]
    buf=[]; i=0; n=len(clean); paren=0
    while i<n:
        ch=clean[i]
        if ch in '"\'':
            j=i+1
            while j<n:
                if clean[j]=='\\': j+=2; continue
                if clean[j]==ch: j+=1; break
                j+=1
            buf.append(clean[i:j]); i=j; continue
        if ch in '([': paren+=1; buf.append(ch)
        elif ch in ')]': paren=max(0,paren-1); buf.append(ch)
        elif ch==';' and not paren:
            stmt=''.join(buf).strip(); buf.clear()
            if stack[-1][0] in {'rule','at'} and ':' in stmt and not stmt.startswith('@'):
                stack[-1][2].append(stmt)
        elif ch=='{' and not paren:
            head=''.join(buf).strip(); buf.clear()
            if stack[-1][0]=='skip':
                stack.append(['skip','',[]])
            elif head.startswith('@'):
                kind='skip' if head.lower().startswith(skip_at) else 'at'
                stack.append([kind,head,[]])
            else:
                parent=next((f[1] for f in reversed(stack) if f[0]=='rule'),'')
                stack.append(['rule',combine(parent,head),[]])
        elif ch=='}' and not paren:
            stmt=''.join(buf).strip(); buf.clear()
            if stack[-1][0] in {'rule','at'} and ':' in stmt and not stmt.startswith('@'):
                stack[-1][2].append(stmt)
            if len(stack)>1:
                kind,head,decls=stack.pop()
                if kind in {'rule','at'} and decls:
                    at_stack=tuple(f[1] for f in stack if f[0]=='at')
                    if kind=='at':
                        at_stack+=(head,)
                        head=next((f[1] for f in reversed(stack) if f[0]=='rule'),'')
                        if not head:
                            i+=1
                            continue
                    props={}
                    for item in decls:
                        k,_,v=item.partition(':')
                        key=k.strip().lower()
                        if re.fullmatch(r'[\w-]+',key):
                            props[key]=v.strip().replace('!important','').strip()
                    if props:
                        yield head,props,at_stack
        else:
            buf.append(ch)
        i+=1


def current_style(data):
    """Pair the selected fill with its own edge, never a different state or breakpoint."""
    row,marks=data
    def filled(style):
        color=style.get('background-color',style.get('background',''))
        return color not in ('','none','transparent') and not re.fullmatch(r'rgba\([^)]*,\s*0\)',color)
    if not filled(row):
        return ''
    edge=any(re.match(r'^[1-5]px\s+solid\b',v) and 'transparent' not in v
             for k,v in row.items() if k.startswith('border-'))
    for mark in marks:
        if (mark.get('content') in ('""',"''") and mark.get('position')=='absolute' and filled(mark)
                and re.fullmatch(r'[1-5]px',mark.get('width','')) and mark.get('opacity')!='0'
                and mark.get('display')!='none' and mark.get('visibility')!='hidden'
                and any(mark.get(side) in ('0','0px') for side in ('left','right','inset-inline-start','inset-inline-end'))
                and (re.fullmatch(r'(?:[1-9]\d+)(?:px|%)',mark.get('height','')) or {'top','bottom'}<=mark.keys())):
            edge=True
    return problem(edge,'选中样式同时声明底色和竖边，请核对是否表达同一状态')


def css_key(text):
    """Normalise common minifier spellings without removing descendant combinators."""
    text=re.sub(r'::(after|before|first-letter|first-line)\b',r':\1',text)
    text=re.sub(r'=(["\'])([\w-]+)\1\]',r'=\2]',text)
    text=re.sub(r'(?<![\w.])0\.(?=\d)','.',text)
    text=re.sub(r'#([a-f\d])\1([a-f\d])\2([a-f\d])\3\b',r'#\1\2\3',text,flags=re.I)
    return re.sub(r'\s*([,>~+])\s*',r'\1',text)


def bundled_styles(text):
    # Match only declarations already validated against design/index.css. Count copies
    # so a later override, even under the very same scoped selector, still gets checked.
    return Counter((css_key(selector),tuple(map(css_key,groups)),k,css_key(v))
                   for selector,props,groups in css_rules(text) for k,v in props.items())


def css(review,path,blocks,*,motion_only=False,baseline=None,project=None):
    selections=defaultdict(dict)
    for text in blocks:
        for raw_selector,props,at_stack in css_rules(text):
            # Forced palettes replace shadows and fills. Do not flag their visible outlines as theme drift.
            if any(re.search(r'forced-colors\s*:\s*active',a,re.I) for a in at_stack):
                continue
            # Bundlers can put two projects' palette rules into one CSS asset.
            # Only skip rules whose every selector names a different project.
            if project and 'data-pds-project' in raw_selector and all(
                    (match:=re.match(r'^\.pds\[data-pds-project=([\w-]+)\]',css_key(part)))
                    and match[1]!=project for part in split_selectors(raw_selector)):
                continue
            if baseline is not None and 'data-pds-project' in raw_selector:
                scope=css_key(raw_selector),tuple(map(css_key,at_stack))
                for key,value in list(props.items()):
                    item=(*scope,key,css_key(value))
                    if baseline[item]:
                        baseline[item]-=1
                        del props[key]
                if not props:
                    continue
            selector=raw_selector
            at=selector.strip()[:120]
            # An ancestor ID or pseudo-element does not give the target the parent's geometry.
            for ident in re.findall(r'#([\w-]+)(?=(?:[.:\w-]+)?\s*(?:,|$))',re.sub(r'::[\w-]+',' *',selector)):
                if ident in review.controls:
                    selector+=' '+''.join(sorted(review.controls[ident]))
            def check(code,keys,probe,*,observe=False):
                relevant={k:v for k,v in props.items() if k in keys}
                if relevant:
                    review.add(code,path,at,relevant,probe,observe=observe)
            if path.name=='catalog.css' and raw_selector.strip()=='#inspector':
                check('U48',('position','width','grid-area','grid-column','grid-row',
                             '--pds-panel-width','--pds-panel-min','--pds-panel-max'),
                      lambda d:problem(d.get('position') in ('absolute','fixed'),
                                       '非模态资料栏脱离布局，请复查预览遮挡和键盘焦点'))
            if path.name=='catalog.css' and re.search(r'#cards|\.lab-card|\.pds-demo|\.stage',selector):
                check('U36',('display','grid-row','grid-template-rows','min-height','height','align-self'),lambda _: '')
            if '.pds-table' in selector and re.search(r'\.number\b',selector):
                check('U47',('white-space','font-size','width','padding-inline'),
                      lambda d:problem(d.get('white-space') in ('normal','pre-wrap','break-spaces'),
                                       '编号列允许断行，请核对最宽编号'))
            if (any(re.search(r'^@media\b.*min-width',a,re.I) for a in at_stack)
                    and 'data-density' not in selector and ('body.pds' in selector or '.pds-table' in selector)):
                check('U47',('--row-h','--font','font-size','--pds-table-pad-y'),
                      lambda d:problem('--row-h' in d and bool({'--font','font-size'} & d.keys()),
                                       '宽屏断点同时改变字号和行高，请检查编号和用户选定的密度'))
            if '[data-pds-photo-row]' in selector or '[data-pds-photo-grid]' in selector:
                check('U25',('flex-wrap','flex-flow','display','gap','row-gap','column-gap','grid-template-columns'),
                      lambda d,row='[data-pds-photo-row]' in selector:problem(
                          row and 'wrap' in (d.get('flex-wrap','')+' '+d.get('flex-flow','')).split(),
                          '照片已分行，排内再自动换行可能导致错位，请在相邻窗口宽度复查'))
            if re.search(r'\.lk\b|\.d-link\b|\[data-pds-sweep\b|\.pds-button--quiet\b|\[rel=.?(?:next|prev)\b|[.#][\w-]*(?:next|continue)[\w-]*:hover',selector):
                check('U31',('text-decoration','text-decoration-line'),lambda d:problem(
                    any('underline' in v for v in d.values()),'普通下划线会覆盖或叠加链接扫线'))
            if '.pds-toast-progress' in selector and 'reduced' not in selector and not any('reduced-motion' in a for a in at_stack):
                check('U44',('height','display','opacity','visibility','background','background-color'),lambda d:problem(
                    d.get('display')=='none' or d.get('visibility')=='hidden' or d.get('opacity')=='0' or
                    re.fullmatch(r'(?:0|1)px|0',d.get('height','')) or
                    d.get('background-color',d.get('background')) in ('transparent','var(--pds-ink)','var(--pds-accent)'),
                    '倒计时线可能过细、隐藏或对比不足，请在真实提示打开时检查'))
            if re.search(r'\.pds-select-chevron\b',selector):
                check('U28',('inset-inline-end','right','left','pointer-events'),lambda d:problem(
                    any(v in ('0','0px') for k,v in d.items() if k!='pointer-events') or
                    d.get('pointer-events')=='auto','下拉箭头可能贴边或遮挡点击'))
                if 'reduced' not in selector and not any('reduced-motion' in a for a in at_stack):
                    check('U28',('transition','transition-duration','transition-property'),lambda d:problem(
                        any(v in ('none','0','0s','0ms') for v in d.values()),
                        '下拉箭头的开合过渡被关闭，请检查 08'))
                if re.search(r'\[(?:aria-expanded|data-open)=["\']?true',selector):
                    check('U28',('transform','rotate'),lambda d:problem(
                        any(v in ('none','0','0deg','rotate(0deg)') for v in d.values()),
                        '下拉展开时箭头未转向，请检查 08'))
            if motion_only:
                continue
            if PANEL.search(selector) or ('U49' in review.manual and
                    ('grid-template-columns' in props or COLLECTION.search(selector) or re.search(r'\bmain\b',selector))):
                check('U49',('grid-template-columns','display','position','width','inline-size',
                             'height','min-height','min-width','flex','flex-basis','max-width','overflow',
                             'overflow-x','text-overflow','white-space'),lambda _: '')
            if COLLECTION.search(selector) or re.search(r'pds-(feedback|sequence)\b',selector):
                check('U50',('background','background-color','border','--pds-feedback-height','--pds-sequence-height','gap','row-gap','padding','font','font-size','line-height','height','width',
                             'max-width','min-height','grid-template-columns','white-space','overflow'),lambda _: '')
            if CURRENT.search(raw_selector) or '::before' in raw_selector or '::after' in raw_selector:
                for part in split_selectors(raw_selector):
                    if re.search(r':(?:focus|hover|active|not\()|\b(?:checkbox|multiselectable|tablist|table|tr|td)\b',part):
                        continue
                    if CURRENT.search(part) or part.endswith(('::before','::after')):
                        selections[at_stack,part].update({k:v for k,v in props.items() if k in (
                            'background','background-color','border-left','border-inline-start','border-right',
                            'border-inline-end','box-shadow','opacity','position','width','height','top','bottom',
                            'left','right','inset-inline-start','inset-inline-end','content','transform','display','visibility')})
            button_width(review,path,raw_selector,props)
            paint(review,path,at,props)
            names=props.keys() & TOKEN_CASE.keys()
            for key in sorted(names):
                review.add(TOKEN_CASE[key],path,at,[key,props[key]],lambda v:'局部改写 '+v[0]+'，请核对项目共用参数')
            if CONTROL.search(selector):
                names.update(k for k in props if GEOMETRY.fullmatch(k))
            if '.pds-switch-track' in selector:
                names.update(k for k in props if TRACK.fullmatch(k))
            if names:
                review.geometry.append(dict(file=path.relative_to(review.root).as_posix(),selector=at,properties=sorted(names)))
            if re.search(r'\.pds-switch(?:-track)?(?![\w-])',selector):
                check('U33',('width','height','min-width','max-width','max-height','inline-size','block-size','border-radius','corner-shape','transform','scale','min-height','inset'),
                      lambda d:problem(any('px' in v or 'scale(' in v or v=='squircle' for v in d.values()),'局部改写开关几何，核对可见尺寸与实际点击区'))
            if re.search(r'\.pds-switch-track\s*$',selector) and ':checked' not in selector:
                check('U33',('background','background-color'),lambda d:problem(any('var(--pds-switch-off)' not in v for v in d.values()),
                      '关闭轨道直接复用 switch-off，避免在页面另配底色'))
            if 'data-pds-theme-picker' in raw_selector and any(
                    re.search(r'\[data-pds-theme-picker\b[^]]*\].*[\s>]button$',part) for part in split_selectors(raw_selector)):
                check('U35',('width','inline-size'),lambda d:problem(
                    any(v in ('auto','fit-content','max-content','min-content') for v in d.values()),
                    '主题色点按文字撑宽可能拉扁圆形滑块。试用空的 data-pds-theme-picker，切换后核对两端落位'))
            if re.search(r'\.pds-(?:content-)?segment\b|\[data-(?:indicator|pds-selection)\b',selector):
                check('U35',('background','background-color','translate','inset','padding','border-radius','corner-shape'),
                      lambda d:problem(d.get('background') in ('transparent','none','var(--pds-stage)') or
                          d.get('translate')=='none','分段的底板、层次或等距内缩可能失效'))
                if re.search(r'\.thumb\b|\[data-indicator\]',selector):
                    check('U35',('box-shadow','outline','border','border-width'),lambda d:problem(any(
                        ('inset' in v if k=='box-shadow' else v not in ('0','none','0px') and 'transparent' not in v)
                        for k,v in d.items()),'常规分段底板不加描边，强制配色标记放入对应媒体查询'))
            if re.search(r'\.pds-(?:field|search)\b|\[data-pds-search\]|\[type=.?(?:search)\b',selector):
                if re.search(r'\.pds-search\b|\[data-pds-search\]|:has\(>input\[type=search\]\)',selector) and not re.search(r':hover|:focus|[ >]input\b|\.pds-button',selector.replace('>input[type=search]','')):
                    check('U34',('border','border-color'),lambda d:problem(any('var(--pds-search-line)' not in v for v in d.values()),
                          '搜索框静息边线应复用 search-line'))
                check('U34',('background','background-color'),lambda d:problem(any(
                    v.lower() not in ('#fff','#ffffff','white','var(--pds-field-surface)') for v in d.values()),
                    '输入外框存在局部底色，搜索在两个主题下均应为白底'))
            if re.search(r'\.pds-(?:button|field|input|select|tabs|segment|content-segment)\b',selector):
                check('U32',('height','min-height','max-height','block-size','min-block-size','max-block-size','border-radius','corner-shape'),
                      lambda d:problem(any('px' in v or v in ('round','squircle') for v in d.values()),'局部固定了控件外高或圆角，核对是否随项目高度缩放'),observe=True)
            if re.search(r'\.pds-button(?![\w-])|\.pds-button--primary\b',selector) and '--quiet' not in selector:
                check('U40',('box-shadow','border','border-width'),lambda d:problem(
                    any(re.match(r'[1-9][\d.]*px',v) and 'transparent' not in v for k,v in d.items() if k.startswith('border')) or
                    d.get('box-shadow')=='none','按钮可能存在额外描边或丢失按压层次'))
            if re.search(r'(?:^|[\s,>])h[1-6]\b|[.#][\w-]*title\b|\[role=.?(?:heading)\b',selector,re.I):
                check('U30',('white-space','-webkit-line-clamp','text-wrap','overflow-wrap'),
                      lambda d:problem(d.get('white-space') in ('normal','pre-wrap','break-spaces') or
                        d.get('text-wrap') in ('wrap','balance','pretty') or d.get('-webkit-line-clamp','1')!='1',
                        '标题样式允许多行'))
            if re.search(r'\.(?:pds-scroll-heading|pds-scroll-header)\b',selector):
                check('U05',('scrollbar-gutter','padding-right'),lambda d:problem('stable' in d.get('scrollbar-gutter',''),'滚动头部预留了固定槽位'))
            if 'pds-overlay-surface' in selector or 'pds-overlay-panel' in selector:
                check('U01',('border','border-bottom','border-right','border-left'),lambda d:problem(
                    any(re.match(r'[1-9].*solid',v) for v in d.values()),'贴边面板额外描边，检查与父框接缝'))
            if ('scrollbar' in selector or 'scrollbar-color' in props) and not re.search('hover|focus|scrolling|active',at):
                check('U20',('scrollbar-color','background','background-color'),lambda d:problem(
                    'transparent' not in ' '.join(d.values()),'滚动条可能常驻，核对空闲状态'))
            if re.search(r'(?:hero|cover|banner|masthead|(?:^|\s)img\b)',selector,re.I):
                check('U41',('filter',),lambda d:problem(re.search(r'grayscale\((?:1(?:\.0+)?|100%)?\)',d['filter']),'内容图被强制去色'))
            if 'pds-fab-actions' in selector:
                check('U22',('padding-bottom','overflow','overflow-y'),lambda d:problem(
                    d.get('padding-bottom') in ('0','0px') and d.get('overflow',d.get('overflow-y','auto'))=='auto','动作列可能没有为入场位移留出空间'))
            if 'pds-lightbox' in selector:
                check('U19',('height','max-height','width','max-width'),lambda d:problem(
                    any(re.fullmatch('[012](?:px)?',v) for v in d.values()),'灯箱承载区被压成细线'))
            if 'pds-reference-actions' in selector or 'pds-switch+' in selector.replace(' ',''):
                check('U21',('gap','column-gap'),lambda d:problem(any(v in ('0','0px') for v in d.values()),'相邻开关可能没有间距'))
            if re.search(r'pds-(?:feedback|demo)-controls|data-step-(?:next|previous)',selector):
                check('U36',('position','transform','translate','margin-top','top'),lambda d:problem(
                    d.get('position')=='absolute' or any(re.search(r'-\d',v) for v in d.values()),
                    '步骤操作区可能与展示区重叠'))
            if 'pds-select' in selector:
                check('U28',('appearance','padding-inline-end'),lambda d:problem(
                    d.get('appearance')=='auto' or d.get('padding-inline-end') in ('0','0px'),'下拉箭头的独立内缩可能失效'))
            responsive=any(re.search(r'^@(?:media|container)\b.*(?:max-width|max-aspect-ratio|orientation\s*:\s*portrait)',a,re.I) for a in at_stack)
            if not responsive and re.search(r'\[data-pds-sidebar(?:=[^\]]+)?\](?=\s*(?:,|$))',selector):
                check('U39',('width','flex-basis'),lambda d:problem(
                    any(re.fullmatch(r'\d+(?:\.\d+)?(?:px|vw|%)',v) for v in d.values()),'固定栏宽会覆盖可拖动的侧栏变量'))

    for (stack,part),row in selections.items():
        if not row or not CURRENT.search(part) or part.endswith(('::before','::after')):
            continue
        marks=[]
        for pseudo in ('::before','::after'):
            active=selections.get((stack,part+pseudo))
            if active:
                base=selections.get((stack,CURRENT.sub('',part)+pseudo),{})
                marks.append({**base,**active})
        has_nav=re.search(r'\b(?:nav|navigation|sidebar|directory|pds-title-list)\b',part)
        if has_nav or marks or any('--pds-soft' in val for val in row.values()):
            review.add('U51',path,part[:120],[row,marks],current_style)


def gradient(css):
    size=re.search(r'\.d-gt\s+b\s*\{[^}]*?background-size:\s*([\d.]+)%',css,re.S)
    shift=re.search(r'@keyframes\s+pds-effect-gt.*?to\s*\{\s*background-position:\s*([\d.]+)%',css,re.S)
    if not (size and shift):
        return '未能核对渐变循环的纹理宽度与终点'
    try:
        width,end=float(size[1])/100,float(shift[1])/100
    except ValueError:
        return '渐变宽度或终点不可测'
    if abs(width-2.8)>.001 or abs(abs(width-1)*end-width)>.001:
        return '渐变终点与原纹理的整周期不一致'


def shared(review,base,system,*,library=False,observe=True):
    """Catch loss of interaction safeguards. A source match never proves a gesture."""
    # One file may implement several controls. Track the relevant rules separately.
    def guard(code,path,at,text,markers,message):
        compact=''.join(text.split())
        review.add(code,path,at,compact,lambda v,m=markers,msg=message:
                   problem(not all(''.join(i.split()) in v for i in m),msg))

    sections = {
        'choice.css': [
            ('U33',r'\.pds-switch',('min-width:var(--pds-button-height)','min-height:var(--pds-button-height)',
                'width:var(--pds-switch-width)','height:var(--pds-switch-height)','corner-shape:round',
                'top:var(--pds-switch-inset)','border-radius:50%','background:var(--pds-switch-off)'),'核对开关轨道、圆钮和独立点击区')],
        'toast.css': [
            ('U44',r'\.pds-toast-progress\b',('transform-origin:left','background:','height:'),
                '限时提示缺少可见倒计时线的样式')],
        'primitives.css': [
            ('U28',r'\.pds-select-chevron\b',('inset-inline-end:var(--pds-field-pad-x)','pointer-events:none',
                'transition:transform var(--pds-disclosure)','select[aria-expanded=true]~.pds-select-chevron',
                '[data-anchor-trigger][aria-expanded=true]>.pds-select-chevron','transform:rotate(180deg)'),
                '检查下拉菜单（08）的箭头是否内缩，旋转时是否沿用手风琴（04）的过渡'),
            ('U31',r'data-pds-sweep|\.d-link \.lk',('transform:scaleX(0)','transform:scaleX(1)','transform-origin:left',
                'transition:transform','focus-visible','hover'),'核对文字下划线扫过（47）能否由键盘聚焦触发'),
            ('U32',r'--pds-corner-(?:profile|inner):|\.pds-(?:button|field|input|select)\b[^{}]*\{[^}]*\bheight:',
                ('--pds-corner-profile:superellipse(','var(--pds-corner-control)-var(--pds-selection-inset)',
                 'height:var(--pds-button-height)'),'连续圆角、内缩或外高关系发生变化'),
            ('U34',r'type=search|\.pds-search',('background:#fff','border-color:var(--pds-search-line)','[data-search-clear]'),'白底搜索、边线或清空按钮样式变化'),
            ('U35',r'\.pds-(?:content-)?segment\b',('background:var(--pds-control-track)','background:#fff',
                'border-radius:var(--pds-corner-inner)'),'分段的轨道、底板或内圆角变化'),
            ('U40',r'\.pds-button\b',('var(--pds-button-shadow-press)','--pds-button-depth:1',
                'var(--pds-button-line)'),'核对按钮描边与按住时的内凹阴影')],
        'layouts.css': [
            ('U39',r'data-pds-sidebar|\.pds-splitter',('width:var(--pds-sidebar-width)','--pds-rail-choice','--pds-panel-choice','cursor:col-resize'),
                '侧栏宽度或拖边样式变化')],
        'feedback.css': [
            ('U36',r'\.pds-feedback',('.pds-feedback-controls{display:flex','padding-top:'),
                '检查步骤操作区是否独立留白')],
    }
    for filename,checks in sections.items():
        path=inside(base,base/filename)
        if not path.is_file():
            continue
        blocks=[selector+'{'+';'.join(k+':'+v for k,v in props.items())+'}'
                for selector,props,_ in css_rules(path.read_text(encoding='utf-8'))]
        for code,pattern,markers,message in checks:
            part=''.join(block for block in blocks if re.search(pattern,block))
            guard(code,path,'共用样式',part,markers,message)
    # Gesture behaviour is tested in a real browser. Changed implementations still queue review.
    for name,cases in [('runtime.js',('U35','U39','U45')),('overlay.js',('U29','U39')),
                       ('anchored.js',('U04','U29')),('list-gestures.js',('U11','U46')),
                       ('actions.js',('U29',)),('toast.js',('U44',)),
                       ('table.js',('U37','U38','U47'))]:
        path=inside(base,base/name)
        if path.is_file():
            digest=stamp(path.read_text(encoding='utf-8'))
            for code in cases:
                review.add(code,path,'交互行为',digest,lambda _: '',observe=observe)
    # Check the public wrapper as well as the controls it mounts. Leave host adapters alone.
    for directory in ([base.parent,review.root/'动效演示台-v1'] if base.name=='dist' else [review.root]):
        path=inside(review.root,directory/'design/index.js')
        if path.is_file():
            entry=path.read_text(encoding='utf-8')
            review.add('U45',path,'动态挂载',stamp(entry),lambda _: '',observe=observe)
    guards = {
        'cursor.js':('U08',('setPointerCapture','releasePointerCapture','lostpointercapture','pointercancel'),'指针捕获或释放路径变化，需实机观察'),
        'refresh.js':('U14',('pending||','translateY(','await response','pointercancel'),'刷新等待或取消路径变化，检查正文偏移'),
        'scroll.js':('U15',('root.clientHeight+range','bg.style.height','bg.style.transform'),'视差覆盖范围或相对位移计算发生变化'),
        'text-effects.js':('U23',('Script=Han','pds-scramble-base','pds-scramble-live','elapsed-slot.changed>=80'),'中文字符、占位或更新时间保护发生变化'),
        'actions.css':('U22',('padding-bottom:8px','margin-bottom:-8px'),'悬浮操作的位移留白变化，检查动画中的横跳'),
    }
    for name,(code,markers,message) in guards.items():
        path=inside(base,base/name)
        if not path.is_file():
            continue
        source=path.read_text(encoding='utf-8')
        guard(code,path,'交互保护',source,markers,message)
    path=inside(base,base/'surfaces.css')
    if path.is_file():
        review.add('U07',path,'.d-gt',path.read_text(encoding='utf-8'),gradient)
    path=inside(base,base/'forms.js')
    if path.is_file():
        src=path.read_text(encoding='utf-8')
        palette=re.search(r'\bcolors\s*=\s*\[([^]]*)\]',src)
        if palette:
            stops=[c.strip() for c in palette[1].split(',')]
            review.add('U13',path,'password-strength',stops,
                       lambda v:problem(len(v)<5 or v[3] in (v[0],v[2],v[4]),'强度第三档须与待评估和相邻档位明确区分'))
    dev = base if library else inside(review.root,review.root/'design/preview')
    checker=inside(dev,dev/'check-geometry.js')
    if dev.is_dir() and 'check-geometry.js' in system.get('fingerprints',{}):
        source=checker.read_text(encoding='utf-8') if checker.is_file() else ''
        body=geometry_source(source)
        review.add('U18',checker,'checkGeometry',bool(body and 'PersonalDesign.checkGeometry = checkGeometry' in source),
                   lambda current:problem(not current,'本地预览检查器缺失或未注册，请核对项目副本'))
        for case,digest in geometry_cases(body).items():
            if case in review.samples or base.name=='dist':
                review.add(case,checker,'checkGeometry',digest,lambda _: '')
    for name,expected in sorted(system.get('fingerprints',{}).items()):
        files=dev if name in PREVIEW_FILES else base
        path=inside(files,files/name)
        if path.is_file():
            actual=stamp(path.read_text(encoding='utf-8'))
            review.add('U18',path,'共用文件',[actual,expected],
                       lambda v:problem(v[0]!=v[1],'已改动固定包内的共用实现，请核对其他使用处'))


def settings(review,system,path,config):
    palette=system['themes']
    review.add('U42',path,'themes',[sorted(palette),system['project']['theme']],
               lambda v:problem(v!=[['clay','neutral'],'clay'],'基准库应提供陶土与中性灰，默认陶土'))
    overrides=config.get('tokens',{})
    tokens={k:v['value'] for k,v in system['tokens'].items() if 'heightRatio' not in v}
    for theme,data in palette.items():
        values={**tokens,**data['tokens'],**overrides}
        def sample(code,keys,probe):
            review.add(code,path,theme+' · '+' / '.join(keys),[values.get(k) for k in keys],probe)
        paint(review,path,theme,{'--'+k:v for k,v in values.items() if system['tokens'][k]['kind'] in ('color','surface','shadow')})
        sample('U13',('ink','muted'),lambda v:problem(v[0]==v[1],'正文与辅助文字同色，强度末两档也无法区分'))
        for code,key in [('U33','switch-off'),('U34','search-line')]:
            expected=data['tokens'].get(key,tokens[key])
            sample(code,(key,),lambda v,k=key,target=expected:problem(v[0]!=target,k+' 偏离当前主题，核对是否确需覆盖'))
        sample('U35',('stage','control-track','paper'),lambda v:problem(len(set(v))!=3,'展示底、轨道和底板出现同色'))
        sample('U37',('hover','soft','checked'),lambda v:problem(len(set(v))!=3,'悬停行、当前行和批量勾选行的底色重复'))
        sample('U40',('button-line','button-shadow-press','button-primary-shadow-press'),
               lambda v:problem(v[0] not in ('transparent','#0000','#00000000') or any('inset' not in x for x in v[1:]),'按钮描边或按下内阴影偏离基准'))
    review.add('U39',path,'rail',[values.get('rail'),values.get('rail-cap')],
               lambda v:problem(v[0]!='20vw' or not v[1],'默认侧栏比例偏离视口宽度的 20% 或缺少 rail-cap 封顶'))
    motion=system['motion']
    review.add('U09',path,'stagger',[motion['staggerGap'],motion['staggerCap']],
               lambda v:problem(v[0]<=0 or v[1]<v[0]*9,'十项交错示例的末项延迟发生挤压'))
    for code,keys in [('U32',['button-height','radius-control','selection-inset']),
                      ('U33',['switch-width','switch-height','switch-inset'])]:
        values=[system['tokens'][k]['value'] for k in keys]
        review.add(code,path,'默认几何',values,lambda v,c=code:problem(
            v!=['36px','20px','2px'] if c=='U33' else v!=['42px',f'{42*14/48.5:.5f}px','3.5px'],
            '源库默认几何有变化，核对项目级等比缩放'))
    for code in ('U32','U33','U35','U40'):
        review.add(code,path,'控件基准',[config.get('density'),overrides.get('button-height')],lambda _: '')


def geometry_source(text):
    start,end = '/* check-geometry:start */','/* check-geometry:end */'
    if text.count(start)!=1 or text.count(end)!=1:
        return ''
    body,found,_=text.partition(start)[2].partition(end)
    if not found or not re.search(r'\bfunction\s+checkGeometry\s*\(',body):
        return ''
    return '\n'.join(line.strip() for line in body.splitlines() if line.strip())


def geometry_cases(body):
    """A local rule change affects its own callers. Shared measurements affect their group."""
    groups=re.split(r'/\* pds:group (\w+) \*/',body)
    if groups[1::2]!=['controls','observers','advice']:
        # Older or edited checkers must never silently lose coverage.
        return {case:stamp(body) for case in set(re.findall(r"'(U\d+)'",body))}
    common,controls,observers,advice=groups[::2]
    parts=defaultdict(list)
    for case in set(re.findall(r"'(U\d+)'",controls)):
        parts[case].append(controls)
    for group in (observers,advice):
        helpers,*checks=re.split(r"(?=(?:observe|advise)\(\s*'U\d+')",group)
        for check in checks:
            parts[check.split("'")[1]].append(helpers+check)
    return {case:stamp([common,*checks]) for case,checks in parts.items()}


def sample_baseline(review,path,system,runtime):
    """Frozen samples may intentionally lag. Report differences without rewriting them."""
    text=path.read_text(encoding='utf-8')
    guide=path.with_name('DESIGN.md').read_text(encoding='utf-8')
    versions=[]
    for content,pattern in [(text,r'<style id="personal-frontend-([\d.]+)"'),
                            (text,r"const release = '([\d.]+)'"),
                            (text,r'const project = Object\.freeze\(.*?"version":\s*"([\d.]+)"'),
                            (guide,r'取用 (\d+\.\d+\.\d+)')]:
        match=re.search(pattern,content)
        versions.append(match[1] if match else '未标明')
    review.add('U18',path,'独立样板版本',[system['version'],*versions],
               lambda v:problem(len(set(v))!=1,'样板样式、运行时、项目声明或取用记录与当前版本不同，核对冻结例外后再更新'))
    if all(v==system['version'] for v in versions):
        review.add('U18',path,'独立运行时',bool(runtime and runtime in text and not geometry_source(text)),
                   lambda current:problem(not current,'核对样板运行时与当前底座的差异，几何检查由本机预览加载'))
    for code,names in [('U28',('field-pad-x',)),('U32',('button-height','radius-control','selection-inset')),
                       ('U33',('switch-width','switch-height','switch-inset','switch-off')),('U34',('search-line',))]:
        for key in names:
            expected={system['tokens'][key]['value']}
            expected.update(t['tokens'][key] for t in system['themes'].values() if key in t['tokens'])
            actual=set(re.findall(r'--pds-'+key+r':\s*([^;}]+)',text))
            review.add(code,path,'--pds-'+key,[sorted(actual),sorted(expected)],
                       lambda v:problem(v[0]!=v[1],'内嵌参数与当前基准不同，请核对两主题下实际控件与已登记例外'))
    layout=re.search(r'<style id="page-layout">(.*?)</style>',text,re.S)
    if layout:
        css(review,path,[layout[1]])


def static_coverage(doc, project):
    """Count static controls within a project, or across a standalone page."""
    roots=controls=0
    owners,hidden={},set()
    for node in doc.nodes:
        tag,a=node.tag,node.a
        owner=owners.get(node.parent)
        if 'pds' in node.classes and 'data-pds-project' in a:
            owner=a['data-pds-project']
            roots+=owner==project
        owners[node]=owner
        if (node.parent in hidden or 'hidden' in a or a.get('aria-hidden')=='true'
                or re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b',a.get('style',''),re.I)):
            hidden.add(node)
            continue
        if (project is not None and owner!=project) or tag=='input' and a.get('type','').lower()=='hidden':
            continue
        if (tag in ('button','input','textarea','select','summary') or tag=='a' and 'href' in a
                or a.get('role') in ('button','checkbox','combobox','link','menuitem','radio','slider','switch','tab','textbox')
                or a.get('contenteditable') in ('','true')):
            controls+=1
    return dict(controls=controls) if project is None else dict(roots=roots,controls=controls)


def page_inputs(site, page, base):
    """Fingerprint the page's own code and local imports, independently of prose.
    Shared library files and generated entries already have separate case probes.
    """
    scripts, styles = [], []
    for path in sorted(site.reachable([page],'dependencies')):
        if base in path.parents or path in (site.root/'design/index.js',site.root/'design/index.css'):
            continue
        doc=site.docs[path]
        file=path.relative_to(site.root).as_posix()
        if doc.script_hashes:
            scripts.append((file,doc.script_hashes))
        if doc.css_blocks or doc.style_links:
            styles.append((file,doc.style_links,doc.css_blocks))
    return dict(script=stamp(scripts),style=stamp(styles))


def batch_recovery(review, path, doc):
    """A selected-row command can fail per record with or without a loading button."""
    selection = any(n.has('data-row-select') or n.has('data-select-all') or
                    n.tag=='input' and n.a.get('type')=='checkbox' and n.ancestor('data-pds-table')
                    for n in doc.nodes)
    if selection:
        for code in ('U37','U38'):
            review.add(code,path,'勾选行',selection,lambda _: '',observe=True)
    elif not any(n.tag=='input' and n.a.get('type')=='checkbox' or n.a.get('role')=='checkbox'
                 for n in doc.nodes):
        return
    for n in doc.nodes:
        a=n.a
        if not (n.tag=='button' or a.get('role') in ('button','menuitem') or
                n.tag=='input' and a.get('type') in ('submit','button','image')):
            continue
        label=n.label().strip() or a.get('aria-label') or a.get('title') or a.get('value','')
        command=' '.join([label,a.get('data-action',''),a.get('data-pds-action','')]).replace('-',' ').replace('_',' ')
        if n.has('data-pds-copy') or 'download' in a or actions(command) & {'copy','export'}:
            continue
        if (re.search(r'批量|所选|已选|选中|勾选|失败|\b(?:bulk|batch|selected|failed)\b',command,re.I)
                and re.search(r'提交|审批|批准|审核|通过|处理|分派|重试|重提|重发|\b(?:submit|approve|retry|apply)\b',command,re.I)):
            inputs = [(e.tag,e.a) for e in doc.nodes if e.tag in ('form','input','select','button','textarea')]
            review.add('U52',path,n.where(),stamp([command,inputs]),lambda _: '',observe=True)
            break


def audit(site, pages, base, system, config, *, library=False, full=False, sample_pages=(), readonly=False):
    """Advisory checks. With no config, only inspect the delivery's own pages and styles."""
    delivery=config is None
    review=Review(site.root,system.get('feedback',{}))
    nav, motion, coverage = [], [], {}
    runtime = ''
    if library and sample_pages:
        runtime=script_body('runtime.js',inside(base,base/'runtime.js').read_text(encoding='utf-8')).strip()
    catalog_path = inside(base,base/'catalog.json')
    registry = json.loads(catalog_path.read_text(encoding='utf-8')) if pages else {}
    embedded=not delivery and config.get('baseline',{}).get('mode')=='runtime'
    if embedded:
        catalog_path=site.root/'design/project.json'
    catalog = registry.get('cases',[])
    if not delivery:
        foundations={item['id'] for item in system['foundations']}
        for name,profile in registry.get('profiles',{}).items():
            review.add('U24',catalog_path,name,[profile.get('layout','').strip(),profile.get('foundation') in foundations,
                       bool(profile.get('checks')) and set(profile['checks'])<=system['feedback'].keys()],
                       lambda v:problem(not all(v),'整页场景缺少布局建议、基础组件或对应复查案例'))
    for path in sorted(pages):
        doc=Markup()
        doc.feed(site.overrides.get(path) if path in site.overrides else path.read_text(encoding='utf-8'))
        doc.close()
        label=path.relative_to(site.root).as_posix()
        if not library:
            coverage[label]=static_coverage(doc,None if delivery else config['id'])
        business = delivery or not library and path!=site.root/'design/reference.html'
        attributes(review,path,doc,nav,business,site.docs[path].images,require_scope=not delivery)
        if business or path in sample_pages:
            review.pages[label]=page_inputs(site,path,base)
            if business and not delivery and (site.docs[path].dynamic or site.profile=='host' and not coverage[label]['controls']):
                review.add('U45',path,'动态挂载',config['id'],lambda _: '',observe=True)
            batch_recovery(review,path,doc)
            motion.append(inspect_actions(review,path,doc,catalog,gallery=library and path.parent.name=='动效演示台-v1',
                                          selected=None if library or delivery else config.get('materials',[])))
    for path,at,brand,links,current in nav:
        review.add('U26',path,at,[brand,links,current,nav[0][2],nav[0][3]],
                   lambda v:problem(v[2]!=1 or v[:2]!=v[3:],'顶栏品牌、入口顺序、目标或当前页标记不一致'))
    baseline=None
    if embedded and site.profile=='host':
        baseline=bundled_styles(inside(site.root,site.root/'design/index.css').read_text(encoding='utf-8'))
    for path,doc in sorted(site.docs.items()):
        if not doc.css_blocks:
            continue
        if not delivery:
            if base in path.parents or path.name=='index.css' and path.parent.name=='design':
                continue
            # Preview dependencies are fingerprinted in shared(), not business CSS overrides.
            if path.parent == site.root/'design/preview' and path.name in PREVIEW_FILES:
                continue
        if path.suffix.lower() in ('.html','.htm') and path not in pages:
            continue
        if library and path.parent.parent==site.root/'整页样板':
            sample_baseline(review,path,system,runtime)
            css(review,path,doc.css_blocks,motion_only=True)
            continue
        if not library or path in pages or path.name=='catalog.css':
            css(review,path,doc.css_blocks,baseline=baseline,project=config.get('id') if site.profile=='host' else None)
    if not delivery:
        settings(review,system,base/'system.json' if library else site.root/'design/project.json',config)
    # Projects exercise controls found on business pages. The bundled implementation
    # and the reference gallery alone do not establish use of any of those controls.
    if not embedded and not delivery:
        shared(review,base,system,library=library,observe=library)
    result=review.run(full,cache=None if delivery or embedded or readonly else 'pds-library-review.json' if library else CACHE)
    if result['manual']:
        current=[item['id'] for item in result['manual'] if item['id'] in result['ran']]
        older=len(result['manual'])-len(current)
        if embedded:
            guide='轻量副本不写缓存，按实际改动复测，补做 manual 中未验证的操作。'
        elif result['mode']=='full':
            guide='首次按 manual 实测适用操作，已有且仍有效的结果可沿用。'
        else:
            guide='本次按 manual 复查 '+'、'.join(current)+'。' if current else '本轮无新增实测项。'
            if older:
                guide+=(f'其余 {older} 项' if current else f'manual 保留的 {older} 项')+'只补测尚未验证的操作。'
            if library and result['pageReview']:
                guide+='范围不明时检查 pageReview 所列页面。'
        result={'remaining':guide,**result}
    result['motion']=motion
    if not library:
        result['staticCoverage']=coverage
        result['geometryReview']=review.geometry
    return result
