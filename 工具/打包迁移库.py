#!/usr/bin/env python3
"""Build one cross-platform toolkit that uses only the Python standard library."""
from hashlib import sha256
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize
from zipfile import ZipFile

sys.dont_write_bytecode = True
from check_docs import (ROOT, inventory, check, check_documents, delivery_guides,
                        delivery_entries, delivery_archive, package_current, target, require)
from pds_local import apply_files, file_bytes
from project import ensure_current


def check_paths(entries):
    """Catch names that would be renamed or merged when unpacking on another OS."""
    seen = {}
    device = re.compile(r'(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]) *(?:\.|$)', re.I)
    for name in entries:
        parts = name.split('/')
        for i, part in enumerate(parts, 1):
            require(part and not part.endswith((' ', '.')) and not device.match(part)
                    and not re.search(r'[\x00-\x1f<>:"\\|?*]', part), f'工具包路径无法跨平台解压：{name}')
            prefix = '/'.join(parts[:i])
            key = normalize('NFC', prefix).casefold()
            # A directory can recur, but cannot alias a file or another spelling.
            spelling = prefix + ('/' if i < len(parts) else '')
            previous = seen.setdefault(key, spelling)
            require(previous == spelling, f'工具包路径冲突：{previous}、{spelling}')


def package():
    check(packaging=True)
    path = target()
    key = path.relative_to(ROOT).as_posix()
    before = {key: file_bytes(ROOT, key)}
    entries = delivery_entries(inventory(), delivery_guides())
    check_paths(entries)
    buf = delivery_archive(entries)
    require(package_current(buf, entries), '工具包内容不符')
    # The tutorials only exist in the delivery. Check links against the extracted files.
    with TemporaryDirectory() as folder, ZipFile(buf) as archive:
        archive.extractall(folder)
        root = Path(folder).resolve()/'Personal-Design-System'
        check_documents({p for p in root.rglob('*') if p.is_file()}, shipped=True, root=root)
    data = buf.getvalue()

    def verify_inputs():
        # Source-only inputs (e.g. catalog.json) are not present in the archive.
        ensure_current()
        require(target() == path and delivery_entries(inventory(), delivery_guides()) == entries,
                '打包期间交付内容已改变，请重新核对后打包。')

    apply_files(ROOT, before, {key: data}, verify=verify_inputs)
    print(f'{path.name} · {len(entries)} 项 · {len(data)} 字节 · SHA-256 {sha256(data).hexdigest()}')
    return path


if __name__ == '__main__':
    try:
        package()
    except (ValueError, KeyError, OSError, TypeError) as exc:
        raise SystemExit(str(exc))
