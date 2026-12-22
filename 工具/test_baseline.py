#!/usr/bin/env python3
"""Small offline regression test. Work exclusively in a disposable project directory."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.dont_write_bytecode = True
from check_docs import ROOT, SOURCE_KIB, LIMITS, budgets, inventory, targets, source_files
from pds_local import inside, write
from pds_links import Site
from preview import public_file

CLI=Path('.agents/skills/personal-frontend/scripts/pds.py')
OTHER=Path('.workbuddy/skills/personal-frontend/scripts/pds.py')


def command(root, *args, script=CLI, success=True):
    result = subprocess.run([sys.executable,'-B',str(script),*args],cwd=root,
                            text=True,capture_output=True,encoding='utf-8')
    if (result.returncode==0)!=success:
        raise AssertionError(f'{args}: {result.stdout[:500]} {result.stderr[:250]}')
    return result.stdout


def isolated_copy(folder, archive):
    kit = folder/'取用源'
    kit.mkdir()
    files = inventory()
    with ZipFile(archive) as z:
        expected={'个人前端双基准库/'+p.relative_to(ROOT).as_posix():p for p in files}
        if sorted(z.namelist())!=sorted(expected):
            raise AssertionError('离线包目录不符')
        for name,p in expected.items():
            data=z.read(name)
            if p not in {ROOT/'AGENTS.md',ROOT/'00_迁移使用说明.md'} and data!=p.read_bytes():
                raise AssertionError('请重打包：'+name)
            path=inside(kit,kit/p.relative_to(ROOT))
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
    dest=folder/'资料 项目'
    command(kit,'init',str(dest),'--id','docs','--purpose','整理资料',
            '--materials','button,field,effect-01,effect-47')
    command(kit,'init',str(dest),'--id','docs','--purpose','不得覆盖','--materials','button',success=False)
    shutil.rmtree(kit)
    dest=dest.rename(folder/'移走后的项目')
    for f in dest.rglob('*'):
        if f.is_symlink() or f.is_file() and any(str(base).encode() in f.read_bytes() for base in (ROOT,kit)):
            raise AssertionError(f'含源库路径或链接：{f}')
    markup=command(dest,'render','effect-01','--props','{"label":"筛选资料","content":"仅显示已收藏"}')
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>资料</title>
<link rel="stylesheet" href="design/index.css"><body class="pds" data-pds-project="docs">
<main><h1>项目资料</h1>'''+markup+'''</main>
<script type="module">import {mount} from "./design/index.js";mount(document);</script></body></html>'''
    write(dest,dest/'index.html',html)
    return dest


class Baseline(unittest.TestCase):
    def setUp(self):
        work=inside(ROOT,ROOT/'tmp/check')
        work.mkdir(parents=True,exist_ok=True)
        tmp=TemporaryDirectory(dir=work)
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_scenarios(self):
        for phrase in ('侧栏','侧边栏宽度','左侧栏'):
            with self.subTest(phrase=phrase):
                self.assertEqual(json.loads(command(ROOT,'search',phrase))['results'][0]['id'],'page-layouts')
        for query,expected in [('切换工单状态',[18,62]),('批量选择',[53]),('查看详细资料',[1,4]),
                                ('收藏成功',[9]),('数量变化',[41]),('处理进度',[54,63]),('下一篇',[47]),('effect-47',[47])]:
            with self.subTest(query=query):
                result=json.loads(command(ROOT,'search',query))['results']
                self.assertEqual([r['id'] for r in result[:len(expected)]],[f'effect-{n:02}' for n in expected])

    def test_independent_projects(self):
        for platform,archive in targets().items():
            with self.subTest(platform=platform):
                folder=self.root/platform
                folder.mkdir()
                dest=isolated_copy(folder,archive)
                self.assertEqual(json.loads(command(dest,'status'))['mode'],'project-copy')
                self.assertIn('--pds-sidebar-width',(dest/'system/layouts.css').read_text(encoding='utf-8'))
                self.assertIn('--pds-rail:24.074074vw;', (dest/'design/index.css').read_text(encoding='utf-8'))
                self.assertEqual(json.loads(command(dest,'search','抽屉',script=OTHER))['results'][0]['id'],'effect-01')
                self.assertIn('example',json.loads(command(dest,'describe','effect-01','--example')))
                self.assertEqual(json.loads(command(dest,'search','下一篇'))['results'][0]['id'],'effect-47')
                self.assertFalse(json.loads(command(dest,'search','批量选择'))['results'])
                self.assertFalse((dest/'system/refresh.js').exists())
                config=dest/'design/project.json'
                data=json.loads(config.read_text(encoding='utf-8'))
                data['tokens']['page']='1080px'
                write(dest,config,json.dumps(data))
                command(dest,'build',script=OTHER)
                command(dest,'preview')
                self.assertIn('1080px',(dest/'design/index.css').read_text(encoding='utf-8'))
                self.assertEqual(json.loads(command(dest,'check'))['businessPages'],['index.html'])
                site=Site(dest)
                for file in dest.rglob('*.md'):
                    site.inspect(file)
                site.finish()
                # A stray link from a project into the former source must fail.
                data['baseline']['path']='../../取用源'
                write(dest,config,json.dumps(data,ensure_ascii=False))
                command(dest,'build',success=False)
                self.assertFalse((folder/'取用源').exists())

    def test_links(self):
        page=self.root/'index.html'
        for body in ('<a href="#gone">x</a>', '<a href="#">x</a>', '<img src="//cdn.invalid/a">',
                     '<script type="module">import "./missing.js"</script>', '<label for="gone">x</label>',
                     '<i id="a"></i><i id="a"></i>', '<link rel="stylesheet" href="../outside.css">',
                     '<style>div{background:url(/outside.png)}</style>'):
            with self.subTest(body=body),self.assertRaises(ValueError):
                write(self.root,page,body)
                site=Site(self.root)
                site.inspect(page)
                site.finish()
        for addr in ('/tmp/work/file','/整页样板/02_维修工单/操作演示.webm','/整页样板/03_动效素材库/DESIGN.md','/归档/原始对照/demos.html','/工具/preview.py','/.agents/skills/personal-frontend/SKILL.md'):
            self.assertIsNone(public_file(addr))

    def test_documents(self):
        readme=ROOT/'README.md'
        limit=LIMITS['README.md']*1024
        threshold=(limit*9+9)//10
        self.assertFalse(budgets({readme},overrides={readme:'a'*(threshold-1)})['nearLimit'])
        sample='## 内容\n'+('完整的句子用于测试重复内容，工具只给出位置并保留原文。\n'*2)
        text=sample+'a'*(threshold-len(sample.encode()))
        result=budgets({readme},overrides={readme:text})
        self.assertEqual(result['审读位置']['README.md']['重复段落行号'],[[2,3]])
        with self.assertRaisesRegex(ValueError,'超过'):
            budgets({readme},overrides={readme:'a'*(LIMITS['README.md']*1024+1)})
        files=source_files(inventory())
        docs={p:LIMITS[p.name] for p in files if p.suffix=='.md'}
        def sample_total(percent):
            units=SOURCE_KIB*1024*percent/(300*sum(docs.values()))
            return {p:'字'*int(limit*units) for p,limit in docs.items()}
        self.assertTrue(any('活动文档' in msg for msg in budgets(files,overrides=sample_total(95))['nearLimit']))
        with self.assertRaisesRegex(ValueError,'活动文档'):
            budgets(files,overrides=sample_total(101))
        for bad in ('[未登记](lost.md)','[错锚点](README.md#none)','[远程](//outside.invalid/a)'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                site=Site(ROOT,{readme},{readme:bad})
                site.inspect(readme)
                site.finish()
        path=self.root/'wrong.json'
        command(ROOT,'--report',str(path),script='工具/check_docs.py',success=False)
        self.assertFalse(path.exists())

    def test_write_boundary(self):
        target=self.root/'business'
        target.mkdir()
        outside=self.root/'stand-in.txt'
        write(self.root,outside,'保留')
        with self.assertRaises(ValueError):
            write(target,outside,'越界')
        try:
            (target/'redirect').symlink_to(outside)
        except OSError:
            self.skipTest('当前系统无法创建测试链接')
        with self.assertRaises(ValueError):
            write(target,target/'redirect','越界')
        self.assertEqual(outside.read_text(encoding='utf-8'),'保留')


if __name__=='__main__':
    unittest.main(verbosity=2)
