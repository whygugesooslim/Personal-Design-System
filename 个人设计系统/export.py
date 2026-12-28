"""Install a new design directory or explicitly preview and apply an upgrade."""
from pds_local import apply_files, boundary, inside
from project import (CONFIG, ROOT, ensure_current, file_hashes, installed_config, json_bytes,
                     project_config, require_release, runtime_files, update_project)


def install(root, config, *, purpose=''):
    root = boundary(root)
    if root.exists() and not root.is_dir():
        raise ValueError('项目根须为目录：'+str(root))
    if inside(root, root/'design').exists():
        raise ValueError('已有 design 目录，未覆盖：'+str(root/'design'))
    release = ensure_current()
    if 'baseline' in config:
        require_release(config, release)
    config = dict(config, baseline=release)
    files = runtime_files(root/CONFIG, config)
    config['files'] = file_hashes(files)
    files[CONFIG] = json_bytes(config)
    if not inside(root, root/'DESIGN.md').exists():
        template = inside(ROOT, ROOT/'templates/DESIGN.md').read_text(encoding='utf-8')
        files['DESIGN.md'] = template.format(id=config['id'], purpose=purpose).encode()
    root.parent.mkdir(parents=True, exist_ok=True)
    apply_files(root, dict.fromkeys(files), files)
    return config


def upgrade(root, *, apply=False):
    path = project_config(boundary(root)/CONFIG)
    config, raw = installed_config(path)
    return update_project(path, config, raw, ensure_current(), apply=apply)
