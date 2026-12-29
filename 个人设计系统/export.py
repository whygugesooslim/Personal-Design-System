"""Install a new design directory or explicitly preview and apply an upgrade."""
from pds_local import apply_files, boundary, inside
from project import (CONFIG, CONFLICT_HINT, ROOT, Project, compiled_project, ensure_current, json_bytes,
                     require_release, update_project)


# Released 2.x neutral overrides, for explicit upgrades only. Do not depend on the
# old toolkit still being installed, or parse user-editable CSS to recover them.
NEUTRAL_2 = {
    'canvas': '#f7f7f7', 'paper': '#fefefe', 'ink': '#292929', 'muted': '#636363',
    'accent': '#484848', 'primary': 'var(--pds-ink)', 'soft': '#ececec',
    'stage': '#f7f7f7', 'stage-line': '#e6e6e6', 'hover': 'rgb(30 30 30 / .035)',
    'checked': '#f1f1f1', 'switch-off': '#c2c2c2', 'line': '#dadada',
    'search-line': '#8d8d8d', 'control-line': '#858585', 'control-track': '#e2e2e2',
    'button-fill': '#f9f9f9', 'button-fill-open': '#ededed',
    'button-face-press': 'linear-gradient(180deg, #e6e6e6, #f1f1f1 70%, #f5f5f5)',
    'button-primary-face-press': 'linear-gradient(180deg, #171717, #242424 60%, #343434)',
}


def install(root, config, *, purpose='', entries=()):
    root = boundary(root)
    if root.exists() and not root.is_dir():
        raise ValueError('项目根须为目录：'+str(root))
    if inside(root, root/'design').exists():
        raise ValueError('已有 design 目录，未覆盖：'+str(root/'design'))
    release = ensure_current()
    if 'baseline' in config:
        require_release(config, release)
    config, files = compiled_project(root/CONFIG, dict(config, baseline=release))
    files[CONFIG] = json_bytes(config)
    if not inside(root, root/'DESIGN.md').exists():
        template = inside(ROOT, ROOT/'templates/DESIGN.md').read_text(encoding='utf-8')
        guide = template.format(id=config['id'], purpose=purpose)
        if entries:
            guide += '\n项目共用组件可从' + '、'.join(f'`{path}`' for path in entries) + '查找。\n'
        files['DESIGN.md'] = guide.encode()
    root.parent.mkdir(parents=True, exist_ok=True)
    apply_files(root, dict.fromkeys(files), files)
    return config


def upgrade_candidate(project):
    """Convert 2.x's two light themes only on an explicitly requested upgrade."""
    config = project.config
    candidate = dict(config, baseline=project.release)
    if not config['baseline']['version'].startswith('2.') or 'dark' not in project.system['themes']:
        return candidate
    if config['theme'] not in ('clay', 'neutral'):
        return candidate
    specs = project.system['tokens']
    overrides = config['tokens']
    if not isinstance(overrides, dict):
        raise ValueError('项目的 tokens 须为 JSON 对象。')
    # The old common colour overrides should never bleed into the new dark mode.
    moved = {k:v for k,v in overrides.items() if specs.get(k, {}).get('kind') in ('color', 'surface')}
    light = {**(NEUTRAL_2 if config['theme']=='neutral' else {}), **moved}
    if light:
        palette = dict(config.get('palette', {}))
        for key, value in light.items():
            palette[key] = {'clay':value, **palette.get(key, {})}
        candidate.update(theme='clay', palette=palette,
                         tokens={k:v for k,v in overrides.items() if k not in moved})
    return candidate


def upgrade(root, *, apply=False):
    project = Project(boundary(root)/CONFIG)
    source = project.config
    candidate = upgrade_candidate(project)
    plan = update_project(project, candidate, apply=apply)
    if source.get('palette') != candidate.get('palette'):
        plan['paletteMigration'] = dict(source=source['theme'], target=candidate['theme'],
                                        roles=list(candidate['palette']),
                                        movedTokens=[k for k in source['tokens'] if k not in candidate['tokens']])
    if plan['conflicts']:
        plan['next'] = CONFLICT_HINT+f'在目标库重新预演 upgrade --project "{project.root}"。'
    elif plan['changed'] and not plan['applied']:
        plan['next'] = f'确认变更后运行 upgrade --project "{project.root}" --apply。'
    else:
        plan['next'] = f'check --project "{project.root}"'
    return plan
