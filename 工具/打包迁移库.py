#!/usr/bin/env python3
"""Two offline packages, using only the verified, shared file set."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import sys

sys.dont_write_bytecode = True
from check_docs import ROOT, DELIVERY, inventory, check, check_documents, targets, require
from pds_local import inside, write_bytes


def package():
    print('源工程', check())
    files=inventory()
    guide = ROOT/'00_迁移使用说明.md'
    introduction, platforms = guide.read_text(encoding='utf-8').split('Mac 在终端', 1)
    mac, both = platforms.split('Windows 在 PowerShell', 1)
    windows, common = both.split('新对话可以', 1)
    shared = (ROOT/'AGENTS.md').read_text(encoding='utf-8').split('\n## 源工程维护',1)[0]
    readme = ROOT/'README.md'
    intro = readme.read_text(encoding='utf-8').split('\n## 页面与交互 · Gallery', 1)[0].rstrip()+'\n'
    built = {}
    for platform, target in targets().items():
        inside(ROOT,target)
        header=introduction.replace('Mac 或 Windows', platform)
        instructions='Mac 在终端'+mac if platform=='Mac' else 'Windows 在 PowerShell'+windows
        overrides={readme:intro, guide: header+instructions+'新对话可以'+common, ROOT/'AGENTS.md':shared}
        print(platform, check_documents(files,shipped=True,overrides=overrides))
        entries={'个人前端双基准库/'+p.relative_to(ROOT).as_posix():
                 overrides[p].encode() if p in overrides else p.read_bytes() for p in sorted(files)}
        buf=BytesIO()
        with ZipFile(buf,'w',ZIP_DEFLATED,compresslevel=9) as archive:
            for name, data in entries.items():
                archive.writestr(name,data)
        with ZipFile(buf) as archive:
            require(archive.namelist()==list(entries) and all(archive.read(n)==data for n,data in entries.items()),
                    f'{platform} 交付内容不符')
        built[target]=buf.getvalue()
    inside(ROOT,DELIVERY).mkdir(parents=True,exist_ok=True)
    for target, data in built.items():
        write_bytes(ROOT,target,data)
        print(f'{target.name} · {len(files)} 项 · {len(data)} 字节')


if __name__ == '__main__':
    try:package()
    except (ValueError, KeyError, OSError, TypeError) as exc:raise SystemExit(str(exc))
