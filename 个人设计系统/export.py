"""Install a new design directory or explicitly preview and apply an upgrade."""
from pds_local import apply_files, boundary, inside
from project import (CONFIG, ROOT, Project, ensure_current, file_hashes, json_bytes,
                     require_release, runtime_files, update_project)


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
    project = Project(boundary(root)/CONFIG)
    plan = update_project(project, dict(project.config, baseline=project.release), apply=apply)
    if plan['conflicts']:
        plan['next'] = '先核对生成文件的本地改动或同名目录，再重新预演。'
    elif plan['changed'] and not plan['applied']:
        plan['next'] = f'确认变更后运行 upgrade --project "{project.root}" --apply。'
    else:
        plan['next'] = f'check --project "{project.root}"'
    return plan
