#!/usr/bin/env python3
"""Two offline packages, using only the verified, shared file set."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import sys

sys.dont_write_bytecode = True
from check_docs import (ROOT, DELIVERY, inventory, check, check_documents, delivery_guides,
                        delivery_entries, package_current, targets, require)
from pds_local import inside, write_bytes


def package():
    print('源工程', check(delivery=False))
    files=inventory()
    built = {}
    for platform, target in targets().items():
        inside(ROOT,target)
        overrides=delivery_guides(platform)
        print(platform, check_documents(files,shipped=True,overrides=overrides))
        entries=delivery_entries(files,overrides)
        buf=BytesIO()
        with ZipFile(buf,'w',ZIP_DEFLATED,compresslevel=9) as archive:
            for name, data in entries.items():
                archive.writestr(name,data)
        require(package_current(buf,entries), f'{platform} 交付内容不符')
        built[target]=buf.getvalue()
    inside(ROOT,DELIVERY).mkdir(parents=True,exist_ok=True)
    for target, data in built.items():
        write_bytes(ROOT,target,data)
        print(f'{target.name} · {len(files)} 项 · {len(data)} 字节')


if __name__ == '__main__':
    try:package()
    except (ValueError, KeyError, OSError, TypeError) as exc:raise SystemExit(str(exc))
