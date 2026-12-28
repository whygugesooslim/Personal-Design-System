#!/usr/bin/env python3
"""Copy the foundation and the dependencies of the requested materials."""
from pathlib import Path
import argparse
import json
import shutil
import sys
import subprocess
from tempfile import TemporaryDirectory
sys.dont_write_bytecode = True
from pds_local import apply_files, boundary, creating, file_bytes, inside, local_file, write_bytes

from project import (CONFIG, LOCK, CORE_FILES, PREVIEW_FILES, RUNTIME_FILES, compatibility, digest, json_bytes, load_json,
                     lock_bytes, material_files, project_mode, project_outputs, read_lock, require_compatible)

ROOT = Path(__file__).resolve().parent
GUIDES = ('手册.md', '材料采用.md', '经验与纠错.md')
TOOLS = ('project.py', 'pds_markup.py', 'foundation_examples.py', 'pds_local.py', 'pds_links.py', 'pds_review.py', 'pds_motion.py', 'pds_intent.py')


def ensure_current():
    # Development sources are intentionally absent from offline kits.
    if inside(ROOT, ROOT/'build.py').is_file():
        from build import query_snapshot
        _,stale = query_snapshot()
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


ENTRIES = tuple(f'{host}/skills/personal-frontend/{name}' for host in ('.agents','.workbuddy')
                for name in ('SKILL.md','scripts/pds.py','agents/openai.yaml'))
REFERENCE = 'design/reference.html'


def entry_files():
    return {name:inside(ROOT.parent,ROOT.parent/name).read_text(encoding='utf-8').encode() for name in ENTRIES}


def allowed_files(mode):
    names={'design/index.css','design/index.js'}
    if mode=='runtime':
        return set(RUNTIME_FILES)
    css,js=material_files(load_json(ROOT/'dist/portable.json'))
    names.update(ENTRIES)
    names.add(REFERENCE)
    names.update('design/preview/'+name for name in PREVIEW_FILES)
    names.update('system/'+name for name in (*CORE_FILES,*TOOLS,*GUIDES,*css,*js,*PREVIEW_FILES,'catalog.json'))
    return names


def delivery(root, config, *, installed=()):
    """Build every managed byte in memory before touching a project. User files stay outside the lock."""
    mode=project_mode(config)
    entry,outputs=project_outputs(root/CONFIG,candidate=config)
    files={}
    if mode=='full':
        if config['baseline']['path']!='../system':
            raise ValueError('完整副本的固定包须为项目内 system 目录。')
        paths,indexes=package(set(config['materials']).union(installed))
        files.update({'system/'+name:inside(ROOT,path).read_bytes() for name,path in paths.items()})
        files.update({'system/'+name:manifest(data) for name,data in indexes.items()})
        files.update({'design/preview/'+name:inside(ROOT,ROOT/'dist'/name).read_bytes() for name in PREVIEW_FILES})
        files.update(entry_files())
    else:
        files['design/icons.svg']=inside(ROOT,ROOT/'dist/icons.svg').read_text(encoding='utf-8').encode()
        files['design/LICENSE']=inside(ROOT.parent,ROOT.parent/'LICENSE').read_text(encoding='utf-8').encode()
    files.update({path.relative_to(root).as_posix():text.encode() for path,text in outputs.items()})
    return files


def file_hashes(files):
    return {key:digest(data) for key,data in files.items()}


def verify_entries(root):
    _,outputs=project_outputs(root/CONFIG)
    for path,text in outputs.items():
        if path.read_bytes()!=text.encode():
            raise ValueError('生成入口与实际安装结果不一致：'+path.name)


def install(root,config,*,notes=None):
    updates=delivery(root,config)
    updates[LOCK]=lock_bytes(root/CONFIG,config,load_json(ROOT/'dist/release.json'),file_hashes(updates))
    updates[CONFIG]=json_bytes(config)
    # Host documents participate in the initial write only, never in the lock.
    updates.update(notes or {})
    apply_files(root,dict.fromkeys(updates),updates,writer=write_bytes,verify=lambda:verify_entries(root))


def source_record(root,config,old_raw):
    mode=project_mode(config)
    lock=read_lock(old_raw,mode)
    if mode=='runtime':
        release={key:lock[key] for key in ('version','revision')}
    else:
        if config['baseline'].get('path')!='../system':
            raise ValueError('只能维护使用项目内 system 的完整副本。')
        release=load_json(inside(root,root/'system/release.json'))
        if lock and any(lock[key]!=release.get(key) for key in ('version','revision')):
            raise ValueError('项目清单与本地固定包构建不符。')
    if config['baseline']['version']!=release['version']:
        raise ValueError('项目配置与固定包版本不同。')
    return lock,release,compatibility(root/CONFIG,lock,release,load_json(ROOT/'dist/release.json'))


def changes(root, before, expected, files):
    """Compare the last installation, current tree and candidate. Never claim an unmanaged path."""
    result={name:[] for name in ('create','replace','remove','conflicts')}
    updates={}
    for key in sorted(expected.keys() | files.keys()):
        if inside(root,root/key).is_dir():
            result['conflicts'].append(key)
            continue
        existing=file_bytes(root,key)
        before[key]=existing
        target=files.get(key)
        if existing is not None and (key not in expected or digest(existing)!=expected[key]):
            result['conflicts'].append(key)
        elif existing!=target:
            action='create' if existing is None else 'remove' if target is None else 'replace'
            result[action].append(key)
            updates[key]=target
    return result,updates


def reproduce(root,config,source):
    """Only run an explicitly supplied source CLI. Never run scripts from the project being upgraded."""
    cli=inside(source,source/ENTRIES[1])
    if cli.is_relative_to(root):
        raise ValueError('请指定项目外的可信取用源。')
    def run(*args):
        proc=subprocess.run([sys.executable,'-I','-B',str(cli),*args],cwd=source,capture_output=True,encoding='utf-8')
        if proc.returncode:
            raise ValueError('旧取用源复建失败：'+proc.stderr.strip()[:350])
    with TemporaryDirectory(prefix='.pds-replay-',dir=root) as temp:
        copy=Path(temp)/'copy'
        adopted=list(dict.fromkeys([*config['materials'],*load_json(inside(root,root/'system/portable.json'))]))
        run('init',str(copy),'--id',config['id'],'--purpose','复核旧取用文件','--materials',','.join(adopted))
        # Take ownership only from the trusted install, before adding any host inputs.
        installed=read_lock(file_bytes(copy,LOCK),'full')
        if installed:
            managed=set(installed['files'])
        else:
            # Pre-lock kits also create host documents. Never manage those.
            managed=set(ENTRIES)|{'design/index.css','design/index.js'}
            for folder in ('system','design/preview'):
                managed.update(p.relative_to(copy).as_posix()
                               for p in inside(copy,copy/folder).glob('*') if p.is_file())
        (copy/CONFIG).write_bytes(json_bytes(config))
        # The old compiler checks existence only. Never send the business assets to the source.
        for asset in config.get('assets',{}).values():
            path=local_file(copy,copy/'design',asset['path'])
            if not path.exists():
                path.parent.mkdir(parents=True,exist_ok=True)
                path.touch()
        if config.get('navigation'):
            name=config['navigation']['source']
            path=local_file(copy,copy/'design',name)
            if path.exists():
                raise ValueError('导航数据与材料同名，请核对：'+name)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(local_file(root,root/'design',name).read_bytes())
        preview=inside(root,root/REFERENCE).is_file()
        run('preview' if preview else 'build','--project',str(copy))
        if preview:
            managed.add(REFERENCE)
        return {key:data for key in managed if (data:=file_bytes(copy,key)) is not None}


def legacy_files(root,config,origin,old_source):
    from pds_review import stamp
    system=load_json(inside(root,root/'system/system.json'))
    source=boundary(old_source) if old_source else None
    files={}
    if source and source.is_dir():
        dist=inside(source,source/'个人设计系统/dist')
        if (load_json(inside(source,dist/'release.json'))!=origin or
                load_json(inside(source,dist/'system.json'))!=system):
            return {},['system/release.json','system/system.json']
        files=reproduce(root,config,source)
    verified=set()
    unknown=[]
    candidates=allowed_files('full')|files.keys()
    for key in sorted(candidates):
        name=Path(key).name
        if (name in system.get('fingerprints',{}) and key.startswith(('system/','design/preview/'))
                and (data:=file_bytes(root,key)) is not None):
            if stamp(data.decode('utf-8').replace('\r\n','\n'))!=system['fingerprints'][name]:
                unknown.append(key)
            else:
                verified.add(key)
    if not files:
        pending=[key for key in sorted(candidates-verified) if inside(root,root/key).exists()]
        return {},pending or ['system/release.json']
    return file_hashes(files),sorted(set(unknown)|(verified-files.keys()))


def migrate(root, *, apply=False, old_source=None, add=(), remove=()):
    root=boundary(root)
    before={key:file_bytes(root,key) for key in (CONFIG,LOCK)}
    if not before[CONFIG]:
        raise ValueError('找不到 design/project.json。')
    current=json.loads(before[CONFIG])
    mode=project_mode(current)
    lock,origin,state=source_record(root,current,before[LOCK])
    target=load_json(ROOT/'dist/release.json')
    modifying=bool(add or remove)
    if modifying:
        require_compatible(state)
    selected=current['materials']
    added=[key for key in dict.fromkeys(add) if key not in selected]
    removed=[key for key in selected if key in remove]
    if remove:
        package(remove)  # Reject unknown names, including on a repeated command.
    config=dict(current,baseline=dict(current['baseline'],version=target['version']),
                materials=[key for key in selected if key not in removed]+added)
    # A project may have disabled an installed material by editing its config.
    installed=set()
    if mode=='full' and modifying:
        installed=set(load_json(inside(root,root/'system/portable.json')))-set(removed)
    files=delivery(root,config,installed=installed)
    report=dict(project=str(root),mode=mode,source=origin,target=target,applied=False,changed=False,
                added=added,removed=removed,**state)
    unknown=[]
    if lock:
        expected=lock['files']
        retired=expected.keys()-allowed_files(mode)
        if retired:
            if not old_source:
                raise ValueError('清单含未知文件，请用 --from 指定可信旧库核对：'+', '.join(sorted(retired)))
            previous,unknown=legacy_files(root,current,origin,old_source)
            if not unknown:
                unknown=sorted(key for key in retired if previous.get(key)!=expected[key])
    elif origin==target:
        original=delivery(root,current,installed=set(load_json(inside(root,root/'system/portable.json'))))
        expected=file_hashes(original)
    else:
        expected,unknown=legacy_files(root,current,origin,old_source)
    if unknown:
        return dict(report,create=[],replace=[],remove=[],conflicts=unknown,
                    next='请用 --from 指定当初取用的可信旧库，复核旧版文件和本地改动。')
    diff,updates=changes(root,before,expected,files)
    report.update(diff)
    if config!=current:
        updates[CONFIG]=json_bytes(config)
        diff['replace'].append(CONFIG)
    new_lock=lock_bytes(root/CONFIG,config,target,file_hashes(files),previous=lock,upgrade=not modifying)
    if new_lock!=before[LOCK]:
        diff['create' if before[LOCK] is None else 'replace'].append(LOCK)
        updates[LOCK]=new_lock
    report['changed']=bool(updates)
    if apply and not diff['conflicts'] and updates:
        apply_files(root,before,updates,writer=write_bytes,verify=lambda:verify_entries(root))
        report['applied']=True
    return report


def add(root, materials):
    result=migrate(root,apply=True,add=materials)
    if result['conflicts']:
        raise ValueError('存在同名文件或本地改动，未覆盖：'+'、'.join(result['conflicts']))
    return result['added']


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
