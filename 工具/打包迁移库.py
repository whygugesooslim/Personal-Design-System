#!/usr/bin/env python3
"""Build one cross-platform toolkit that uses only the Python standard library."""
import sys

sys.dont_write_bytecode = True
from check_docs import (ROOT, inventory, check, check_documents, delivery_guides,
                        delivery_entries, delivery_archive, package_current, target, require)
from pds_local import apply_files, file_bytes


def package():
    check(packaging=True)
    path=target()
    key=path.relative_to(ROOT).as_posix()
    before={key:file_bytes(ROOT,key)}
    files=inventory()
    guides=delivery_guides()
    check_documents(files,shipped=True,overrides=guides)
    entries=delivery_entries(files,guides)
    buf=delivery_archive(entries)
    require(package_current(buf,entries), '工具包内容不符')
    data=buf.getvalue()
    apply_files(ROOT,before,{key:data})
    print(f'{path.name} · {len(files)} 项 · {len(data)} 字节')
    return path


if __name__ == '__main__':
    try:package()
    except (ValueError, KeyError, OSError, TypeError) as exc:raise SystemExit(str(exc))
