"""Shared boundary for project files and offline addresses. Standard library only."""
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit
import os
import re
import stat
import tempfile


def absolute(path):
    return Path(os.path.abspath(Path(path).expanduser()))


def _real(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise ValueError(f'路径不能经链接或联接点转向：{path}')
    # A hard-linked regular file is readable. Writes always replace the local entry.
    if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
        raise ValueError(f'只允许普通文件或目录：{path}')


def boundary(path):
    """Resolve the location above the selected project, never its final component."""
    root = absolute(path)
    root = root.parent.resolve() / root.name
    _real(root)
    return root


def inside(root, path):
    root, path = absolute(root), absolute(path)
    if not path.is_relative_to(root):
        raise ValueError(f'路径越过项目边界：{path}')
    _real(root)
    node = root
    for part in path.relative_to(root).parts:
        node /= part
        _real(node)
    return path


def write(root, path, text):
    write_bytes(root, path, text.encode('utf-8'))


def write_bytes(root, path, data):
    """Replace only a validated target. No scratch space outside its own directory."""
    path = inside(root, path)
    if path.is_file() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.pds-', delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.close()
            tmp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
            tmp.replace(inside(root, path))
        finally:
            tmp.unlink(missing_ok=True)


def file_bytes(root, key):
    path = inside(root, root/key)
    return path.read_bytes() if path.exists() else None


def apply_files(root, before, updates, *, writer=write_bytes, verify=None):
    """Preflight the complete snapshot. Undo only files changed by this operation."""
    def confirm(key):
        if file_bytes(root,key)!=before[key]:
            raise ValueError('文件在核对后发生变化，请重新预演：'+key)
    for key in before:
        confirm(key)
    attempted, created = [], []
    try:
        for key,data in updates.items():
            if data==before[key]:
                continue
            confirm(key)
            path=inside(root,root/key)
            for folder in reversed(path.parents):
                if folder.is_relative_to(root) and not folder.exists():
                    inside(root,folder).mkdir()
                    created.append(folder)
            # A writer may replace the destination before reporting a late failure.
            attempted.append(key)
            if data is None:
                path.unlink()
            else:
                writer(root,path,data)
        if verify:
            verify()
        for key in before:
            if file_bytes(root,key)!=updates.get(key,before[key]):
                raise ValueError('写后复核不一致：'+key)
    except BaseException as failure:
        pending = []
        for key in reversed(attempted):
            try:
                current = file_bytes(root,key)
                if current == before[key]:
                    continue
                if current != updates[key]:
                    pending.append(key)
                elif before[key] is None:
                    inside(root,root/key).unlink(missing_ok=True)
                else:
                    write_bytes(root,root/key,before[key])
            except (OSError, ValueError) as error:
                pending.append(f'{key}（{error}）')
        for folder in reversed(created):
            try:
                inside(root,folder).rmdir()
            except FileNotFoundError:
                continue
            except (OSError, ValueError) as error:
                pending.append(f'{folder.relative_to(root)}（{error}）')
        if pending:
            raise ValueError(f'{failure}。未恢复：{"、".join(pending)}') from failure
        raise


@contextmanager
def creating(destination):
    """Stage in the new, explicitly designated directory. Never erase pre-existing files."""
    target = boundary(destination)
    target.mkdir(parents=True, exist_ok=False)
    try:
        with tempfile.TemporaryDirectory(prefix='.pds-', dir=target) as tmp:
            stage = Path(tmp)
            yield stage
            for item in stage.iterdir():
                out = inside(target, target/item.name)
                if out.exists():
                    raise ValueError(f'目标已出现，未覆盖：{out}')
                item.rename(out)
    finally:
        try:
            target.rmdir()  # Only an empty directory created by this invocation.
        except OSError:
            pass


def local_url(value, image=False):
    """Accept relative files or anchors, plus the library's embedded images."""
    if not isinstance(value, str) or not value.strip() or value != value.strip() or value == '#':
        raise ValueError(f'请给出有效的项目内地址：{value!r}')
    if image and value.lower().startswith('data:image/'):
        if re.match(r'^data:image/(?:png|gif|jpeg|webp|avif|svg\+xml)(?:;charset=[\w-]+)?(?:;base64)?,.', value, re.I):
            return value
    decoded = unquote(value)
    if (decoded.startswith(('/', '\\')) or '\\' in decoded or
            any(ord(c) < 32 for c in decoded) or urlsplit(decoded).scheme or
            re.search(r'(?:^|/)[a-z][a-z0-9+.-]*:', decoded.split('?',1)[0], re.I)):
        raise ValueError(f'仅允许项目内相对地址：{value[:120]}')
    return value


def local_file(root, folder, value):
    parsed = urlsplit(local_url(value))
    if not parsed.path or parsed.fragment or parsed.query or '%' in value:
        raise ValueError(f'配置请使用未编码的本地文件名：{value}')
    return inside(root, folder/value)


def marked(text, name, *, tail=False):
    """Split only on named standalone markers, never on human headings or sentences."""
    start, end = f'<!-- pds:{name} -->', f'<!-- /pds:{name} -->'
    lines = text.splitlines(keepends=True)
    keys = [line.strip() for line in lines]
    if keys.count(start) != 1 or keys.count(end) != (0 if tail else 1):
        raise ValueError(f'文档区段缺失或重复：pds:{name}')
    i, j = keys.index(start), len(keys) if tail else keys.index(end)
    if j <= i or not ''.join(lines[i+1:j]).strip():
        raise ValueError(f'文档区段为空或顺序错误：pds:{name}')
    return ''.join(lines[:i]), ''.join(lines[i+1:j]), ''.join(lines[j+1:])
