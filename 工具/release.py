#!/usr/bin/env python3
"""Publish an explicitly requested version after its main push passes Pages CI."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from shutil import which
import subprocess
from tempfile import TemporaryDirectory
import time

from check_docs import READMES, ROOT, rebuild, require
from 打包迁移库 import package

SYSTEM = '个人设计系统/source/system.json'
VERSION = r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}'


def run(*args, **kwargs):
    return subprocess.check_output(args, cwd=ROOT, encoding='utf-8', **kwargs).strip()


def number(version):
    require(re.fullmatch(VERSION, version), '版本号须为 X.Y.Z')
    return tuple(map(int, version.split('.')))


def clean_main():
    require(run('git', 'branch', '--show-current') == 'main' and not run('git', 'status', '--porcelain'),
            '请先在 main 整理并提交所有改动。')
    return run('git', 'rev-parse', 'HEAD')


def available(version, sha=None):
    refs = run('git', 'ls-remote', '--refs', 'origin', 'refs/heads/main', 'refs/tags/v*')
    if sha:
        require(f'{sha}\trefs/heads/main' in refs.splitlines(), '远端 main 已变化，停止发布。')
    for old in re.findall(r'refs/tags/v('+VERSION+r')$', refs, re.M):
        require(number(version) > number(old), f'已有标签 v{old}，不能发布 v{version}。')


def wait_for_pages(sha):
    # Wait briefly for GitHub to register the push, then let gh watch it.
    for _ in range(10):
        ident = run('gh', 'run', 'list', '--workflow', 'pages.yml', '--commit', sha, '--event', 'push',
                    '--branch', 'main', '--limit', '1', '--json', 'databaseId', '--jq', '.[0].databaseId // empty')
        if ident:
            break
        time.sleep(3)
    require(ident, f'未找到 {sha} 的 Pages 推送检查。确认 Actions 已启动后可续办同一版本。')
    subprocess.run(['gh', 'run', 'watch', ident, '--exit-status'], cwd=ROOT, check=True)
    result = json.loads(run('gh', 'run', 'view', ident, '--json', 'headSha,headBranch,event,conclusion,jobs'))
    require((result['headSha'], result['headBranch'], result['event'], result['conclusion']) ==
            (sha, 'main', 'push', 'success'), 'Pages 检查未通过或提交不匹配。')
    jobs = {job['name']: job for job in result['jobs']}
    require(any('chrome' in step['name'].lower() and step['conclusion'] == 'success'
                for step in jobs.get('build', {}).get('steps', [])), '未确认 Chrome 检查成功，停止发布。')
    require(jobs.get('deploy', {}).get('conclusion') == 'success', 'Pages 部署未成功，停止发布。')


def verify(tag, sha, name, digest):
    ref = 'refs/tags/'+tag
    require(run('git', 'ls-remote', '--refs', 'origin', ref) == f'{sha}\t{ref}', '远端标签与检查提交不符。')
    release = json.loads(run('gh', 'api', 'repos/{owner}/{repo}/releases/tags/'+tag))
    require(not release['draft'] and not release['prerelease'] and len(release['assets']) == 1,
            '未确认正式发布及唯一附件。')
    asset = release['assets'][0]
    require(asset['name'] == name and asset['state'] == 'uploaded', '附件名称或上传状态不符。')
    actual = asset.get('digest')
    if not actual:
        data = subprocess.check_output(['gh', 'release', 'download', tag, '--pattern', name, '--output', '-'], cwd=ROOT)
        actual = 'sha256:'+sha256(data).hexdigest()
    require(actual == 'sha256:'+digest, '附件 SHA-256 不符。')


def publish(version, notes):
    current = json.loads((ROOT/SYSTEM).read_text(encoding='utf-8'))['version']
    require(number(version) >= number(current), f'版本不能低于本地的 {current}。')
    require(notes.strip(), '发布说明不能为空。')
    require(which('gh'), '发布需要 GitHub CLI（gh）。')
    start = clean_main()
    origin = run('git', 'remote', 'get-url', 'origin')
    require(run('git', 'remote', 'get-url', '--push', 'origin') == origin, 'origin 读写地址不一致。')
    os.environ['GH_REPO'] = re.split(r'github\.com[:/]', origin)[-1].removesuffix('.git')
    available(version)
    samples = rebuild(version=version)
    path = package()
    require(path.name == f'Personal-Design-System-{version}.zip', '工具包版本不匹配。')
    digest = sha256(path.read_bytes()).hexdigest()
    paths = [SYSTEM, *READMES, '个人设计系统/templates/project.json',
             '个人设计系统/design/project.json', '动效演示台-v1/design/project.json', *samples]
    require(run('git', 'rev-parse', 'HEAD') == start and run('git', 'branch', '--show-current') == 'main',
            '构建期间分支或提交已改变。')
    if run('git', 'diff', '--name-only', 'HEAD', '--', *paths):
        run('git', 'commit', '--only', '-m', '发布 '+version, '--', *paths)
    sha = clean_main()
    run('git', 'push', '--no-follow-tags', 'origin', sha+':refs/heads/main')
    wait_for_pages(sha)
    available(version, sha)
    tag = 'v'+version
    with TemporaryDirectory() as tmp:
        asset = Path(tmp)/path.name
        asset.write_bytes(path.read_bytes())
        require(sha256(asset.read_bytes()).hexdigest() == digest, '等待期间工具包已改变，停止发布。')
        print(run('gh', 'release', 'create', tag, asset, '--target', sha, '--latest', '--title', tag,
                  '--notes-file', '-', input=f'{notes.rstrip()}\n\nSHA-256 (`{path.name}`)　`{digest}`\n'))
    verify(tag, sha, path.name, digest)
    print(f'{tag} · {sha}\n{digest}  {path.name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('--notes-file', type=Path, required=True)
    args = parser.parse_args()
    try:
        publish(args.version, args.notes_file.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'发布未完成。{error}\n若已调用创建命令，请先核对 GitHub 发布记录和附件，避免重复上传。')
