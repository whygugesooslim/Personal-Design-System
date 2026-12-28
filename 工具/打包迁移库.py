#!/usr/bin/env python3
"""Two offline packages, using only the verified, shared file set."""
import sys

sys.dont_write_bytecode = True
from check_docs import (ROOT, inventory, check, check_documents, delivery_guides,
                        delivery_entries, delivery_archive, package_current, targets, require)
from pds_local import apply_files, file_bytes, write_bytes


def package():
    print('源工程', check(packaging=True))
    files=inventory()
    paths={platform:target.relative_to(ROOT).as_posix() for platform,target in targets().items()}
    before={key:file_bytes(ROOT,key) for key in paths.values()}
    built = {}
    for platform, key in paths.items():
        overrides=delivery_guides(platform)
        print(platform, check_documents(files,shipped=True,overrides=overrides))
        entries=delivery_entries(files,overrides)
        buf=delivery_archive(entries)
        require(package_current(buf,entries), f'{platform} 交付内容不符')
        built[key]=buf.getvalue()
    apply_files(ROOT,before,built,writer=write_bytes)
    for key, data in built.items():
        print(f'{(ROOT/key).name} · {len(files)} 项 · {len(data)} 字节')


if __name__ == '__main__':
    try:package()
    except (ValueError, KeyError, OSError, TypeError) as exc:raise SystemExit(str(exc))
