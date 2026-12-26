"""Group changes for review. An unknown or incomplete base always selects the full checks."""
import argparse
import difflib
import os
from pathlib import Path
import subprocess
import sys

from check_docs import ROOT, sample_block, sample_config

EXPLANATIONS = {'README.md','README.en.md','工具/维护.md'}


def git(*args, data=None):
    return subprocess.check_output(['git',*args],cwd=ROOT,input=data).decode('utf-8')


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
            before=subprocess.run(['git','show',base+':'+name],cwd=ROOT,capture_output=True)
            path=ROOT/name
            try:
                old,old_parts=business(before.stdout.decode())
                new,new_parts=business(path.read_text(encoding='utf-8') if path.is_file() else '')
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
    return '\n\n'.join(f'### {group}（{len(rows)}）\n\n'+'\n'.join(f'- `{name}`' for name in rows)
                       for group,rows in groups.items() if rows)


def explanations_only(base,files):
    return bool(base and files and set(files)<=EXPLANATIONS)


def main():
    parser=argparse.ArgumentParser(description='按源码、样板业务、生成区和图片查看差异')
    parser.add_argument('base',nargs='?',default='HEAD')
    parser.add_argument('--patch',action='store_true',help='附源码和样板业务补丁')
    parser.add_argument('--ci',action='store_true')
    args=parser.parse_args()
    base=base_revision(os.getenv('BASE') if args.ci else args.base)
    if args.ci and os.getenv('GITHUB_EVENT_NAME')=='push':
        # A failed push may have left untested code. Include it or fall back to all tests.
        reviewed=base_revision(os.getenv('REVIEW_KEY','').removeprefix('pds-review-v1-'))
        if reviewed!=base:
            base=reviewed if reviewed and base and subprocess.run(
                ['git','merge-base','--is-ancestor',reviewed,base],cwd=ROOT).returncode==0 else None
    if not base and not args.ci:
        parser.error('未找到可比较的提交')
    paths=git('diff','--no-renames','--name-only','-z',base,'--') if base else git('ls-files','-z')
    files=paths.strip('\0').split('\0') if paths else []
    report=summary(base,files,args.patch)
    print(report)
    if not args.ci:
        return
    for name in files:
        if name.endswith(('.js','.mjs')) and (ROOT/name).is_file():
            subprocess.run(['node','--input-type=module','--check'],input=(ROOT/name).read_bytes(),check=True)
    fast=explanations_only(base,files)
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as summary_file:
        print(report,file=summary_file)
    with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as output:
        print('full='+str(not fast).lower(),file=output)


if __name__=='__main__':
    main()
