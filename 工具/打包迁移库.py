#!/usr/bin/env python3
"""Two offline packages, using only the verified, shared file set."""
import sys

sys.dont_write_bytecode = True
from check_docs import (ROOT, DELIVERY, inventory, check, check_documents, delivery_guides,
                        delivery_entries, delivery_archive, package_current, targets, require)
from pds_local import inside, write_bytes


def package():
    print('源工程', check(packaging=True))
    files=inventory()
    built = {}
    for platform, target in targets().items():
        inside(ROOT,target)
        overrides=delivery_guides(platform)
        print(platform, check_documents(files,shipped=True,overrides=overrides))
        entries=delivery_entries(files,overrides)
        buf=delivery_archive(entries)
        require(package_current(buf,entries), f'{platform} 交付内容不符')
        built[target]=buf.getvalue()
    inside(ROOT,DELIVERY).mkdir(parents=True,exist_ok=True)
    for target, data in built.items():
        write_bytes(ROOT,target,data)
        require(target.read_bytes()==data, f'写入后核对失败：{target.name}')
        print(f'{target.name} · {len(files)} 项 · {len(data)} 字节')


if __name__ == '__main__':
    try:package()
    except (ValueError, KeyError, OSError, TypeError) as exc:raise SystemExit(str(exc))
