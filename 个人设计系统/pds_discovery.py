"""Bounded, read-only pointers to business UI code. Never import or run the project."""
from bisect import bisect_left
from collections import defaultdict
from html.parser import HTMLParser
from itertools import islice
from pathlib import Path
import os
import posixpath
import re

from pds_links import INLINE_MARK, JS_PART
from pds_local import boundary, inside


SHARED = ('ui', 'components', 'shared', 'common', 'templates', 'shared/ui', 'shared/components')
MODULES = ('.js', '.ts', '.jsx', '.tsx', '.mjs')
HTML = ('.html', '.htm')
IDENT = r'[a-zA-Z_$][\w$]{0,79}'
DEFINITION = re.compile(
    rf'(?<![.\w$])(?P<export>export\s+(?P<default>default\s+)?)?(?:async\s+)?'
    rf'(?:function\s+(?P<fn>{IDENT})\s*\(|(?:const|let|var)\s+(?P<var>{IDENT})\s*'
    rf'(?::[^;={{}}\n]+)?=\s*(?:async\s+)?(?:function\b|(?:\([^;]{{0,512}}?\)|{IDENT})\s*=>))')
BINDING = re.compile(
    rf'\b(import|export)\s*(?:({IDENT})\s*,?\s*)?(?:\{{([^{{}};]*)\}}\s*)?from\s*"(\d+)"')
CALL = re.compile(rf'(?<![\w$])<([A-Z][\w$]{{0,79}})(?=\s|/?>)|(?<![.\w$])({IDENT})\s*\(')
TEMPLATE = re.compile(r'\bdocument\s*\.\s*(getElementById|querySelector)\s*\(\s*"(\d+)"\s*\)')
SKIP = re.compile(r'(?:^|\.)(?:docs?|examples?|stories|min|bundle|generated|spec|test|config|d|[a-f0-9]{8,})\.', re.I)


def _candidates(root, entries):
    # Caller directories come first. No recursive walk, package lookup or script execution.
    for folder in ('pages', 'views', '', *SHARED):
        for prefix in ('src', '', 'app'):
            try:
                base = inside(root, root/prefix/folder)
                if not base.is_dir():
                    continue
                with os.scandir(base) as it:
                    files = sorted((Path(p.path) for p in islice(it, 256)),
                                   key=lambda p: (p.stem.lower() not in ('index', 'main', 'app'), p.name))
                if folder in SHARED:
                    index = next((f for f in files if f.stem == 'index' and f.suffix in MODULES
                                  and inside(root, f).is_file()), base)
                    entries.append(index.relative_to(root).as_posix())
                for file in files:
                    if file.suffix in MODULES + HTML and not file.name.startswith('.') and file.name.isprintable():
                        yield file.relative_to(root).as_posix()
            except (OSError, ValueError):
                continue


def _resolve(root, source):
    # Probe explicit relative targets only, including e.g. ./EntryRow/index.tsx.
    if not re.fullmatch(r'[\w./-]{1,256}', source) or source.count('/') > 5:
        return
    path = Path(source)
    if any(part.startswith('.') or part.lower() in {'design', 'build', 'dist', 'out', 'node_modules',
                                                   'docs', 'examples', 'vendor'} for part in path.parts):
        return
    if path.suffix in MODULES:
        return source
    candidates = [source + stem + ext for stem in ('', '/index') for ext in MODULES]
    try:
        matches = [name for name in candidates if inside(root, root/name).is_file()]
    except (OSError, ValueError):
        return
    if len(matches) == 1:
        return matches[0]


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.templates = {}
        self.blocks = []
        self.active = False
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('template', 'noscript', 'pre', 'code'):
            name = a.get('id')
            if tag == 'template' and not self.depth and name and re.fullmatch(r'[\w:-]{1,80}', name):
                self.templates[name] = None if name in self.templates else self.getpos()[0]
            self.depth += 1
        if tag == 'script':
            self.active = (not self.depth and 'src' not in a and (a.get('type') or '').lower()
                           in ('', 'module', 'text/javascript', 'application/javascript'))

    def handle_endtag(self, tag):
        if tag == 'script':
            self.active = False
        if tag in ('template', 'noscript', 'pre', 'code'):
            self.depth = max(self.depth-1, 0)

    def handle_data(self, data):
        if self.active:
            self.blocks.append((data, self.getpos()[0]))


def _scan(path, script, first, templates, definitions, calls, imports, exports):
    # Omit managed inline code and preserve line numbers for the application below it.
    marks = list(INLINE_MARK.finditer(script))
    if marks:
        if [m[2] for m in marks] != ['pds:js', '/pds:js']:
            return
        start, end = marks[0].start(), marks[1].end()
        script = script[:start] + '\n'*script.count('\n', start, end) + script[end:]
    if (script.lstrip().startswith('/* Generated project ') or len(script) > 256*1024
            or any(len(line) > 8192 for line in script.splitlines())):
        return
    literals = []

    def mask(m):
        value = ' '
        if not (m[1] or m['regex']):
            value = f'"{len(literals)}"'
            literals.append(m[0][1:-1])
        return value + '\n'*m[0].count('\n')

    code = JS_PART.sub(mask, script)
    breaks = [m.start() for m in re.finditer('\n', code)]

    def line(pos):
        return f'{path}:{first + bisect_left(breaks, pos)}'

    for m in TEMPLATE.finditer(code):
        name = literals[int(m[2])]
        if m[1] == 'querySelector':
            if not name.startswith('#'):
                continue
            name = name[1:]
        if templates.get(name):
            calls[(name, f'{path}:{templates[name]}')].append(line(m.start()))

    local = {}
    decl = set()
    for m in DEFINITION.finditer(code):
        name = m['fn'] or m['var']
        if m['fn']:
            decl.add(m.start('fn'))
        local[name] = None if name in local else (name, line(m.start('fn' if m['fn'] else 'var')))
        if m['export']:
            exports[path, 'default' if m['default'] else name] = (path, name)
    for m in re.finditer(rf'\bexport\s+default\s+({IDENT})\s*(?=;|$)', code, re.M):
        exports[path, 'default'] = (path, m[1])
    for m in re.finditer(r'\bexport\s*\{([^{};]*)\}(?!\s*from\b)', code):
        for name in (item.strip() for item in m[1].split(',')):
            if name in local:
                exports[path, name] = (path, name)
    # Resolve literal relative imports and named re-exports only. Never join symbols by name alone.
    bindings = {}
    for m in BINDING.finditer(code):
        url = literals[int(m[4])]
        if not url.startswith(('./', '../')) or len(url) > 256:
            continue
        source = posixpath.normpath(posixpath.join(posixpath.dirname(path), url))
        names = [('default', m[2])] if m[2] else []
        for pair in (m[3] or '').split(','):
            item = re.fullmatch(rf'({IDENT})(?:\s+as\s+({IDENT}))?', pair.strip())
            if item:
                names.append((item[1], item[2] or item[1]))
        for original, alias in names:
            if m[1] == 'export':
                exports[path, alias] = (source, original)
            else:
                bindings[alias] = (source, original)

    # Don't claim a binding in the presence of an obvious shadowing parameter.
    shadowed = set()
    for m in re.finditer(r'\bfunction\s*[\w$]*\s*\(([^()]*)\)|\(([^()]*)\)\s*=>', code):
        shadowed.update(re.findall(IDENT, m[1] or m[2] or ''))
    refs = defaultdict(list)
    for m in CALL.finditer(code):
        name = m[1] or m[2]
        if m.start() not in decl and name not in shadowed and (name in local or name in bindings):
            refs[name].append(line(m.start()))
    for name, key in local.items():
        if key and (name[0].isupper() or name.startswith(('render', 'create', 'draw', 'build'))
                    or (path, name) in exports or exports.get((path, 'default')) == (path, name)):
            definitions[path, name] = key
            calls[key].extend(refs[name])
    for alias, target in bindings.items():
        if alias not in local and (refs[alias] or alias[0].isupper()):
            imports.append((target, refs[alias]))


def discover(root: Path) -> dict:
    """Report static source evidence, not runtime use or an inventory of all components."""
    root = boundary(root)
    entries, imports, seen = [], [], set()
    definitions, exports, calls = {}, {}, defaultdict(list)
    remaining = 4 * 1024 * 1024

    def load(path):
        nonlocal remaining
        if path in seen or len(seen) >= 80 or SKIP.search(path.rsplit('/', 1)[-1]):
            return
        seen.add(path)
        try:
            file = inside(root, root/path)
            if not file.is_file():
                return
            size = file.stat().st_size
            if size > min(remaining, 2*1024*1024 if path.endswith(HTML) else 256*1024):
                return
            remaining -= size
            with file.open('rb') as f:
                text = f.read(size+1).decode('utf-8-sig')
            if len(text) > size or '\0' in text:
                return
        except (OSError, ValueError):
            return
        if path.endswith(HTML):
            page = _Page()
            try:
                page.feed(text)
                page.close()
            except (AssertionError, ValueError):
                return
            for name, line in page.templates.items():
                if line:
                    calls[name, f'{path}:{line}'] = []
            for script, line in page.blocks:
                _scan(path, script, line, page.templates, definitions, calls, imports, exports)
        else:
            _scan(path, text, 1, {}, definitions, calls, imports, exports)

    # Follow named bindings before trying unrelated siblings, with calls first.
    shared, resolved = set(), {}
    for path in _candidates(root, entries):
        load(path)
        imports.sort(key=lambda pair: bool(pair[1]))
        while imports:
            (source, name), sites = imports.pop()
            for _ in range(3):
                if source not in resolved and len(resolved) < 80:
                    resolved[source] = _resolve(root, source)
                module = resolved.get(source)
                if not module:
                    break
                load(module)
                target = exports.get((module, name))
                if not target:
                    break
                if target[0] == module:
                    if target in definitions:
                        shared.add(definitions[target])
                        calls[definitions[target]][:0] = sites
                    break
                source, name = target

    keys = sorted(calls, key=lambda key: (not calls[key], key not in shared))
    result = {}
    if entries:
        result['entries'] = entries[:4]
    if keys:
        result['components'] = [{'name': key[0], 'definition': key[1],
                                 'calls': list(dict.fromkeys(calls[key]))[:2]} for key in keys[:5]]
    return result
