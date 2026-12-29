"""Literal catalog lookups shared by the library CLI and the gallery."""
import re


def key(text):
    return text.strip().lower().replace('_', '-')


def materials(system, catalog):
    # Checkbox and switch share the numbered implementation and its aliases.
    return [x for x in system['foundations'] if not x.get('effect')] + catalog['cases']


def titles(item):
    names = [item['id'], item['name'], item.get('english', ''), *item.get('names', ())]
    for c in item.get('controls', ()):
        if 'render' in c:
            names.extend((c['render'], c.get('factory', ''), *c.get('aliases', ())))
    return names


def renderers(item):
    if 'portable' in item:
        return [item['names'][0], *item['portable'].get('variants', {})]
    if 'sampleProps' in item:
        return [item['id']]
    return list(dict.fromkeys(c['render'] for c in item.get('controls', ()) if 'render' in c))


def control(item, text):
    """Return the named variant or its composition advice. Never turn a multi-select into select."""
    name = key(text)
    if 'portable' in item:
        spec = item['portable']
        for alias, variant in spec.get('variants', {}).items():
            # 08 groups the terms for its native single-select variant under direct.
            if (name in (key(alias), key(variant['factory'].split('.')[-1]))
                    or alias == 'select' and name in item.get('direct', ())):
                return dict(variant, render=alias)
        return dict(spec, render=item['names'][0], props=item['props'])
    if 'sampleProps' in item:
        return dict(render=item['id'], props=item['sampleProps'])
    for c in item.get('controls', ()):
        if name in map(key, (*c.get('aliases', ()), *c['terms'], c.get('render', ''), c.get('factory', ''))):
            return c
    return {}


def uses(item):
    """Yield one exact query and its contract per purpose, before merging implementations."""
    if 'portable' in item:
        for name in renderers(item):
            yield name, control(item, name)
        return
    # 'field' already describes search. Other foundation IDs can also describe
    # a surface without choosing one of its controls.
    default = control(item, item['id'])
    yield item['id'], default
    for option in item.get('controls', ()):
        if option is default:
            continue
        name = option.get('render')
        # E-mail, date and password are different uses of the same input factory.
        if not name or control(item, name) is not option:
            name = option['terms'][0]
        yield name, option


def use_aliases(item, query, option):
    """Literal names only. A search intent can describe several unrelated purposes."""
    if 'portable' in item:
        labels = [n for n in titles(item) if n and control(item, n) == option]
        if query in item['portable'].get('variants', {}):
            labels.extend(item.get('direct', ()))
        return labels
    labels = [item['name']] if query == item['id'] else []
    labels.extend(option.get('aliases', ()))
    labels.extend(option.get('terms', ()))
    if option.get('factory') and control(item, option['factory']) is option:
        labels.append(option['factory'])
    return labels


def lookup(items, text, *, explicit=False):
    """Installation accepts IDs, material names and renderer aliases only."""
    term = key(text)
    code = re.fullmatch(r'(?:effect[- ]?|#)?([0-9]{1,2})', term)
    if code:
        term = f'effect-{int(code[1]):02}'
    found = {}
    for item in items:
        if term and term in map(key, titles(item)):
            found[item['id']] = item
    if not found and not explicit:
        for item in items:
            if term in map(key, item['intents']):
                found[item['id']] = item
    if len(found) > 1:
        raise ValueError(f'{text} 对应多项，请指定材料 ID：'+', '.join(found))
    return next(iter(found.values()), None)


def vocabulary(items, catalog):
    words = {key(word) for item in items for word in
             (*titles(item), *item['intents'], *item.get('scenes', ()))}
    for name, record in catalog['workflows'].items():
        words.update(map(key, (name, *record['terms'])))
    return {w for w in words if len(w) >= 2}


def phrase_pattern(words):
    # Longer phrases precede their prefixes. Only match whole ASCII words.
    def alternatives(ascii_only):
        return '|'.join(re.escape(w) for w in sorted(words, reverse=True) if w.isascii() == ascii_only)
    return re.compile(r'(?<![a-z0-9])(?:(?:effect[- ]?|#)[0-9]{1,2}|' + alternatives(True)
                      + r')(?![a-z0-9])|(?<!\S)[0-9]{1,2}(?!\S)|' + alternatives(False))


def keywords(text, items, catalog):
    """Map each independent phrase to whether it has an exact catalog match."""
    text = key(text)
    if not text:
        return {}
    words = vocabulary(items, catalog)
    if text in words:
        return {text: True}
    pattern = None
    found = {}
    for part in re.split(r'[,，、;；\n&]', text):
        part = ' '.join(part.split())
        if not part:
            continue
        if part in words or part.isdecimal():
            found[part] = True
            continue
        pattern = pattern or phrase_pattern(words)
        matches = pattern.findall(part)
        if matches:
            found.update(dict.fromkeys(matches, True))
        elif len(part) >= (3 if part.isascii() else 2):
            found[part] = False
    return found


def relevant(terms, name, record, *, exact=False):
    labels = [key(t) for t in (name, *record.get('terms', ()))]
    if exact:
        return any(label in terms for label in labels)
    return any(contains(term, label) for term in terms for label in labels if len(label) >= 2)


def contains(text, term):
    if not term:
        return False
    if not term.isascii():
        return term in text
    return bool(re.search(r'(?<![a-z0-9])'+re.escape(term)+r'(?![a-z0-9])', text))


def score(item, term, exact):
    names = list(map(key, titles(item)))
    words = list(map(key, item['intents']))
    if term in names:
        return 110
    if term in words or term in item.get('scenes', ()):
        return 100
    if exact:
        return 0
    if any(contains(t, term) for t in names):
        return 85
    if any(contains(t, term) for t in words):
        return 80
    if contains(key(' '.join([item.get('request', ''), *item.get('keywords', ())])), term):
        return 60
    return 0


def search(items, catalog, text, *, brief=False):
    """Keep distinct controls with the same material ID, and all equally named matches."""
    matches = {}
    terms = keywords(text, items, catalog) if isinstance(text, str) else text
    for term, exact in terms.items():
        code = re.fullmatch(r'(?:effect[- ]?|#)?([0-9]{1,2})', term)
        ranks = {}
        if code:
            ranks[f'effect-{int(code[1]):02}'] = 120
        else:
            # A passing mention in a description is not an action (e.g. 批量选择 in 41).
            ranks = {item['id']:score(item, term, exact) for item in items}
        best = max(ranks.values(), default=0)
        for item in items:
            rank = ranks.get(item['id'], 0)
            if not rank or brief and rank < best:
                continue
            option = control(item, term)
            marker = (item['id'], option.get('render'), option.get('use'))
            if rank > matches.get(marker, (0,))[0]:
                matches[marker] = rank, item, option
    return [(i, c) for _, i, c in sorted(matches.values(), key=lambda row: (-row[0], row[1]['id']))]
