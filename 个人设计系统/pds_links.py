"""Offline link graph. Check literal resources without requesting them."""
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import base64
import re

from pds_local import inside, local_url

MODULE = re.compile(r"""\b(?:import\s*(?:\(\s*|[^;\n"']*?\bfrom\s*)?|export\s+[^;\n]*?\bfrom\s*)["']([^"']+)["']""")
CSS = re.compile(r"""@import\s*["']([^"']+)["']|url\(\s*(?:(["'])(.*?)\2|([^\s)"']+))\s*\)""", re.I | re.S)
WEB = re.compile(r"""(?:https?|wss?|ftp|file)://[^\s"'<>]+""", re.I)
SVG_NS = 'http://www.w3.org/2000/svg'


def external(text):
    # XML namespace declarations name a vocabulary, never a resource.
    text = re.sub(r"""xmlns\s*=\s*["']""" + re.escape(SVG_NS) + r"""["']""", '', text)
    return WEB.search(text)


def image_data(url):
    local_url(url, image=True)
    header, data = url.split(',', 1)
    if 'svg+xml' in header.lower():
        svg = (base64.b64decode(data, validate=True).decode('utf-8')
               if ';base64' in header.lower() else unquote(data))
        if external(svg) or re.search(r"""<script\b|(?:href|src)\s*=\s*["'](?!#)|url\(\s*["']?(?![#'"])""", svg, re.I):
            raise ValueError('内嵌 SVG 含脚本或非片内引用')


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.ids, self.refs = [], [], []
        self.css_blocks = []
        self.control_ids = set()
        self.scopes, self.styles, self.imports, self.links = set(), set(), set(), set()
        self.inline = None

    def css(self, text, selector=''):
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
        self.css_blocks.append(selector+'{'+text+'}' if selector else text)
        for match in CSS.finditer(text):
            self.urls.append(('css', match[1] or match[3] or match[4]))

    def js(self, text):
        self.urls.extend(('script', url) for url in MODULE.findall(text))
        for url in re.findall(r"""\b(?:fetch|importScripts|new\s+(?:Worker|URL))\(\s*['"]([^'"]+)['"]""", text):
            self.urls.append(('asset', url))

    def handle_starttag(self, tag, attrs):
        a = {key: val or '' for key, val in attrs}
        if 'id' in a:
            self.ids.append(a['id'])
            if (set(a.get('class','').split()) & {'pds-button','pds-field','pds-search','pds-segment',
                                                  'pds-input','pds-select','pds-switch-track','pds-content-segment'}
                or any(key in a for key in ('data-pds-selection','data-indicator','data-search-clear'))
                or (tag == 'input' and a.get('type') == 'search')):
                self.control_ids.add(a['id'])
        if 'data-pds-project' in a:
            self.scopes.add(a['data-pds-project'])
        for key in ('for','aria-controls','aria-labelledby','aria-describedby','aria-owns','list'):
            self.refs.extend(a.get(key,'').split())
        for key in ('href','src','xlink:href','poster','data-src','action','formaction'):
            if key not in a:
                continue
            if tag == 'link' and a.get('rel') == 'icon' and a[key] == 'data:,':
                continue
            kind = ('style' if tag == 'link' and a.get('rel') == 'stylesheet' else
                    'script' if tag == 'script' else 'image' if tag in {'img','image','source'} or key in {'poster','data-src'} else 'link')
            self.urls.append((kind, a[key]))
        if tag == 'object' and 'data' in a:
            self.urls.append(('asset', a['data']))
        if 'srcset' in a:
            for item in re.split(r'\s*,\s*(?![^,]*;base64)', a['srcset']):
                self.urls.append(('image', item.split()[0] if item.split() else ''))
        if tag == 'base' or (tag == 'meta' and a.get('http-equiv','').lower() == 'refresh'):
            raise ValueError('不允许覆盖地址基准或自动跳转')
        if 'style' in a:
            selector = tag+('#'+a['id'] if a.get('id') else '')+''.join('.'+c for c in a.get('class','').split())
            self.css(a['style'], selector+('[data-indicator]' if 'data-indicator' in a else ''))
        if tag in {'script', 'style'} and a.get('type') != 'application/json':
            self.inline = tag

    def handle_endtag(self, tag):
        if tag == self.inline:
            self.inline = None

    def handle_data(self, data):
        if self.inline == 'script':
            self.js(data)
        if self.inline == 'style':
            self.css(data)

    def markdown(self, text):
        text = re.sub(r'^(\x60{3,}|~{3,}).*?^\1[ \t]*$', '', text, flags=re.S | re.M)
        text = re.sub(r'\x60[^\x60\n]+\x60', '', text)
        for title in re.findall(r'^#{1,6}\s+(.+?)\s*#*$', text, re.M):
            slug = re.sub(r'[^\w -]', '', re.sub('<[^>]*>', '',title)).lower().strip().replace(' ','-')
            candidate, n = slug, 0
            while candidate in self.ids:
                n += 1
                candidate = slug+'-'+str(n)
            self.ids.append(candidate)
        for dest in re.findall(r'!?\[[^\]\n]*\]\(\s*(<[^>]+>|[^)\n]*)\)', text):
            self.urls.append(('link', re.split(r"""\s+["']""",dest.strip())[0].strip('<>')))
        refs = dict(re.findall(r'^\s*\[([^\]]+)\]:\s*(\S+)',text,re.M))
        self.urls.extend(('link',v.strip('<>')) for v in refs.values())
        for label, key in re.findall(r'\[([^\]\n]+)\]\[([^\]\n]*)\]', text):
            if (key or label) not in refs:
                raise ValueError('未定义的引用：'+(key or label))
        self.feed(text)


class Site:
    def __init__(self, root, allowed=None, overrides=None):
        self.root, self.allowed, self.overrides = root, allowed, overrides or {}
        self.docs, self.anchors = {}, []
        self.count = 0

    def inspect(self, path):
        path = inside(self.root, path)
        if path in self.docs:
            return self.docs[path]
        if self.allowed is not None and path not in self.allowed or not path.is_file():
            raise ValueError(f'缺少本地目标：{path.relative_to(self.root)}')
        doc = self.docs[path] = Document()
        ext = path.suffix.lower()
        if ext not in {'.md','.html','.htm','.svg','.css','.js','.mjs'}:
            return doc
        text = self.overrides.get(path)
        if text is None:
            text = path.read_text(encoding='utf-8')
        try:
            match = external(text)
            if match:
                raise ValueError('外链：'+match[0][:100])
            if ext == '.md':
                doc.markdown(text)
            elif ext in {'.js','.mjs'}:
                doc.js(text)
            elif ext == '.css':
                doc.css(text)
            else:
                doc.feed(text)
            doc.close()
            duplicates = [k for k,n in Counter(doc.ids).items() if n > 1 or not k]
            missing = set(doc.refs) - set(doc.ids)
            if duplicates or missing:
                raise ValueError(f'重复或空 ID {duplicates}，失效控件引用 {sorted(missing)}')
            for kind, url in doc.urls:
                self.link(path, url, kind)
        except ValueError as exc:
            raise ValueError(f'{path.relative_to(self.root)} → {exc}') from exc
        return doc

    def link(self, owner, url, kind='link'):
        if kind in {'css','image'} and url.lower().startswith('data:image/'):
            image_data(url)
            return
        parsed = urlsplit(local_url(url))
        if not parsed.path and not parsed.fragment and not parsed.query:
            raise ValueError('空链接')
        path = inside(self.root, owner.parent/unquote(parsed.path)) if parsed.path else owner
        if path.is_dir():
            path = inside(self.root, path/'index.html')
        doc = self.docs[owner]
        doc.links.add(path)
        if kind == 'script':
            doc.imports.add(path)
        if kind == 'style':
            doc.styles.add(path)
        if parsed.fragment:
            self.anchors.append((owner, path, unquote(parsed.fragment)))
        self.count += 1
        self.inspect(path)
        return path

    def reachable(self, roots, field='links'):
        todo, seen = list(roots), set()
        while todo:
            path = todo.pop()
            if path in seen:
                continue
            seen.add(path)
            todo.extend(getattr(self.docs[path],field))
        return seen

    def scripts(self, page):
        return self.reachable([page], 'imports')

    def finish(self):
        for owner, target, fragment in self.anchors:
            if fragment not in self.docs[target].ids:
                raise ValueError(f'{owner.relative_to(self.root)} → {target.relative_to(self.root)}#{fragment} 无此锚点')
