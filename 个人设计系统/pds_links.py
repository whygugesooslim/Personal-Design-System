"""Offline link graph. Check literal resources without requesting them."""
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from pathlib import PurePosixPath
from bisect import bisect_right
import base64
import hashlib
import re

from pds_local import inside, local_url

# Preserve string contents while removing comments. A URL inside a quoted import
# must not turn the rest of the line into a comment.
JS_PART = re.compile(r"""
    (//[^\r\n]*|/\*.*?\*/)
    |(?P<regex>(?:^|(?<=[(=[:,;!&|?{}>])|\b(?:return|throw|case|yield)\b)
      [ \t]*/(?![/*])(?:\\[^\r\n]|\[(?:\\.|[^\]\\\r\n])*\]|[^/\\\[\r\n])+/[a-z]*)
    |"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`
""", re.S | re.M | re.X)
FILE_RESOURCE = re.compile(r'\.(?:m?js|css|wasm|woff2?|ttf|otf|eot|avif|webp|jpe?g|png|svg|gif|ico|mp4|webm|mp3|wav)$', re.I)
BARE = re.compile(r'^(?:@[\w.-]+/)?[\w$~-][\w.$~-]*(?:/[\w.$~+@-]+)*$')
SOURCE = {'.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.vue', '.svelte'}


MODULE = re.compile(r"""\b(?:import\s*(?:\(\s*|[^;"'\x60]*?\bfrom\s*)?|export\s+[^;"'\x60]*?\bfrom\s*)["'\x60]([^"'\x60]+)["'\x60]""")
CALL = re.compile(r"""\b(fetch|importScripts|new\s+(?:Worker|SharedWorker|URL))\s*\(\s*["'\x60]([^"'\x60]+)["'\x60]""")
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
    def __init__(self, *, template=False, inline_entries=None):
        super().__init__()
        self.template = template
        self.images = {}
        self.urls, self.ids, self.refs = [], [], []
        self.css_blocks, self.style_links = [], []
        self.script_hashes = []
        self.dependencies = set()
        self.scopes, self.styles, self.imports, self.links = set(), set(), set(), set()
        self.inline = None
        self.inline_entries = inline_entries or {}
        self.embedded = set()
        self.has_markup = False
        self.inert_depth = 0
        self.expected_entry = None
        self.dynamic = self.external_module = self.request = False
        self.page_requests = []
        self.classic_scripts = set()

    def css(self, text, selector=''):
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
        self.css_blocks.append(selector+'{'+text+'}' if selector else text)
        for match in CSS.finditer(text):
            self.urls.append(('css', match[1] or match[3] or match[4]))

    def js(self, text):
        self.script_hashes.append(hashlib.sha256(text.encode()).hexdigest())
        text = JS_PART.sub(lambda m: ' ' if m[1] else '0' if m['regex'] else m[0], text)
        # Ignore code examples inside string literals. Only follow literal module and asset paths.
        spans = [(m.start(), m.end()) for m in JS_PART.finditer(text)]
        starts = [a for a,b in spans]
        def literal(match):
            i = bisect_right(starts,match.start())-1
            return i>=0 and match.start()<spans[i][1]
        for pattern in (MODULE,CALL):
            for m in pattern.finditer(text):
                if literal(m):
                    continue
                url=m[1] if pattern is MODULE else m[2]
                if '${' in url or re.match(r'\s*\+',text[m.end():]):
                    self.dynamic=True
                    continue
                kind='module' if pattern is MODULE else 'request' if m[1]=='fetch' else 'asset'
                if kind=='asset' and m[1].endswith('URL') and not re.match(r'\s*,\s*import\.meta\.url',text[m.end():]):
                    continue  # Constructing a URL is not itself a load.
                self.urls.append((kind,url))
        if any(not literal(m) for m in re.finditer(r'\b(?:fetch|new\s+(?:(?:Shared)?Worker|XMLHttpRequest))\s*\(',text)):
            self.request=True
        if any(not literal(m) for m in re.finditer(r"""\bimport\s*\((?!\s*["'\x60])""", text)):
            self.dynamic=True

    def handle_starttag(self, tag, attrs):
        self.has_markup = True
        a = {key: val or '' for key, val in attrs}
        # A dependency set loses load order. Keep tag order relative to inline
        # blocks too, including script flags, stylesheet media and event handlers.
        if not self.inert_depth:
            if tag=='script' and a.get('type')!='application/json':
                self.script_hashes.append(hashlib.sha256(str(attrs).encode()).hexdigest())
            if tag=='style' or tag=='link' and a.get('rel')=='stylesheet':
                self.style_links.append((len(self.css_blocks),attrs))
            for key,value in a.items():
                if key.startswith('on'):
                    self.script_hashes.append(hashlib.sha256((key+'='+value).encode()).hexdigest())
        if self.template:
            for key in ('href','src','xlink:href','poster','data-src','action','formaction','srcset','data'):
                value = a.get(key,'').strip()
                if value.startswith('{') or '{' in value and '}' in value and not WEB.match(value):
                    a.pop(key)
                    self.dynamic = True
                if ':'+key in a or 'v-bind:'+key in a:
                    self.dynamic = True
        if 'id' in a:
            self.ids.append(a['id'])
        if 'data-pds-project' in a and 'pds' in a.get('class','').split():
            self.scopes.add(a['data-pds-project'])
        for key in ('for','aria-controls','aria-labelledby','aria-describedby','aria-owns','list'):
            self.refs.extend(a.get(key,'').split())
        for key in ('href','src','xlink:href','poster','data-src','action','formaction'):
            if key not in a:
                continue
            if tag == 'link' and a.get('rel') == 'icon' and a[key] == 'data:,':
                continue
            kind = ('navigation' if tag in {'a','area'} and key == 'href' and 'ping' not in a else
                    'style' if tag == 'link' and a.get('rel') == 'stylesheet' else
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
        if tag in {'template', 'noscript'}:
            self.inert_depth += 1
        if tag in {'script', 'style'} and a.get('type') != 'application/json':
            self.inline = tag
            kind = a.get('type','').strip().lower()
            active = not self.inert_depth and (
                tag == 'script' and kind == 'module' and 'src' not in a or
                tag == 'style' and kind in ('','text/css') and a.get('media','').strip().lower() in ('','all'))
            if tag=='script' and a.get('src') and not self.inert_depth:
                if kind=='module':
                    self.external_module=True
                else:
                    self.classic_scripts.add(a['src'])
            self.expected_entry = self.inline_entries.get(tag) if active else None

    def handle_endtag(self, tag):
        if tag in {'template', 'noscript'}:
            self.inert_depth = max(0, self.inert_depth - 1)
        if tag == self.inline:
            self.inline = self.expected_entry = None

    def handle_data(self, data):
        # Accept only an intact generated prefix. Its source is checked separately.
        # Continue parsing all application code, including same-selector overrides.
        if self.expected_entry:
            body = data.lstrip()
            expected = self.expected_entry
            original = self.inline_entries.get('original') if self.inline=='script' else None
            if original and original!=expected and (body.startswith(original) or body.rstrip()==original.rstrip()):
                self.embedded.add('unbased')
                expected = original
            if body.startswith(expected) or body.rstrip() == expected.rstrip():
                self.embedded.add(self.inline)
                data = body[len(expected):]
        if self.inline == 'script':
            self.js(data)
        if self.inline == 'style':
            self.css(data)

    def markdown(self, text):
        text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
        text = re.sub(r'^(\x60{3,}|~{3,}).*?^\1[ \t]*$', '', text, flags=re.S | re.M)
        text = re.sub(r'\x60[^\x60\n]+\x60', '', text)
        for title in re.findall(r'^#{1,6}\s+(.+?)\s*#*$', text, re.M):
            slug = re.sub(r'[^\w -]', '', re.sub('<[^>]*>', '',title)).lower().strip().replace(' ','-')
            candidate, n = slug, 0
            while candidate in self.ids:
                n += 1
                candidate = slug+'-'+str(n)
            self.ids.append(candidate)
        for mark, dest in re.findall(r'(!?)\[[^\]\n]*\]\(\s*(<[^>]+>|[^)\n]*)\)', text):
            self.urls.append(('image' if mark else 'navigation', re.split(r"""\s+["']""",dest.strip())[0].strip('<>')))
        refs = dict(re.findall(r'^\s*\[([^\]]+)\]:\s*(\S+)',text,re.M))
        images = set(re.findall(r'!\[([^\]\n]+)\](?![\[(])', text))
        for mark, label, key in re.findall(r'(!?)\[([^\]\n]+)\]\[([^\]\n]*)\]', text):
            if (key or label) not in refs:
                raise ValueError('未定义的引用：'+(key or label))
            if mark:
                images.add(key or label)
        self.urls.extend(('image' if key in images else 'navigation',v.strip('<>')) for key,v in refs.items())
        self.feed(text)


class Site:
    def __init__(self, root, allowed=None, overrides=None, *, profile='offline', web_root=None,
                 protected=(), public_links=None, inline_entries=None):
        self.root, self.allowed, self.overrides = root, allowed, overrides or {}
        self.profile, self.web_root = profile, web_root or root
        self.protected, self.public_links = protected, public_links or {}
        self.inline_entries = inline_entries
        self.deferred = set()
        self.pending_requests = set()
        self.docs, self.anchors = {}, []
        self.count = 0

    def strict(self, path):
        return self.profile == 'offline' or any(path.is_relative_to(base) for base in self.protected)

    def inspect(self, path):
        path = inside(self.root, path)
        if path in self.docs:
            return self.docs[path]
        if self.allowed is not None and path not in self.allowed or not path.is_file():
            raise ValueError(f'缺少本地目标：{path.relative_to(self.root)}')
        ext = path.suffix.lower()
        entries = self.inline_entries if ext in {'.html','.htm'} else None
        doc = self.docs[path] = Document(template=ext in {'.svelte','.vue'},
                                         inline_entries=entries(path) if callable(entries) else entries)
        if ext not in {'.md','.html','.htm','.svg','.css'} and ext not in SOURCE:
            return doc
        text = self.overrides.get(path)
        if text is None:
            text = path.read_text(encoding='utf-8')
        try:
            if self.strict(path) or ext == '.svg':
                raw = text
                for address in self.public_links.get(path, ()):
                    raw = raw.replace(']('+address+')', '](approved)')
                match = external(raw)
                if match:
                    raise ValueError('外链：'+match[0][:100])
            if ext == '.md':
                doc.markdown(text)
            elif ext in {'.vue','.svelte'}:
                doc.feed(text)
            elif ext in SOURCE:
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
            if doc.dynamic and not self.strict(path):
                self.deferred.add('确认动态模块或资源地址：'+path.relative_to(self.root).as_posix())
            for kind, url in doc.urls:
                if kind=='request' and ext in SOURCE and self.profile=='offline':
                    # Window.fetch resolves relative to the document, not the module importing it.
                    doc.page_requests.append(url)
                    self.pending_requests.add(path)
                else:
                    self.link(path, url, kind)
        except ValueError as exc:
            raise ValueError(f'{path.relative_to(self.root)} → {exc}') from exc
        return doc

    def link(self, owner, url, kind='link'):
        if kind in {'css','image'} and url.lower().startswith('data:image/'):
            image_data(url)
            return
        parsed = urlsplit(url)
        # A user click or a business request does not add a runtime dependency to PDS.
        if kind == 'navigation' and url in self.public_links.get(owner, ()):
            return
        project = not self.strict(owner)
        host = self.profile == 'host' and project
        if project:
            web = parsed.scheme in ('http','https') and bool(parsed.hostname)
            decoded=unquote(parsed.path)
            local = (not parsed.scheme and not parsed.netloc and not decoded.startswith('//') and
                     '\\' not in decoded and '..' not in decoded.split('/'))
            if kind == 'navigation' and (web or parsed.scheme in ('mailto','tel')):
                return
            if kind == 'request' and not FILE_RESOURCE.search(decoded):
                if web or (local and decoded and (decoded.startswith('/api/') or not PurePosixPath(decoded).suffix)):
                    return
            if kind == 'module' and local and (BARE.fullmatch(url) or host and url.startswith(('@/','~/'))):
                self.deferred.add('构建器解析模块：'+url)
                return
            if host and kind=='navigation' and local and decoded.startswith('/') and not PurePosixPath(decoded).suffix:
                self.deferred.add('确认应用路由：'+decoded)
                return
        if host and url.startswith('/') and not url.startswith('//'):
            # Rebase only site-root URLs, then enforce both build and project boundaries.
            rel = url[1:] or 'index.html'
            parsed = urlsplit(local_url(rel))
            owner_dir = self.web_root
            inside(self.web_root, owner_dir/unquote(parsed.path))
        else:
            parsed = urlsplit(local_url(url))
            owner_dir = owner.parent
        if not parsed.path and not parsed.fragment and not parsed.query:
            raise ValueError('空链接')
        path = inside(self.root, owner_dir/unquote(parsed.path)) if parsed.path else owner
        if host and kind == 'module' and not path.suffix and not path.is_file():
            self.deferred.add('确认无扩展名模块：'+str(path.relative_to(self.root)))
            return
        if path.is_dir():
            path = inside(self.root, path/'index.html')
        doc = self.docs[owner]
        doc.links.add(path)
        # Follow local implementation dependencies, including CSS imports, but
        # never cross a navigation link into an unrelated page.
        if kind in {'script','module','style','css','asset'}:
            doc.dependencies.add(path)
        if kind == 'image':
            doc.images[url] = path
        if kind=='module':
            doc.external_module=True
        if kind=='script' and self.profile=='offline' and url in doc.classic_scripts and path in self.protected:
            self.deferred.add(f'{owner.relative_to(self.root)} 直接加载项目入口需用 type="module"，请在浏览器确认挂载。')
        if kind in {'script','module'}:
            doc.imports.add(path)
        if kind == 'style':
            doc.styles.add(path)
        if parsed.fragment:
            if host and kind == 'navigation' and parsed.fragment.startswith('/'):
                self.deferred.add('确认应用路由：#'+parsed.fragment)
            else:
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

    def check_offline_page(self, page):
        # Resolve shared scripts once per page. file:// policies still need a browser.
        label=page.relative_to(self.root).as_posix()
        if 'unbased' in self.docs[page].embedded:
            self.deferred.add(f'{label} 原样内嵌后 assetURL 基址变为页面。用 inline --project 项目目录 --entry {label} 重新生成并实测素材。')
        paths=[p for p in self.scripts(page) if not any(p.is_relative_to(d) for d in self.protected)]
        for path in paths:
            self.pending_requests.discard(path)
            for url in self.docs[path].page_requests:
                self.link(page,url,'request')
        scripts=[self.docs[p] for p in paths]
        if any(doc.external_module for doc in scripts):
            hint=('用本地服务确认挂载，双击交付需内嵌入口及业务模块并实测。' if self.protected
                  else '请双击打开页面，实测模块加载和相关操作。')
            self.deferred.add(f'{label} 引用了外部模块。'+hint)
        if any(doc.dynamic or doc.request for doc in scripts):
            self.deferred.add(f'{label} 含动态加载或业务请求。双击打开后在浏览器确认实际资源和操作结果。')

    def finish(self):
        # Scripts outside the page import graph (e.g. Workers) keep their own base.
        while self.pending_requests:
            path = self.pending_requests.pop()
            for url in self.docs[path].page_requests:
                self.link(path,url,'request')
        for owner, target, fragment in self.anchors:
            if fragment not in self.docs[target].ids:
                raise ValueError(f'{owner.relative_to(self.root)} → {target.relative_to(self.root)}#{fragment} 无此锚点')
