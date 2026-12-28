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


def keywords(text):
    return [key(t) for t in re.split(r'[,，、;；\n&]|(?<=[0-9])\s+(?=(?:effect[-_ ]?|#)?[0-9])', text, flags=re.I)
            if t.strip()]


def contains(text, term):
    if not term:
        return False
    if not term.isascii():
        return term in text
    return bool(re.search(r'(?<![a-z0-9])'+re.escape(term)+r'(?![a-z0-9])', text))


def score(item, term):
    names = list(map(key, titles(item)))
    words = list(map(key, item['intents']))
    if term in names:
        return 110
    if term in words or term in item.get('scenes', ()) or term in item.get('applications', {}):
        return 100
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
    # Keep registered phrases such as “drag and drop” intact.
    terms = keywords(text)
    for term in terms:
        code = re.fullmatch(r'(?:effect[- ]?|#)?([0-9]{1,2})', term)
        ranks = {}
        if code:
            ranks[f'effect-{int(code[1]):02}'] = 120
        else:
            ranks = {item['id']:score(item, term) for item in items}
            if max(ranks.values()) < 100 and re.search(r'\s+(and|or|with)\s+', term):
                terms.extend(re.split(r'\s+(?:and|or|with)\s+', term))
                continue
            for name, page in catalog['profiles'].items():
                if term in map(key, (name, *page['terms'])):
                    ranks['page-layouts'] = 105
                    ranks[page['foundation']] = 100
                    if not brief:
                        for i, n in enumerate(page['priority']):
                            ident = f'effect-{n:02}'
                            ranks[ident] = max(ranks.get(ident, 0), 75-i)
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
