#!/usr/bin/env python3
"""Copy the foundation and the dependencies of the requested materials."""
from pathlib import Path
import argparse
import json
import shutil
import sys
sys.dont_write_bytecode = True
from pds_local import boundary, creating, inside

from project import CORE_FILES, load_json, material_files

ROOT = Path(__file__).resolve().parent
GUIDES = ('手册.md', '材料采用.md', '经验与纠错.md')
TOOLS = ('project.py', 'pds_markup.py', 'foundation_examples.py', 'pds_local.py', 'pds_links.py', 'pds_review.py', 'pds_motion.py')


def ensure_current():
    # Development sources are intentionally absent from offline kits.
    if inside(ROOT, ROOT/'build.py').is_file():
        from build import stale_files
        stale = stale_files()
        if stale:
            raise ValueError('来源已修改，以下文件尚未同步：'+'、'.join(stale)+
                             '。在原库运行 python3 -B 工具/check_docs.py --rebuild。')


def export(destination, materials):
    ensure_current()
    target = boundary(destination)
    if target.exists():
        raise ValueError('目标已存在：'+str(target))
    dist = ROOT/'dist'
    portable = load_json(dist/'portable.json')
    system = load_json(dist/'system.json')
    known = set(portable) | {item['id'] for item in system['foundations']}
    unknown = set(materials) - known
    if unknown:
        raise ValueError('未知材料：'+', '.join(sorted(unknown)))
    # A factory backed entirely by the core is usable even without an extra import.
    subset = {ident: data for ident, data in portable.items()
              if ident in materials or not any(material_files(portable, [ident]))}
    css, js = material_files(portable, subset)
    catalog = load_json(dist/'catalog.json')
    # Keep the full lookup vocabulary offline, never a second copy of optional code.
    fields = ('id','number','chapter','name','english','adoption','intents','scenes','marker','applications','names')
    catalog['cases'] = [item if item['id'] in subset else {k:item[k] for k in fields}
                        for item in catalog['cases']]
    files = {name: dist/name for name in set(CORE_FILES) | set(css) | set(js) if name != 'portable.json'}
    files.update({name: ROOT/name for name in (*GUIDES, *TOOLS)})
    with creating(target) as stage:
        for name, source in sorted(files.items()):
            source = inside(ROOT, source)
            shutil.copyfile(source, stage/name)
        for name, data in [('portable.json', subset), ('catalog.json', catalog)]:
            (stage/name).write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n', encoding='utf-8')
    return load_json(target/'release.json')['version']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination')
    parser.add_argument('--materials', default='')
    args = parser.parse_args()
    try:
        version = export(args.destination, [x.strip() for x in args.materials.split(',') if x.strip()])
        print('已导出固定基准', version)
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(str(error))
