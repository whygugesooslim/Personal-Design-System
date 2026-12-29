"""Purpose-based access to compiled Common Tone records. No state, search or rendering."""
import re

import pds_intent as intent


def _usage_id(item, query):
    if 'number' in item and query == item['names'][0]:
        return f"{item['number']:02}"
    return query


def _options(system, catalog):
    """One row per purpose. Extra groups are views of that row, never separate copies."""
    k = catalog['knowledge']
    for group in ('构图', '创作', '细节', '工程'):
        for code, entry in k[group].items():
            groups = [group]
            if code in k['组合关联']:
                groups.append('组合')
            yield dict(id=code, groups=groups, **entry)
    for code, entry in catalog['workflows'].items():
        yield dict(id=code, groups=['任务'], when=entry['when'], text=entry['goal'])

    subgroups = {code:group for group, ids in k['控件分组'].items() for code in ids}
    for item in intent.materials(system, catalog):
        material = item['id']
        for query, option in intent.uses(item):
            code = _usage_id(item, query)
            if 'number' in item:
                motion = k['motion'][material]
                if query in item['portable'].get('variants', {}):
                    motion = motion['variants'][query]
                when = motion['when']
                groups = [*item['scenes'], '动效全部']
                if motion.get('early'):
                    groups.append(motion['early'])
                if code in k['控件关联']:
                    groups.append('控件')
                # 08 has two distinct contracts, though one installation.
                text = option['contract'] if 'variants' in item['portable'] else item['boundary']
            else:
                when = k['controls'][code]
                composite = 'use' in option and 'render' not in option
                groups = ['组合' if composite else subgroups.get(code, '控件')]
                text = option.get('use', item['boundary'])
            row = dict(id=code, groups=groups, when=when, text=text,
                       material=material, describe=query, aliases=intent.use_aliases(item, query, option))
            if 'number' in item and 'variants' not in item['portable']:
                row['name'] = item['name']
            if option.get('render'):
                row['render'] = option['render']
            elif 'use' in option:
                row['status'] = 'composition'
            yield row

    for rule in system['rules']:
        yield dict(id=rule['id'], groups=['规则'], when=rule['when'],
                   text=rule['rule'] + ' ' + rule['check'])
    for code, lesson in system['feedback'].items():
        yield dict(id=code, groups=['案例'], when=lesson['problem'], text=lesson['fix'],
                   problem=lesson['problem'], cause=lesson.get('cause', ''), rule=lesson['rule'],
                   check=lesson['check'], targets=lesson['targets'], via=lesson['via'])


def _key(name):
    name = intent.key(name)
    number = re.fullmatch(r'(?:effect[- ]?|#)?([0-9]{1,2})', name)
    return f"{int(number[1]):02}" if number else name


def _index(system, catalog):
    records, names = {}, {}
    for row in _options(system, catalog):
        code = row['id']
        if code in records:
            raise ValueError('重复的用途标识：'+code)
        records[code] = row
        for alias in (code, *row.get('aliases', ())):
            key = _key(alias)
            if not key or names.setdefault(key, code) != code:
                raise ValueError(f'用途标识或别名冲突：{alias}（{names.get(key)}、{code}）')
    return records, names


def validate(system, catalog):
    """Check the same compiled inputs used by the CLI, including all cross-links."""
    records, _ = _index(system, catalog)
    k = catalog['knowledge']
    rules = {r['id'] for r in system['rules']}
    items = {i['id'] for i in intent.materials(system, catalog)}
    for code, row in records.items():
        if not row['when'].strip() or not row['text'].strip():
            raise ValueError('缺少适用情境或正文：'+code)
        if set(row.get('materials', ())) - items or row.get('replaces', code) not in records:
            raise ValueError('用途引用不存在：'+code)
    for rule, codes in k['checks'].items():
        if rule not in rules or set(codes) - records.keys():
            raise ValueError('复查规则或关联用途不存在：'+rule)
    for code, ids in k['retest'].items():
        if code not in records or set(ids) - system['feedback'].keys():
            raise ValueError('纠错记录或关联用途不存在：'+code)
    for codes in (k['组合关联'], k['控件关联'], *k['控件分组'].values()):
        missing = set(codes) - records.keys()
        if missing:
            raise ValueError('分组中的用途不存在：' + '、'.join(sorted(missing)))


def list_options(system, catalog, group=''):
    """Only show the facts needed to select, not names of techniques, samples or defaults."""
    k = catalog['knowledge']
    pages = ['创作', '任务', '空间动效', '细节', '控件', '组合', '动效']
    scenes = list(dict.fromkeys(g for item in catalog['cases'] for g in item['scenes']))
    early = list(dict.fromkeys(m['early'] for m in k['motion'].values() if m.get('early')))
    related = {'构图':pages, '控件':[*k['控件分组'], '组合'], '组合':['控件'],
               '空间动效':early, '动效':scenes, '工程':['规则', '案例'],
               '全部':['构图', *pages, '工程', '规则', '案例', '动效全部', *early, *scenes, *k['控件分组']]}
    groups = [x.strip() for x in re.split('[,，]', group or '整页')]
    groups = ['构图' if g == '整页' else g for g in groups]
    for g in groups:
        if g not in related['全部'] and g != '全部':
            raise ValueError('未知组：'+g+'。用 brief --list 查看常用组，或用 brief --list 全部。')
    links = dict.fromkeys(link for g in groups for link in related.get(g, ()) if link not in groups)
    options = []
    for row in _options(system, catalog):
        selected = next((g for g in groups if g in row['groups'] or g == '全部'), None)
        if not selected:
            continue
        option = dict(id=row['id'], when=row['when'])
        if selected == '全部':
            option['group'] = row['groups'][0]
        options.append(option)
    return dict(options=options, groups=list(links))


def _implementation(items, name):
    """Resolve existing identifiers and aliases consistently with describe/render."""
    item = intent.lookup(items, name)
    if not item:
        return None
    request = intent.control(item, name)
    # A foundation's title can name the material without a specific control.
    # Match its ID for checks only, leaving the renderer and variants untouched.
    if not request and intent.key(name) == intent.key(item['name']):
        return item['id']
    for query, option in intent.uses(item):
        if request == option:
            return _usage_id(item, query)
    return None


def _checks(system, catalog, code, material=None):
    k = catalog['knowledge']
    rules = {name for name, uses in k['checks'].items() if code in uses}
    if material and material.startswith('effect-'):
        rules.add('G05')
    # A renderer such as field supports unrelated operations. Only list the
    # cases applicable to this use; the full incident record is a separate pick.
    cases = k['retest'].get(code)
    if cases is None:
        targets = {material} if material and (code == material or material.startswith('effect-')) else set()
        targets.update(i['id'] for i in system['foundations'] if material and i.get('effect') == material)
        cases = [n for n, case in system['feedback'].items() if not targets.isdisjoint(case['targets'])]
    # Keep general guidance addressable by ID. Only expand interaction and
    # reduced-motion checks when adopting an implementation.
    def review(rule):
        if material and (rule['id'].startswith('C') or rule['id'] == 'G05'):
            return rule['check']
        return rule['title']

    return dict(review={r['id']:review(r) for r in system['rules'] if r['id'] in rules},
                retest={n:system['feedback'][n]['check'] for n in cases})


def checks(system, catalog, name):
    """Implementation-time checks. Preserve ambiguous and unknown handling in the CLI."""
    items = intent.materials(system, catalog)
    code = _implementation(items, name)
    if not code:
        return {}
    return _checks(system, catalog, code, intent.lookup(items, name)['id'])


def pick(system, catalog, ids):
    """Keep input order and reject missing IDs without silently falling back to a search."""
    records, names = _index(system, catalog)
    selected = {}
    for name in ids:
        code = names.get(_key(name))
        if code not in records:
            raise ValueError('未知用途：'+name+'。请从 brief --list 选择标识。')
        selected[code] = records[code]
    if not selected:
        raise ValueError('请至少选择一个用途标识。')
    replaced = {row.get('replaces') for row in selected.values()}
    picks = []
    for code, entry in selected.items():
        if code in replaced:
            continue
        row = {k:v for k,v in entry.items() if k not in ('groups','when','aliases','replaces')}
        if 'materials' in entry:
            row.update(_checks(system, catalog, code))
        picks.append(row)
    return dict(picks=picks)
