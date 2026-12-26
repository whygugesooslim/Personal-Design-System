#!/usr/bin/env python3
"""Copy the foundation and the dependencies of the requested materials."""
from pathlib import Path
import argparse
import json
import shutil
import sys
sys.dont_write_bytecode = True
from pds_local import boundary, creating, inside, write_bytes

from project import CORE_FILES, load_json, material_files, project_outputs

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


def package(materials):
    """The initial copy and a later addition use the exact same dependency closure."""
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
    css, js = material_files(portable, materials)
    catalog = load_json(dist/'catalog.json')
    # Keep the full lookup vocabulary offline, never a second copy of optional code.
    fields = ('id','number','chapter','name','english','adoption','intents','boundary','scenes','marker','applications','names')
    catalog['cases'] = [item if item['id'] in subset else {k:item[k] for k in fields}
                        for item in catalog['cases']]
    files = {name: dist/name for name in set(CORE_FILES) | set(css) | set(js) if name != 'portable.json'}
    files.update({name: ROOT/name for name in (*GUIDES, *TOOLS)})
    return files, {'portable.json':subset,'catalog.json':catalog}


def manifest(data):
    return (json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode('utf-8')


def export(destination, materials):
    ensure_current()
    target = boundary(destination)
    if target.exists():
        raise ValueError('目标已存在：'+str(target))
    files, indexes = package(materials)
    with creating(target) as stage:
        for name, source in sorted(files.items()):
            source = inside(ROOT, source)
            shutil.copyfile(source, stage/name)
        for name, data in indexes.items():
            (stage/name).write_bytes(manifest(data))
    return load_json(target/'release.json')['version']


def add(root, materials):
    """Extend one independent, matching copy. Never replace business or customized files."""
    root = boundary(root)
    config = inside(root, root/'design/project.json')
    base = inside(root, root/'system')
    before, built = project_outputs(config)
    if before['base'] != base or before['system'] != load_json(ROOT/'dist/system.json'):
        raise ValueError('须从与项目固定版本和内容一致的取用源追加材料。跨版本请另建副本核对差异。')
    current = before['config']
    added = [i for i in dict.fromkeys(materials) if i not in current['materials']]
    if not added:
        return []
    # Keep unselected implementations already in this copy. Only install new files.
    installed = set(before['portable']).union(current['materials'])
    old_files, old_indexes = package(installed)
    files, indexes = package(installed.union(added))
    updates = {}
    for name in sorted(files.keys()-old_files.keys()):
        dest = inside(root,base/name)
        content = inside(ROOT,files[name]).read_bytes()
        if dest.exists() and dest.read_bytes()!=content:
            raise ValueError('同名文件已有不同内容，未覆盖：'+name)
        updates[dest] = content
    for name, data in indexes.items():
        dest = inside(root,base/name)
        if load_json(dest) != old_indexes[name]:
            raise ValueError('本地索引与取用源不一致，未覆盖：'+name)
        if data != old_indexes[name]:
            updates[dest] = manifest(data)
    for path, text in built.items():
        if path.is_file() and path.read_text(encoding='utf-8') != text:
            raise ValueError('项目入口有本地改动或配置未构建，请先核对：'+path.name)
    updated = dict(current,materials=current['materials']+added)
    updates[config] = (json.dumps(updated,ensure_ascii=False,indent=2)+'\n').encode('utf-8')

    # Project compilation validates local assets, dependencies and optional reference together.
    # Journal just the affected files, including on a late failure during the rebuild.
    saved = {}
    def apply(path, data):
        path = inside(root,path)
        previous = path.read_bytes() if path.exists() else None
        if previous != data:
            write_bytes(root,path,data)
            saved[path] = previous
    try:
        for path,data in updates.items():
            apply(path,data)
        _, outputs = project_outputs(config)
        for path,text in outputs.items():
            apply(path,text.encode('utf-8'))
    except BaseException:
        for path, previous in reversed(saved.items()):
            if previous is None:
                inside(root,path).unlink(missing_ok=True)
            else:
                write_bytes(root,path,previous)
        raise
    return added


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
