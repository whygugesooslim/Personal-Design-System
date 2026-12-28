"""Review local changes, separating verified generated blocks from sample code."""
import argparse
import difflib
from pathlib import Path
import subprocess
import sys

from check_docs import ROOT, sample_block, sample_config


def git(*args, data=None):
    return subprocess.check_output(['git','--no-optional-locks',*args],cwd=ROOT,input=data).decode('utf-8')


def committed(ref, name):
    result=subprocess.run(['git','show',ref+':'+name],cwd=ROOT,capture_output=True)
    if result.returncode:
        # Only a path absent from this tree is an addition or deletion.
        if git('ls-tree','-z',ref,'--',':(literal)'+name):
            result.check_returncode()
        return b''
    return result.stdout


def base_revision(ref):
    if not ref:
        return None
    try:
        return git('rev-parse','--verify','--quiet','--end-of-options',ref+'^{commit}').strip()
    except subprocess.CalledProcessError:
        return None


def business(text):
    """Exclude only verified generated bodies and version stamps, retaining material choices."""
    if not text:
        return '',{}
    raw,config=sample_config(text)
    generated={'版本':(config['version'],config['release'])}
    for kind in ('css','js'):
        head,generated[kind],tail=sample_block(text,kind,config['id'])
        text=head+f'/* {kind} */'+tail
    normalized=raw
    for key in ('version','release'):
        normalized=normalized.replace(f'"{key}": "{config[key]}"',f'"{key}": "<version>"',1)
    text=text.replace(raw,normalized,1)
    return text.replace('personal-frontend-'+config['version'],'personal-frontend-<version>',1),generated


def summary(base, paths, patch=False):
    attrs=git('check-attr','-z','--stdin','linguist-generated',data=b''.join(item.encode()+b'\0' for item in paths)).split('\0')
    generated={name for name,value in zip(attrs[::3],attrs[2::3]) if value=='true'}
    groups={'源码和说明':[], '样板业务':[], '生成文件和内嵌区':[], '图片':[]}
    for name in paths:
        if Path(name).suffix.lower() in {'.gif','.jpg','.jpeg','.png','.webp','.svg'}:
            groups['图片'].append(name)
        elif name in generated:
            groups['生成文件和内嵌区'].append(name)
        elif name.startswith('整页样板/') and name.endswith('/index.html') and base:
            path=ROOT/name
            try:
                old,old_parts=business(committed(base,name).decode())
                after=path.read_text(encoding='utf-8') if path.is_file() else ''
                new,new_parts=business(after)
            except (ValueError,KeyError):
                # Older formats have no reliable split. Always include them in review.
                groups['源码和说明'].append(name)
                continue
            if old!=new:
                groups['样板业务'].append(name)
                if patch:
                    sys.stdout.writelines(difflib.unified_diff(old.splitlines(True),new.splitlines(True),name,name))
            changed=[k for k in sorted(old_parts.keys()|new_parts.keys()) if old_parts.get(k)!=new_parts.get(k)]
            if changed:
                groups['生成文件和内嵌区'].append(name+' · '+', '.join(changed))
        else:
            groups['源码和说明'].append(name)
    if patch and base and groups['源码和说明']:
        print(git('diff','--no-renames',base,'--',*groups['源码和说明']))
    groups['未跟踪，尚未进入提交']=git('ls-files','--others','--exclude-standard','-z').split('\0')[:-1]
    return '\n\n'.join(f'### {group}（{len(rows)}）\n\n'+'\n'.join(f'- `{name}`' for name in rows)
                       for group,rows in groups.items() if rows)


def main():
    parser=argparse.ArgumentParser(description='按源码、样板业务、生成区和图片查看差异')
    parser.add_argument('base',nargs='?',default='HEAD')
    parser.add_argument('--patch',action='store_true',help='附源码和样板业务补丁')
    args=parser.parse_args()
    base=base_revision(args.base)
    if not base:
        parser.error('未找到可比较的提交')
    paths=git('diff','--no-renames','--name-only','-z',base,'--').split('\0')[:-1]
    print(summary(base,paths,args.patch))


if __name__=='__main__':
    main()
