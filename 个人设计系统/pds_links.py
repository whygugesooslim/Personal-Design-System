"""Offline link graph. Check literal resources without requesting them."""
from collections import Counter
from urllib.parse import unquote, urlsplit
from pathlib import PurePosixPath
import base64
import json
import re

from pds_compile import PROJECT_DATA, inline_body, inline_header
from pds_local import inside, local_url
from pds_review import Markup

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


LOAD = re.compile(r"""
    (?:\b(?P<module>import\s*(?:[^;"]*?\bfrom)?|export\s+[^;"]*?\bfrom)
      |\b(?P<call>import|fetch|importScripts|new\s+(?:Worker|SharedWorker))\s*\(
      |(?P<src>\.src)\s*=)
    \s*(?P<url>new\s+URL\s*\(\s*)?"(?P<index>\d+)"
""", re.X)
ROLE = re.compile(r'(?<!function )\bassetURL\s*\(\s*(?:"(\d+)"\s*\))?')
CSS = re.compile(r"""@import\s*["']([^"']+)["']|(?:@import\s*)?url\(\s*(?:(["'])(.*?)\2|([^\s)"']+))\s*\)""", re.I | re.S)
WEB = re.compile(r"""(?:https?|wss?|ftp|file)://[^\s"'<>]+""", re.I)


def reference(kind, url):
    if kind != 'navigation':
        return False
    parsed = urlsplit(url)
    return parsed.scheme in ('mailto','tel') or (parsed.scheme in ('http','https') and
            bool(parsed.netloc) and not re.search(r'[\s\\\x00-\x1f]', url))


def image_data(url):
    local_url(url, image=True)
    header, data = url.split(',', 1)
    if 'svg+xml' in header.lower():
        svg = (base64.b64decode(data, validate=True).decode('utf-8')
               if ';base64' in header.lower() else unquote(data))
        doc = Document()
        doc.feed(svg)
        doc.close()
        if doc.has_script:
            raise ValueError('内嵌 SVG 含脚本')
        for kind, target in doc.urls:
            if reference(kind, target):
                continue
            if not target.startswith('#'):
                raise ValueError('内嵌 SVG 含外链或非片内引用')
            if unquote(target[1:]) not in doc.ids:
                raise ValueError('内嵌 SVG 无此锚点：'+target)


class InlineError(ValueError):
    code = 'invalid-inline-entry'

    def at(self, root, page):
        label = page.relative_to(root).as_posix()
        return InlineError(f'{label} → {self}请保留原页，去掉 --apply，运行 inline --project "{root}" '
                           f'--entry "{label}" 输出新骨架，对照合并业务内容和许可。')


INLINE_MARK = re.compile(r'^[ \t]*(/\* (/?pds:(?:css|js))\b([^\r\n]*?) \*/)[ \t]*\r?$', re.M)


class Document(Markup):
    def __init__(self, *, template=False, inline_entries=None):
        super().__init__()
        self.template = template
        self.urls, self.ids, self.refs = [], [], []
        self.css_blocks = []
        self.styles, self.imports, self.links = set(), set(), set()
        self.assets, self.roles = None, set()
        self.inline_entries = inline_entries or {}
        self.embedded = set()
        self.sections, self.stale = {}, {}
        self.has_markup = self.has_script = False
        self.inert_depth = 0
        self.inline = self.expected_entry = None
        self.dynamic = self.external_module = self.request = False
        self.page_requests = []

    def css(self, text, selector=''):
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
        self.css_blocks.append(selector+'{'+text+'}' if selector else text)
        for match in CSS.finditer(text):
            self.urls.append(('style' if match[0].lower().startswith('@import') else 'css',
                              match[1] or match[3] or match[4]))

    def js(self, text):
        if record := PROJECT_DATA.search(text):
            try:
                self.assets = json.loads(record[1]).get('assets')
            except ValueError:
                self.assets = None
        if self.expected_entry:
            text = self.application_code(text)
        # Keep literals as numbered placeholders so an example inside a string
        # cannot manufacture an import. Resolve only literal module/asset paths.
        literals = []
        def mask(match):
            if match[1] or match['regex']:
                return ' '
            literals.append(match[0][1:-1])
            return f'"{len(literals)-1}"'
        text = JS_PART.sub(mask, text)
        for m in ROLE.finditer(text):
            role = literals[int(m[1])] if m[1] else None
            self.roles.add(None if role and '${' in role else role)
        for m in LOAD.finditer(text):
            url = literals[int(m['index'])]
            if m['src'] and not url:  # Clear a previous image.
                continue
            tail = text[m.end():]
            module_base = m['url'] and re.match(r'\s*,\s*import\.meta\.url\b', tail)
            if ('${' in url or re.match(r'\s*\+', tail) or
                    m['url'] and not module_base and not urlsplit(url).scheme and not url.startswith('//')):
                self.dynamic = True
                continue
            if m['module'] or m['call'] == 'import':
                kind = 'module'
            elif module_base:
                kind = 'asset'
            elif m['src']:
                kind = 'image'
            else:
                kind = 'request' if m['call'] == 'fetch' else 'asset'
            self.urls.append((kind, url))
        if re.search(r'\b(?:fetch|new\s+(?:(?:Shared)?Worker|XMLHttpRequest))\s*\(', text):
            self.request = True
        if re.search(r'\bimport\s*\(\s*(?![\s"])', text):
            self.dynamic = True

    def handle_starttag(self, tag, attrs):
        node = super().handle_starttag(tag, attrs)
        self.has_markup = True
        if tag == 'script':
            self.has_script = True
        a = node.a
        kind = a.get('type', '').strip().lower()
        active = not self.inert_depth
        style = (active and kind in ('', 'text/css') and 'disabled' not in a
                 and a.get('media', '').strip().lower() in ('', 'all'))
        script = active and kind in ('', 'module', 'text/javascript', 'application/javascript')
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
        for key in ('for','aria-controls','aria-labelledby','aria-describedby','aria-owns','list'):
            self.refs.extend(a.get(key,'').split())
        for key in ('href','src','xlink:href','poster','data-src','action','formaction'):
            if key not in a:
                continue
            if tag == 'link' and a.get('rel') == 'icon' and a[key] == 'data:,':
                continue
            if tag in {'a', 'area'} and key in {'href', 'xlink:href'} and 'ping' not in a:
                link = 'navigation'
            elif (tag == 'form' and key == 'action') or (tag in {'button', 'input'} and key == 'formaction'):
                link = 'form'
            elif tag == 'link' and style and a.get('rel', '').lower() == 'stylesheet':
                link = 'style'
            elif tag == 'script' and script and key == 'src':
                link = 'script' if kind == 'module' else 'classic'
                if kind == 'module':
                    self.external_module = True
            elif tag in {'img', 'image', 'source'} or key in {'poster', 'data-src'}:
                link = 'image'
            else:
                link = 'link'
            self.urls.append((link, a[key]))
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
        for key in ('fill','stroke','filter','clip-path','mask','cursor','marker-start','marker-mid','marker-end'):
            if key in a and 'url(' in a[key].lower():
                self.css(a[key])
        if tag in {'template', 'noscript'}:
            self.inert_depth += 1
        if tag == 'script' and script and 'src' not in a or tag == 'style' and active:
            self.inline = tag
            if (tag == 'script' and kind == 'module') or (tag == 'style' and style):
                self.expected_entry = self.inline_entries.get(tag)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag in {'template', 'noscript'}:
            self.inert_depth = max(0, self.inert_depth - 1)
        if tag == self.inline:
            self.inline = self.expected_entry = None

    def application_code(self, data):
        expected = self.expected_entry
        kind = 'css' if self.inline == 'style' else 'js'
        label = f'{kind.upper()} 生成区（pds:{kind}）'
        marks = list(INLINE_MARK.finditer(data))
        if marks:
            if (self.inline in self.embedded or [m[2] for m in marks] != ['pds:'+kind, '/pds:'+kind]
                    or marks[-1][3]):
                raise InlineError(f'{kind.upper()} 生成区标记有误，需要唯一一对 pds:{kind} 和 /pds:{kind}。')
            start, end = marks
            # A marker quoted inside application code is not an editable comment.
            if data[:start.start()].strip() and not any(
                    m.start() == start.start(1) and m[1] for m in JS_PART.finditer(data)):
                raise InlineError(label+'标记不是独立注释，请核对业务代码。')
            body = inline_body(data[start.end():end.start()])
            if start[3]:
                owner = self.inline_entries['id']
                if start[3].split()[:1] != [owner]:
                    raise InlineError(label+'项目标识不符，请核对项目目录。')
                if start[1] != inline_header(owner, kind, body):
                    raise InlineError(label+'内容或摘要有手工改动，请先将定制移到区外。')
                self.sections[self.inline] = self.getpos(), start.start(1), data[start.start(1):end.end(1)]
                if body != inline_body(expected):
                    self.stale[self.inline] = kind.upper()
            elif body != inline_body(expected):
                raise InlineError(label+'无摘要，内容已过期或被改动。')
            self.embedded.add(self.inline)
            return data[:start.start()] + data[end.end():]

        # Older pages placed the intact entry before the application code.
        body = data.lstrip()
        original = self.inline_entries.get('original') if self.inline == 'script' else None
        if original and original != expected and (body.startswith(original) or body.rstrip() == original.rstrip()):
            self.embedded.add('unbased')
            expected = original
        if body.startswith(expected) or body.rstrip() == expected.rstrip():
            if self.inline in self.embedded:
                raise InlineError(label+'重复。')
            self.embedded.add(self.inline)
            return body[len(expected):]
        if body.startswith('/* Generated project ') and body.startswith(expected.partition('\n')[0]):
            raise InlineError(label+'无标记，内容已过期或被改动。')
        return data

    def require_sections(self, text):
        if len(self.sections) != 2:
            raise InlineError('需要 CSS、JS 各一段带摘要的有效生成区，旧页面或缺少标记的页面不能原地更新。')
        if len(INLINE_MARK.findall(text)) > 4:
            raise InlineError('页面存在额外的生成区标记，请先核对。')
        if not any(n.root and n.owner == self.inline_entries['id'] for n in self.nodes):
            raise InlineError('未找到当前项目的 .pds 根，请核对项目标识。')

    def handle_data(self, data):
        if self.inline == 'script':
            self.js(data)
        if self.inline == 'style':
            self.css(self.application_code(data) if self.expected_entry else data)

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


def refresh_inline(text, entries, blocks):
    """Validate the whole page before editing only the parsed style and module spans."""
    doc = Document(inline_entries=entries)
    doc.feed(text)
    doc.close()
    doc.require_sections(text)
    if not doc.stale:
        return text
    lines = [0] + [m.end() for m in re.finditer('\n', text)]
    edits = []
    for tag in doc.stale:
        (line, col), offset, original = doc.sections[tag]
        start = lines[line-1] + col + offset
        if not text.startswith(original, start):
            raise InlineError('无法确认生成区位置。')
        newline = '\r\n' if '\r\n' in original else '\n'
        edits.append((start, start+len(original), blocks[tag].replace('\n', newline)))
    for start, end, block in sorted(edits, reverse=True):
        text = text[:start]+block+text[end:]
    return text


class Site:
    def __init__(self, root, allowed=None, overrides=None, *, profile='offline', web_root=None,
                 protected=(), inline_entries=None):
        self.root, self.allowed, self.overrides = root, allowed, overrides or {}
        self.profile, self.web_root = profile, web_root or root
        self.protected = protected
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
        label = path.relative_to(self.root).as_posix()
        try:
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
            if doc.stale:
                doc.require_sections(text)
            if self.strict(path) or ext == '.svg':
                if any(WEB.match(url.strip()) and not reference(kind, url) for kind, url in doc.urls):
                    raise ValueError('外链：请改用本地资源。')
            duplicates = [k for k,n in Counter(doc.ids).items() if n > 1 or not k]
            missing = set(doc.refs) - set(doc.ids)
            if duplicates or missing:
                raise ValueError(f'重复或空 ID {duplicates}，失效控件引用 {sorted(missing)}')
            if doc.dynamic and not self.strict(path):
                self.deferred.add('确认动态模块或资源地址：'+label)
        except InlineError as exc:
            raise exc.at(self.root, path) from exc
        except ValueError as exc:
            raise ValueError(f'{label} → {exc}') from exc
        if doc.stale:
            kinds = '、'.join(doc.stale.values())
            raise InlineError(f'{label} → {kinds} 生成区已过期。运行 inline --project "{self.root}" '
                              f'--entry "{label}" --apply，只替换已核对的生成区。')
        try:
            for kind, url in doc.urls:
                if kind in {'request','image'} and ext in SOURCE and self.profile=='offline':
                    # Plain fetch and image.src paths use the document's base.
                    doc.page_requests.append((kind, url))
                    self.pending_requests.add(path)
                else:
                    self.link(path, url, kind)
            if doc.roles:
                sources = [p for p in self.scripts(path) if isinstance(self.docs[p].assets, dict)]
                if len(sources) != 1 or None in doc.roles:
                    self.deferred.add(f'{label} 请在浏览器核对 assetURL 的素材角色和路径。')
                if len(sources) == 1:
                    source = sources[0]
                    for role in sorted(doc.roles - {None}):
                        asset = self.docs[source].assets.get(role)
                        if not isinstance(asset, dict) or not isinstance(asset.get('path'), str):
                            raise ValueError('未登记素材角色：'+role)
                        self.link(path, asset['path'], 'asset', base=source.parent)
        except InlineError:
            # The linked page has already supplied its own update command.
            raise
        except ValueError as exc:
            raise ValueError(f'{label} → {exc}') from exc
        return doc

    def link(self, owner, url, kind='link', *, base=None):
        if kind in {'css','image'} and url.lower().startswith('data:image/'):
            image_data(url)
            return
        if reference(kind, url):
            return
        parsed = urlsplit(url)
        project = not self.strict(owner)
        host = self.profile == 'host' and project
        business = project and owner.suffix.lower() not in {'.md', '.svg'}
        label = owner.relative_to(self.root).as_posix()
        rooted = url.startswith('/') and not url.startswith('//')
        if project:
            web = (parsed.scheme in ('http', 'https') and parsed.hostname
                   and not re.search(r'[\s\\\x00-\x1f]', url))
            decoded = unquote(parsed.path)
            local = (not parsed.scheme and not parsed.netloc and not decoded.startswith('//') and
                     '\\' not in decoded and '..' not in decoded.split('/'))
            if business and (web or (kind == 'form' and url in ('', '#'))):
                action = {'form': '表单提交', 'request': '网络请求'}.get(kind, '网络资源加载')
                self.deferred.add(f'{label} 确认{action}。')
                return
            if business and kind == 'navigation' and url == '#':
                self.deferred.add(f'{label} 确认链接操作。')
                return
            if kind == 'module' and local and (BARE.fullmatch(url) or host and url.startswith(('@/','~/'))):
                self.deferred.add('构建器解析模块：'+parsed.path)
                return
        if business and rooted:
            rel = url[1:] if parsed.path != '/' else 'index.html'+url[1:]
            parsed = urlsplit(local_url(rel))
            path = inside(self.web_root, self.web_root/unquote(parsed.path))
        else:
            parsed = urlsplit(local_url(url))
            path = (base or owner.parent)/unquote(parsed.path) if parsed.path else owner
        if not parsed.path and not parsed.fragment and not parsed.query:
            raise ValueError('空链接')
        path = inside(self.root, path)
        if business and local and not FILE_RESOURCE.search(decoded):
            if kind == 'form' and (decoded or not parsed.fragment):
                self.deferred.add(f'{label} 确认表单提交。')
                return
            if kind == 'request' and decoded and (decoded.startswith('/api/') or not PurePosixPath(decoded).suffix):
                self.deferred.add(f'{label} 确认业务请求。')
                return
        if host and kind == 'module' and not path.suffix and not path.is_file():
            self.deferred.add('确认无扩展名模块：'+str(path.relative_to(self.root)))
            return
        if path.is_dir():
            path = inside(self.root, path/'index.html')
        if business and local and kind == 'navigation' and rooted and not PurePosixPath(decoded).suffix and not path.is_file():
            self.deferred.add(f'{label} 确认应用路由。')
            return
        doc = self.docs[owner]
        doc.links.add(path)
        if kind == 'module':
            doc.external_module = True
        if kind == 'classic' and path in self.protected:
            raise ValueError(f'{url} 为模块入口，须用 type="module" 加载。')
        if kind in {'script', 'module', 'classic'}:
            doc.imports.add(path)
        if kind == 'style':
            doc.styles.add(path)
        if parsed.fragment:
            if business and kind == 'navigation' and parsed.fragment.startswith('/'):
                self.deferred.add(f'{label} 确认应用路由。')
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
            for kind,url in self.docs[path].page_requests:
                self.link(page,url,kind)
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
            for kind,url in self.docs[path].page_requests:
                self.link(path,url,kind)
        for owner, target, fragment in self.anchors:
            if fragment not in self.docs[target].ids:
                raise ValueError(f'{owner.relative_to(self.root)} → {target.relative_to(self.root)}#{fragment} 无此锚点')
