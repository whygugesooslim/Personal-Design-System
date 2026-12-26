#!/usr/bin/env python3
"""Small offline regression test. Work exclusively in a disposable project directory."""
import json
from pathlib import Path
from runpy import run_path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from unittest.mock import patch

sys.dont_write_bytecode = True
from check_docs import (ROOT, SYSTEM, SOURCE_KIB, LIMITS, PUBLIC_LINKS, RECORDINGS, budgets, inventory, targets, check_tree,
                        source_files, delivery_guides, review_targets, delivery_archive, delivery_entries, package_current)
from pds_local import inside, marked, write
from pds_links import Site
from pds_markup import skeleton_card, infinite_list
from pds_review import Review, Markup
from pds_motion import action_materials, inspect_actions
from preview import public_file

CLI=Path('.agents/skills/personal-frontend/scripts/pds.py')
OTHER=Path('.workbuddy/skills/personal-frontend/scripts/pds.py')


def command(root, *args, script=CLI, success=True):
    result = subprocess.run([sys.executable,'-B',str(script),*args],cwd=root,
                            text=True,capture_output=True,encoding='utf-8')
    if (result.returncode==0)!=success:
        raise AssertionError(f'{args}: {result.stdout[:500]} {result.stderr[:250]}')
    return result.stdout if success else result.stderr


def isolated_copy(folder, platform, archive):
    kit = folder/'取用源'
    kit.mkdir()
    files = inventory()
    guides = delivery_guides(platform)
    entries=delivery_entries(files,guides)
    if not archive.exists() or not package_current(archive,entries):
        archive=delivery_archive(entries)
    with ZipFile(archive) as z:
        expected={'个人前端双基准库/'+p.relative_to(ROOT).as_posix():p for p in files}
        if sorted(z.namelist())!=sorted(expected):
            raise AssertionError('离线包目录不符')
        for name,p in expected.items():
            data=z.read(name)
            if data != (guides[p].encode() if p in guides else p.read_bytes()):
                raise AssertionError('请重打包：'+name)
            path=inside(kit,kit/p.relative_to(ROOT))
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
    for name in ('README.md', 'README.en.md'):
        readme = (kit/name).read_text(encoding='utf-8')
        if ('py -3 -B' in readme) != (platform=='Windows') or ('python3 -B' in readme) != (platform=='Mac'):
            raise AssertionError(f'离线包 {name} 缺少正确的平台命令')
    if command(kit,'brief','普通按钮')!=command(ROOT,'brief','普通按钮'):
        raise AssertionError('离线包与源库的入口结果不一致')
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
    field=command(dest,'render','field','--props','{"label":"搜索资料","ident":"search"}')
    if field.strip()!=json.loads(command(dest,'describe','field','--example'))['example']:
        raise AssertionError('搜索框与取用示例不同')
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>资料</title>
<link rel="stylesheet" href="design/index.css"><body class="pds" data-pds-project="docs">
<main><h1>项目资料</h1><div data-pds-theme-picker></div>'''+field+markup+'''</main>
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

    def test_brief(self):
        doc = (ROOT/'AGENTS.md').read_text(encoding='utf-8')
        core = marked(doc,'rules')[1]
        cases = [
            ('普通按钮的按压反馈', {'button'}, 'G03'),
            ('侧边栏宽度', {'page-layouts'}, 'G02'),
            ('搜索框', {'field'}, 'G03'),
            ('开关尺寸', {'switch','effect-52'}, 'G03'),
            ('陶土', {'semantic-tokens'}, 'G04'),
            ('切换工单状态', {'effect-18','effect-62'}, 'C02'),
            ('工单列表，侧栏、批量选择和状态切换', {'table','page-layouts','effect-18','effect-53'}, 'G02'),
            ('统计口径', {'effect-05','effect-47'}, 'G05'),
            ('导出数据', {'effect-09'}, 'G05'),
            ('照片网格', {'effect-38','effect-68'}, 'G02'),
            ('下一篇', {'effect-47'}, 'G05')]
        for phrase, expected, rule in cases:
            with self.subTest(phrase=phrase):
                raw = command(ROOT,'brief',phrase)
                data = json.loads(raw)
                self.assertLess(len(raw.encode()), 6*1024)
                self.assertEqual(data['rules'], [line for line in core.splitlines() if line.strip()])
                self.assertEqual({m['id'] for m in data['materials']}, expected)
                self.assertIn(rule, data['review'])
        self.assertEqual(command(ROOT,'brief','按钮'),command(ROOT,'brief','按钮',script=OTHER))
        field=json.loads(command(ROOT,'brief','搜索框'))
        self.assertIn('render field',field['materials'][0]['example'])
        self.assertIn('纯白底',''.join(field['rules']))
        segment=json.loads(command(ROOT,'brief','分段控件'))
        self.assertIn('G04',segment['review'])
        self.assertNotEqual(segment['parameters']['stage'],segment['parameters']['control-track'])
        self.assertIn('与结果同步',json.loads(command(ROOT,'brief','数字滚动'))['review']['C06'])
        self.assertFalse(json.loads(command(ROOT,'brief','不存在的材料'))['materials'])
        self.assertIn('标题',json.loads(command(ROOT,'brief','U30'))['feedback'])
        command(ROOT,'brief','U999',success=False)
        for broken in (doc.replace('<!-- pds:rules -->',''),doc+doc):
            with self.assertRaisesRegex(ValueError,'pds:rules'):
                marked(broken,'rules')

    def test_agent_queries(self):
        for words,ids in [('tabs and drawer',{'effect-01','effect-18'}),('switches',{'switch','effect-52'}),
                          ('export data',{'effect-09'}),('export PNG',{'effect-09','effect-59'}),
                          ('table',{'table'}),('search',{'field'})]:
            result=json.loads(command(ROOT,'brief',words))
            self.assertEqual({x['id'] for x in result['materials']},ids)
        dashboard=json.loads(command(ROOT,'brief','dark mode dashboard with cards and modal'))
        self.assertIn('dark',dashboard['unavailableTheme'])
        self.assertTrue({'page-layouts','effect-02','effect-12'} <= {x['id'] for x in dashboard['materials']})
        again=command(ROOT,'brief','search','--known-rules',result['rulesId'],'--compact')
        self.assertNotIn('rules',json.loads(again))
        self.assertNotIn('\n',again.rstrip())
        self.assertIn('rules',json.loads(command(ROOT,'brief','search','--known-rules','old')))
        self.assertEqual([i['id'] for i in json.loads(command(ROOT,'search','search'))['results']][:2],['field','effect-64'])
        self.assertEqual({i['id'] for i in json.loads(command(ROOT,'search','tabs and drawer'))['results']},{'effect-01','effect-18'})
        raw=command(ROOT,'--compact','describe','effect-01','--example')
        self.assertEqual(raw.count('"portable":'),1)
        self.assertIn('example',json.loads(raw))
        for args,status in [(('describe','missing'),1),(('describe',),2)]:
            proc=subprocess.run([sys.executable,'-B',str(CLI),*args],cwd=ROOT,capture_output=True)
            self.assertEqual((proc.returncode,proc.stdout),(status,b''))
            self.assertFalse(json.loads(proc.stderr)['ok'])

    def test_text_content(self):
        import pds_markup as ui
        sample='<em>正文</em>'
        rows=[{'value':'1','label':'资料','content':sample}]
        for factory,args,options in [
                (skeleton_card,(sample,),{}),(infinite_list,(rows,),{}),
                (ui.tabs,(rows,),{'label':'资料'}),(ui.accordion,(rows,),{}),
                (ui.drawer,('资料',sample),{'background':sample}),(ui.popover,('资料',sample),{}),
                (ui.disclosure,('资料',sample),{}),(ui.card_stack,(rows,),{}),
                (ui.scroll_reveal,([sample],),{}),(ui.scroll_hiding_header,('资料',sample),{}),
                (ui.glass_panel,(sample,),{'background':sample}),(ui.flip_card,(sample,sample),{}),
                (ui.surface_elevation,([sample]*3,),{}),(ui.stagger_reveal,([sample],),{}),
                (ui.masonry_layout,(rows,),{})]:
            with self.subTest(factory=factory.__name__):
                markup=factory(*args,**options)
                self.assertIn('&lt;em&gt;正文&lt;/em&gt;',markup)
                self.assertNotIn(sample,markup)
                self.assertIn(sample,factory(*args,trusted_html=True,**options))
                with self.assertRaises(ValueError):
                    factory(*args,trusted_html='false',**options)
        self.assertEqual(rows[0]['content'],sample)
        self.assertNotIn(sample,infinite_list([{'value':'1','label':sample}],trusted_html=True))
        command_label=ui.command_palette('命令',[],trigger='data-overlay-trigger')
        self.assertIn('>data-overlay-trigger</button>',command_label)
        inline=ui.underline_links([dict(href='#doc',label=sample,detail='panel')],inline=True)
        self.assertIn('aria-controls="panel"',inline)
        self.assertNotIn('role="presentation"',inline)

    def test_control_labels(self):
        import pds_markup as ui
        photos=[{'src':'one.jpg'},{'src':'two.jpg'}]
        self.assertNotIn('data-lightbox-next',ui.lightbox('Photo',photos[:1]))
        gallery=ui.lightbox('Photo',photos,previous_label='Back',next_label='Next')
        self.assertIn('data-lightbox-prev aria-label="Back"',gallery)
        self.assertIn('data-lightbox-next aria-label="Next"',gallery)
        for html in [ui.copy_button('x',success_label='Done <OK>'),ui.loading_button('Go',success_label='Done <OK>')]:
            self.assertIn('data-success-label="Done &lt;OK&gt;"',html)
        auto=ui.autocomplete_field('Query',[],empty_label='No results',loading_label='Searching',error_label='Retry')
        for key,value in [('empty','No results'),('loading','Searching'),('error','Retry')]:
            self.assertIn(f'data-{key}-label="{value}"',auto)
        labels=['Unset','Poor','Fair','Good','Great']
        strength=ui.password_strength(3,labels=labels)
        self.assertIn('data-level-4="Great"',strength)
        self.assertIn('<b>Good</b>',strength)
        with self.assertRaises(ValueError):
            ui.password_strength(labels=labels[:4])

    def test_material_order(self):
        from project import material_files,project_entries
        entry=project_entries(ROOT/'动效演示台-v1/design/project.json')
        for ext in ('css','js'):
            files=entry[ext]
            self.assertLess(files.index('overlay.'+ext),files.index('actions.'+ext))
            self.assertEqual(files.count('overlay.'+ext),1)
        css=entry['css']
        self.assertLess(css.index('choice.css'),css.index('overlay.css'))
        self.assertEqual(css.count('feedback.css'),1)
        self.assertNotIn('--pds-button-height:',css)
        for file in ('forms','results','steps'):
            self.assertLess(css.index('feedback.css'),css.index(file+'.css'))
        css,js=material_files(entry['portable'],['effect-09'])
        self.assertNotIn('overlay.css',css)
        self.assertNotIn('feedback.css',css)

    def test_stale_sources(self):
        # Simulate an edit in a disposable copy. Never rewrite a live rule as part of a test.
        folder = self.root/'源库'
        for name in ('个人设计系统','.agents'):
            shutil.copytree(ROOT/name,folder/name)
        shutil.copyfile(ROOT/'AGENTS.md',folder/'AGENTS.md')
        system = folder/'个人设计系统'
        command(folder,'brief','输入框')
        source = system/'source/lessons.json'
        lessons = json.loads(source.read_text(encoding='utf-8'))
        rule = next(r for r in lessons['rules'] if r['id']=='G03')
        rule['check']='在独立测试中复查新的焦点要求。'
        write(folder, source, json.dumps(lessons,ensure_ascii=False))
        stale = command(folder,'brief','输入框',success=False)
        self.assertIn('经验与纠错.md',stale)
        self.assertIn('system.json',stale)
        command(folder,'init',str(folder/'new'),'--id','new','--purpose','测试','--materials','button',success=False)
        self.assertFalse((folder/'new').exists())
        command(folder,script=system/'build.py')
        self.assertIn(rule['check'],json.loads(command(folder,'brief','输入框'))['review']['G03'])
        css = system/'source/primitives.css'
        write(folder,css,css.read_text(encoding='utf-8')+'\n')
        self.assertIn('primitives.css',command(folder,'brief','按钮',success=False))


    def test_scenarios(self):
        for phrase in ('侧栏','侧边栏宽度','左侧栏','拖动调宽','标题滚动'):
            with self.subTest(phrase=phrase):
                self.assertEqual(json.loads(command(ROOT,'search',phrase))['results'][0]['id'],'page-layouts')
        for query,expected in [('切换工单状态',[18,62]),('批量选择',[53]),('查看详细资料',[1,4]),
                                ('收藏成功',[9]),('数量变化',[41]),('处理进度',[54,63]),('下一篇',[47]),('effect-47',[47])]:
            with self.subTest(query=query):
                result=json.loads(command(ROOT,'search',query))['results']
                self.assertEqual([r['id'] for r in result[:len(expected)]],[f'effect-{n:02}' for n in expected])

    def test_source_project(self):
        # Exercise the public source path without a checkout, prebuilt dist, or migration ZIPs.
        src=self.root/'源码 副本'
        for name in ('.agents','.workbuddy','个人设计系统'):
            shutil.copytree(ROOT/name,src/name,ignore=shutil.ignore_patterns('dist','design','index.html','__pycache__'))
        shutil.copyfile(ROOT/'AGENTS.md',src/'AGENTS.md')
        cli=CLI.as_posix()
        pages={}
        for name,html in [('README.md','index.html'),('README.en.md','en.html')]:
            doc=(ROOT/name).read_text(encoding='utf-8')
            page=re.search(r'```html\n(.*?)\n```',doc,re.S)
            self.assertIsNotNone(page)
            pages[html]=page[1]
            for platform,change in [('Mac','cd ../my-project'),('Windows','Set-Location -LiteralPath ../my-project')]:
                block=marked(doc,platform)[1]
                for step in (cli+' brief ',cli+' init ../my-project',change,cli+' preview',cli+' check'):
                    self.assertIn(step,block,f'{name} / {platform}')
                    block=block.split(step,1)[1]
        self.assertFalse((src/'个人设计系统/dist').exists())
        subprocess.run([sys.executable,'-S','-B','个人设计系统/build.py'],cwd=src,check=True,stdout=subprocess.PIPE)
        command(src,'init','../my-project','--id','my-project','--purpose','批量整理资料',
                '--materials','page-layouts,button,field,table,effect-53')
        project=self.root/'my-project'
        shutil.rmtree(src)
        self.assertEqual(json.loads(command(project,'status'))['mode'],'project-copy')
        self.assertTrue(json.loads(command(project,'preview'))['preview'])
        self.assertTrue((project/'design/reference.html').is_file())
        for filename,markup in pages.items():
            write(project,project/filename,markup)
        report=json.loads(command(project,'check','--profile','offline'))
        self.assertTrue(report['ok'])
        self.assertEqual(set(report['businessPages']),set(pages))
        self.assertFalse(report['warnings'])

    def test_optional_exports(self):
        folder=self.root/'output/delivery'
        folder.mkdir(parents=True)
        current=folder/'个人前端双基准库_1.2.3_Mac.zip'
        old=folder/'个人前端双基准库_1.2.2_Mac.zip'
        with patch('check_docs.ROOT',self.root),patch('check_docs.DELIVERY',folder), \
             patch('check_docs.targets',return_value={'Mac':current}):
            check_tree(set())
            write(self.root,old,'previous local build')
            check_tree(set())
            with self.assertRaisesRegex(ValueError,'归档'):
                check_tree(set(),packaging=True)
            write(self.root,current,'current local build')
            with self.assertRaisesRegex(ValueError,'版本混杂'):
                check_tree(set())
            old.unlink()
            check_tree(set(),packaging=True)
            write(self.root,folder/'extra.zip','unrelated')
            with self.assertRaisesRegex(ValueError,'extra.zip'):
                check_tree(set())

    def test_independent_projects(self):
        for platform,archive in targets().items():
            with self.subTest(platform=platform):
                folder=self.root/platform
                folder.mkdir()
                dest=isolated_copy(folder,platform,archive)
                self.assertEqual(json.loads(command(dest,'status'))['mode'],'project-copy')
                self.assertIn('--pds-sidebar-width',(dest/'system/layouts.css').read_text(encoding='utf-8'))
                self.assertIn('--pds-rail:20vw;', (dest/'system/tokens.css').read_text(encoding='utf-8'))
                self.assertNotIn('--pds-rail:20vw;', (dest/'design/index.css').read_text(encoding='utf-8'))
                layout = json.loads(command(dest,'brief','拖动侧栏'))
                self.assertTrue(layout['materials'][0]['selected'])
                self.assertEqual(layout['parameters']['rail'],'20vw')
                example = json.loads(command(dest,'describe','page-layouts','--example'))['example']
                self.assertEqual(layout['materials'][0]['example'],example)
                primitives=(dest/'system/primitives.css').read_text(encoding='utf-8')
                self.assertIn(':where(.pds[data-pds-project],.pds[data-pds-project] *).pds-field',primitives)
                tokens=(dest/'system/tokens.css').read_text(encoding='utf-8')
                self.assertNotIn(':root',tokens)
                self.assertIn(':where(.pds[data-pds-project])',tokens)
                runtime = (dest/'system/runtime.js').read_text(encoding='utf-8')
                for marker in ('[data-pds-sidebar]', '[data-pds-title-list]'):
                    self.assertIn(marker,runtime)
                    self.assertIn(marker[1:-1],example)
                self.assertEqual(json.loads(command(dest,'search','抽屉',script=OTHER))['results'][0]['id'],'effect-01')
                self.assertIn('example',json.loads(command(dest,'describe','effect-01','--example')))
                self.assertEqual(json.loads(command(dest,'search','下一篇'))['results'][0]['id'],'effect-47')
                self.assertEqual(json.loads(command(dest,'search','批量选择'))['results'][0]['status'],'available')
                self.assertEqual(json.loads(command(dest,'search','刷新列表'))['results'][0]['status'],'indexed')
                self.assertFalse((dest/'system/refresh.js').exists())
                config=dest/'design/project.json'
                data=json.loads(config.read_text(encoding='utf-8'))
                color_info=json.loads(command(dest,'brief','配色'))
                self.assertEqual(color_info['theme'],'clay')
                system=json.loads((dest/'system/system.json').read_text(encoding='utf-8'))
                self.assertEqual(list(system['themes']),['clay','neutral'])
                self.assertEqual(data['theme'],system['project']['theme'])
                self.assertEqual(color_info['parameters']['accent'],system['tokens']['accent']['value'])
                self.assertEqual(color_info['parameters']['button-height'],'42px')
                self.assertIn('圆形滑块配胶囊轨道',''.join(color_info['rules']))
                self.assertEqual(color_info['parameters']['radius-control'],'12.12371px')
                self.assertEqual(color_info['parameters']['selection-inset'],'3.5px')
                for key, value in [('switch-width',36),('switch-height',20),('switch-inset',2)]:
                    self.assertEqual(color_info['parameters'][key],f'{value}px')
                    self.assertEqual(system['tokens'][key]['heightRatio'],[value,42])
                self.assertEqual(list(color_info['materials'][0]['themes']),list(system['themes']))
                self.assertIn('[data-pds-theme="neutral"]',(dest/'design/index.css').read_text(encoding='utf-8'))
                data['theme']='missing'
                write(dest,config,json.dumps(data))
                self.assertIn('未知主题',command(dest,'build',success=False))
                data['theme']='neutral'
                data['tokens']['accent']='#465363'
                data['tokens']['page']='1080px'
                write(dest,config,json.dumps(data))
                notes=dest/'DESIGN.md'
                write(dest,notes,notes.read_text(encoding='utf-8')+'\n此处并排查看两份资料。\n')
                summary=json.loads(command(dest,'brief','按钮、下一篇、effect-53',script=OTHER))
                self.assertEqual(summary['mode'],'project-copy')
                self.assertIn('整理资料',summary['project']['design'])
                self.assertIn('并排查看两份资料',summary['project']['design'])
                self.assertEqual(summary['project']['tokens']['page'],'1080px')
                self.assertNotIn('unavailable',summary)
                self.assertEqual([m['id'] for m in summary['materials'] if not m['selected']],['effect-53'])
                self.assertEqual(summary['rules'],json.loads(command(ROOT,'brief','按钮'))['rules'])
                self.assertIn('build',summary['warning'])
                self.assertNotIn('工具/维护.md',(dest/'AGENTS.md').read_text(encoding='utf-8'))
                command(dest,'build',script=OTHER)
                self.assertNotIn('warning',json.loads(command(dest,'brief','按钮')))
                command(dest,'preview')
                styles=(dest/'design/index.css').read_text(encoding='utf-8')
                self.assertIn('1080px',styles)
                self.assertEqual(summary['theme'],'neutral')
                self.assertIn('[data-pds-theme="clay"]',styles)
                self.assertIn('--pds-accent:#465363;',styles)
                self.assertEqual(styles.count('--pds-accent:'),1)
                self.assertIn('data-pds-theme-picker',(dest/'design/reference.html').read_text(encoding='utf-8'))
                report=json.loads(command(dest,'check'))
                self.assertEqual(report['businessPages'],['index.html'])
                self.assertEqual(report['geometryReview'],[])
                self.assertIn('PersonalDesign.checkGeometry()',report['remaining'])
                self.assertIn('checkGeometry',runtime)
                page=dest/'index.html'
                original=page.read_text(encoding='utf-8')
                self.assertIn('data-pds-search',original)
                self.assertIn('data-search-clear',original)
                bad=original.replace('data-search-clear','data-search-clear id="clear"',1)
                write(dest,page,bad+'''<style>#clear{height:20px;border-radius:0} #search{background:#eee}
                    .stage{--pds-stage:var(--pds-control-track)}</style>''')
                self.assertEqual([r['properties'] for r in json.loads(command(dest,'check'))['geometryReview']],
                                 [['border-radius','height'],['background'],['--pds-stage']])
                write(dest,page,original+'''<style>.pds-segment .thumb{border-radius:2px}
                    .main{--pds-selection-inset:2px}.other{height:15px}
                    .rail{--pds-switch-width:62px;--pds-switch-height:34px;--pds-switch-inset:3px}
                    .pds-switch-track{width:62px}.pds-switch>input{height:20px}</style>
                    <i class="pds-switch-track" style="corner-shape:squircle"></i>''')
                self.assertEqual([r['properties'] for r in json.loads(command(dest,'check'))['geometryReview']],
                                 [['border-radius'],['--pds-selection-inset'],
                                  ['--pds-switch-height','--pds-switch-inset','--pds-switch-width'],
                                  ['width'],['height'],['corner-shape']])
                write(dest,page,original)
                # Different sizes apply to the whole copy, including the always-available theme picker.
                for density,custom,height,inner,inset,radius in (
                    ('compact',{},36,30,3,'10.39175px'),
                    ('comfortable',{'button-height':'48px'},48,40,4,'13.85567px')):
                    data.update(density=density,tokens=custom)
                    write(dest,config,json.dumps(data))
                    command(dest,'build')
                    css=(dest/'design/index.css').read_text(encoding='utf-8')
                    for key in ('button-height','field-height','field-shell-height','tabs-height'):
                        self.assertIn(f'--pds-{key}:{height}px;',css)
                    self.assertIn(f'--pds-segment-height:{inner}px;',css)
                    self.assertIn(f'--pds-selection-inset:{inset}px;',css)
                    for key, size in [('switch-width',36),('switch-height',20),('switch-inset',2)]:
                        self.assertIn(f'--pds-{key}:{height*size/42:.5f}px;',css)
                    self.assertEqual(json.loads(command(dest,'brief','控件高度'))['parameters']['radius-control'],radius)
                for key in ('field-height','switch-width'):
                    data['tokens'][key]='44px'
                    write(dest,config,json.dumps(data))
                    self.assertIn('button-height',command(dest,'build',success=False))
                    del data['tokens'][key]
                site=Site(dest)
                for file in dest.rglob('*.md'):
                    site.inspect(file)
                site.finish()
                # A stray link from a project into the former source must fail.
                data['baseline']['path']='../../取用源'
                write(dest,config,json.dumps(data,ensure_ascii=False))
                command(dest,'build',success=False)
                self.assertFalse((folder/'取用源').exists())

    def test_review_cache(self):
        # Count actual calls, independently of what the CLI reports as 'ran'.
        for value,full,expected in [('a',False,[1,'a']),('a',False,[]),
                                    ('b',False,['b']),('b',True,[1,'b'])]:
            review=Review(self.root,{'U33':{},'U34':{}})
            calls=[]
            def probe(v):
                calls.append(v)
            for code,item in [('U33',1),('U34',value)]:
                review.add(code,self.root/'index.html','button',item,probe)
            report=review.run(full=full)
            self.assertEqual(calls,expected)
            self.assertEqual(len(report['ran']),len(expected))

        import pds_review as checks
        def inspect_color():
            review=Review(self.root,{})
            review.add('U16',self.root/'page.css','color',['#888'],checks.tint)
            review.add('U33',self.root/'page.css','switch',True,lambda value:None)
            return review.run(cache='color.json')
        self.assertFalse(inspect_color()['warnings'])
        self.assertEqual(inspect_color()['ran'],[])
        with patch.object(checks,'rgb',lambda token:(0,220,0)):
            changed=inspect_color()
            self.assertEqual(changed['ran'],['U16'])
            self.assertEqual(changed['warnings'][0]['id'],'U16')
        self.assertEqual(inspect_color()['ran'],['U16'])

    def test_case_scope(self):
        # Run the checks through the actual CLI in an independent project.
        dest=self.root/'工作台'
        command(ROOT,'init',str(dest),'--id','desk','--purpose','整理','--materials',
                'field,switch,button,effect-52,effect-11,effect-70,effect-47')
        switch=command(dest,'render','effect-52','--props','{"label":"更新资料"}')
        field=command(dest,'render','field','--props','{"label":"检索","ident":"q"}')
        page=dest/'index.html'
        def verify(css='',body=switch+field,copy='普通正文',flags=()):
            html=f'''<!doctype html><html><head><link rel="stylesheet" href="design/index.css"><style>{css}</style></head>
<body class="pds" data-pds-project="desk"><main><h1>资料</h1><section id="settings">{body}</section><p>{copy}</p></main>
<script type="module">import {{mount}} from "./design/index.js";mount(document);</script></body></html>'''
            write(dest,page,html)
            return json.loads(command(dest,'check',*flags))
        first=verify()
        self.assertEqual(first['mode'],'full')
        self.assertEqual(first['warnings'],[])
        self.assertIn('U33',first['ran'])
        self.assertEqual(verify(copy='正文调整')['ran'],[])
        bad='#settings{--pds-switch-width:62px;--pds-switch-height:34px}'
        changed=verify(bad)
        self.assertTrue(changed['ok'])
        self.assertEqual(changed['status'],'warning')
        self.assertEqual(changed['ran'],['U33'])
        self.assertIn('checkGeometry(document, ["U33"])',changed['remaining'])
        self.assertEqual(changed['warnings'][0]['file'],'index.html')
        self.assertEqual(changed['warnings'][0]['at'],'#settings')
        repeated=verify(bad)
        self.assertEqual(repeated['ran'],[])
        self.assertNotIn('checkGeometry',repeated['remaining'])
        self.assertEqual(repeated['warnings'],changed['warnings'])
        other=verify(bad+'.pds-search{background:#efe6db}')
        self.assertNotIn('U33',other['ran'])
        self.assertEqual({r['id'] for r in other['warnings']},{'U33','U34'})
        self.assertEqual(verify(body=field)['warnings'],[])
        self.assertNotIn('U04',verify()['ran'])
        hidden=verify(body=field+'<template><h2>不应<br>报警</h2></template><script type="application/json">"<input type=search>"</script>')
        self.assertEqual(hidden['warnings'],[])
        probe=verify(body='<select></select><input type="search"><a href="index.html" rel="next">下一篇</a>'
                     '<div class="pds-feedback"><button data-step-next>下一步</button></div>'
                     '<aside class="sidebar">目录</aside><h2>题名<br>换行</h2>',css='.note{box-shadow:0 0 2px rgb(98 123 102)}')
        self.assertTrue({'U16','U28','U30','U31','U34','U36','U39'}<={w['id'] for w in probe['warnings']})
        self.assertEqual(verify()['warnings'],[])
        cache=dest/'tmp/check/pds-review.json'
        self.assertNotIn('普通正文',cache.read_text(encoding='utf-8'))
        self.assertNotIn('更新资料',cache.read_text(encoding='utf-8'))
        self.assertIn('U33',json.loads(command(dest,'brief','开关尺寸'))['cases'])
        self.assertIn('checkGeometry',json.loads(command(dest,'brief','U33'))['checks'])
        source=dest/'system/refresh.js'
        original=source.read_text(encoding='utf-8')
        write(dest,source,original.replace('await response','await  response'))
        whitespace=verify()
        self.assertNotIn('U14',{m['id'] for m in whitespace['warnings']})
        self.assertNotIn('U33',whitespace['ran'])
        write(dest,source,original.replace('pointercancel','removed'))
        self.assertEqual({m['id'] for m in verify()['warnings']},{'U14','U18'})
        write(dest,source,original)
        self.assertEqual(verify()['warnings'],[])
        # Changing one control in a shared stylesheet must not wake up its neighbours.
        choice=dest/'system/choice.css'
        original=choice.read_text(encoding='utf-8')
        write(dest,choice,original.replace('width:var(--pds-switch-width)','width:62px'))
        shared=verify()
        self.assertEqual(shared['ran'],['U18','U33'])
        self.assertEqual({m['id'] for m in shared['warnings']},{'U18','U33'})
        write(dest,choice,original)
        self.assertEqual(verify()['warnings'],[])
        self.assertEqual(verify()['ran'],[])
        hero=dest/'cover.jpg'
        write(dest,hero,'first')
        cover=switch+field+'<img class="hero" src="cover.jpg" alt="封面">'
        self.assertEqual([r['id'] for r in verify(body=cover)['manual']],['U41'])
        self.assertEqual(verify(body=cover)['manual'],[])
        write(dest,hero,'second')
        self.assertEqual(verify(body=cover)['ran'],['U41'])
        search=verify('#q{background:#eee}',body=cover)
        self.assertEqual([w['id'] for w in search['warnings']],['U34'])
        overrides='.pds-switch-track{background:#ddd}.pds-search{border-color:#ddd}.pds-content-segment>.thumb{box-shadow:inset 0 0 0 1px #ddd}'
        self.assertEqual({w['id'] for w in verify(overrides)['warnings']},{'U33','U34','U35'})
        self.assertFalse(verify('@media (forced-colors:active){'+overrides+'}')['warnings'])
        # Ordinary infrastructure errors keep the established blocking behaviour.
        write(dest,page,page.read_text(encoding='utf-8')+'<a href="gone.html">失效</a>')
        self.assertIn('缺少本地目标',command(dest,'check',success=False))

    def test_motion_discovery(self):
        cli=run_path(str(ROOT/CLI))
        _,system,catalog,portable=cli['inventory']()
        dest=self.root/'新工程'
        init=json.loads(command(ROOT,'init',str(dest),'--id','studio','--purpose','会员管理后台','--materials','button,field'))
        self.assertTrue({'effect-01','effect-18','effect-53'} <= {m['id'] for m in init['motion']})
        local=json.loads((dest/'system/catalog.json').read_text(encoding='utf-8'))
        self.assertEqual([row['id'] for row in local['cases']],list(portable))
        self.assertLess((dest/'system/catalog.json').stat().st_size,64*1024)
        self.assertFalse((dest/'system/actions.js').exists())
        self.assertFalse((dest/'system/results.js').exists())
        self.assertTrue(json.loads(command(dest,'brief'))['materials'])
        for cmd,field in [('brief','materials'),('search','results')]:
            hits=json.loads(command(dest,cmd,'给摄影集做缩略图轻微放大'))[field]
            self.assertEqual((hits[0]['id'],hits[0]['status']),('effect-68','indexed'))
        items=system['foundations']+local['cases']
        for row in local['cases']:
            for q in (row['intents'][0],next(term for term in row['intents'] if term.isascii())):
                with self.subTest(material=row['id'],query=q):
                    hits=cli['task_materials'](q,items,cli['scenarios'](q,local))
                    self.assertIn(row['id'],[item['id'] for item in hits[:5]])
        for name,profile in local['profiles'].items():
            q=profile['terms'][1]
            hits=cli['task_materials'](q,items,cli['scenarios'](q,local))
            self.assertTrue(set(profile['priority']).intersection(item.get('number') for item in hits[:5]),name)
        for q,expected in [('把本月明细存成 CSV','effect-09'),('点击复制订单号','effect-60'),('查看计费规则','effect-47')]:
            result=json.loads(command(dest,'brief',q))
            self.assertIn(expected,result['unavailable'])
            hit=next(m for m in result['materials'] if m['id']==expected)
            self.assertEqual(hit['status'],'indexed')
            self.assertNotIn('entry',hit)
        self.assertNotIn('example',json.loads(command(dest,'describe','effect-09','--example')))
        self.assertIn('not-adopted',command(dest,'render','toast','--props','{}',success=False))
        for q,skip in [('不需要导出数据',9),('复制图层',60),('搜索结果数量变化',41),('普通按钮点击反馈',44),('click feedback',44)]:
            self.assertNotIn(skip,[row.get('number') for row in cli['task_materials'](q,items)])
        self.assertEqual(set(action_materials('导入照片')),{'effect-59','effect-09'})
        self.assertEqual(set(action_materials('不需要导出，但要复制订单号')),{'effect-60'})
        self.assertFalse(cli['scenarios']('绘制标尺的刻度',local))
        for q,keep,skip in [('经营看板，不要数字滚动',62,41),('不需要导出功能的经营看板',41,9),
                            ('CRM 工作台，无需批量选择',18,53)]:
            hits=cli['task_materials'](q,items,cli['scenarios'](q.lower(),local))
            numbers={m['number'] for m in hits if 'number' in m}
            self.assertIn(keep,numbers)
            self.assertNotIn(skip,numbers)
        demo=self.root/'工作区'
        created=json.loads(command(ROOT,'init',str(demo),'--id','demo','--purpose','复制订单号、导出 PNG 和查看计费规则，需要 effect-69'))
        self.assertTrue({'effect-09','effect-59','effect-60','effect-05','effect-47','effect-69'} <= set(created['materials']))
        self.assertNotIn('effect-44',created['materials'])
        def render(key,**props):
            return command(demo,'render',key,'--props',json.dumps(props))
        self.assertIn('pds-button--primary',render('button',label='生成',variant='primary'))
        self.assertIn('<span data-pds-sweep>统计口径</span>',render('button',label='统计口径',variant='quiet',symbol='info'))
        self.assertIn('<span data-pds-sweep>统计口径</span>',render('popover',label='统计口径',content='已支付金额扣除退款'))
        values=[dict(label='今天',value='a',content='今天'),dict(label='昨天',value='b',content='昨天')]
        for key in ('segment','tabs'):
            self.assertIn('data-indicator',render(key,label='日期',items=values))
        self.assertIn('pds-toast-progress',render('toast',ident='notice'))
        self.assertIn('data-pds-inline="true"',render('copy',text='A42'))
        self.assertIn('data-pds-result="notice"',render('loading',label='导出 PNG',result='notice'))

    def test_motion_evidence(self):
        catalog=json.loads((SYSTEM/'dist/catalog.json').read_text(encoding='utf-8'))['cases']
        from foundation_examples import portable_examples
        def inspect(html):
            doc=Markup()
            doc.feed(html)
            review=Review(self.root,{})
            hints=inspect_actions(review,self.root/'index.html',doc,catalog)
            return hints,review
        for key,html in portable_examples().items():
            self.assertIn(int(key[-2:]),inspect(html)[0]['detected'],key)
        controls='''<main><div role="status">共 8 条</div><button id="save">把本月明细存成 CSV</button>
          <button id="send" aria-label="Copy order number"></button><button id="help">查看计费规则</button>
          <div role="tablist"></div><input type="checkbox"><button id="layer">复制图层</button>
          <template><button id="never">导出</button></template><button id="wait">正在生成文件</button></main>'''
        hints,review=inspect(controls)
        self.assertEqual({v['id'] for v in hints['suggestions']},
                         {'effect-05','effect-09','effect-18','effect-47','effect-53','effect-59','effect-60'})
        warnings=review.run()['warnings']
        self.assertEqual({w['at'] for w in warnings},{'#save','#send','#help','div'})
        self.assertEqual(inspect(controls)[1].run()['ran'],[])
        linked='<button id="export" data-pds-result="done">导出</button><div id="done" role="status">已生成</div>'
        self.assertFalse(inspect(linked)[1].run()['warnings'])
        broken=linked.replace('id="done"','id="unrelated"')+'<div data-pds-toast></div>'
        self.assertIn('data-pds-result',inspect(broken)[1].run()['warnings'][0]['reason'])
        self.assertEqual(inspect('<div data-pds-selection="segment"></div>')[0]['suggestions'][0]['id'],'effect-62')
        self.assertEqual(inspect('<li role="menuitem">下载文件</li>')[0]['suggestions'][0]['id'],'effect-09')
        self.assertFalse(inspect('<button data-action="copy">复制图层</button>')[1].run()['warnings'])
        shared='<button id="download">下载文档</button><div data-pds-toast></div>'
        self.assertEqual(inspect(shared)[0]['suggestions'][0]['at'],'#download')

    def test_motion_usage(self):
        dest=self.root/'照片'
        command(ROOT,'init',str(dest),'--id','album','--purpose','选图','--materials','button,effect-09,effect-59')
        inline=command(dest,'render','effect-59','--props','{"label":"导出 PNG","inline":true}')
        self.assertIn('data-pds-inline="true"',inline)
        self.assertNotIn('pds-button--compact',inline)
        toast=command(dest,'render','effect-09','--props','{"ident":"saved"}')
        def verify(label='统计口径',feedback=toast,css=''):
            write(dest,dest/'index.html',f'''<!doctype html><link rel="stylesheet" href="design/index.css">
<style>{css}</style><body class="pds" data-pds-project="album"><main>
<button class="pds-button pds-button--quiet"><svg></svg>{label}</button>
<button class="pds-button pds-button--quiet" aria-pressed="true">收藏</button>
<button class="pds-button pds-button--quiet" aria-label="关闭"><svg></svg></button>
<button class="pds-button pds-button--quiet">重置</button>
<button>导出数据</button>{feedback}<section data-pds-photo-grid></section>
</main><script type="module">import {{mount}} from "./design/index.js";mount(document);</script>''')
            return json.loads(command(dest,'check'))
        first=verify(feedback='')
        self.assertTrue(first['ok'])
        self.assertEqual({v['id'] for v in first['warnings']},{'U17','U31'})
        self.assertIn('U25', [r['id'] for r in first['manual']])
        label='<span data-pds-sweep>统计口径</span>'
        self.assertEqual(verify(label)['warnings'],[])
        self.assertEqual(verify(label)['ran'],[])
        for defect in (dict(feedback=toast.replace('pds-toast-progress','missing')),
                       dict(css='.pds-toast-progress{height:0}')):
            check=verify(label,**defect)
            self.assertEqual(check['ran'],['U44'])
            self.assertEqual([w['id'] for w in check['warnings']],['U44'])
        self.assertFalse(verify(label,css='@media(prefers-reduced-motion:reduce){.pds-toast-progress{display:none}}')['warnings'])
        self.assertEqual(verify('统计口径')['ran'],['U31'])
        self.assertFalse(verify(label)['warnings'])
        wrapped=verify(label,css='[data-pds-photo-row]{display:flex;flex-wrap:wrap}')
        self.assertEqual(wrapped['ran'],['U25'])
        self.assertEqual([w['id'] for w in wrapped['warnings']],['U25'])
        self.assertFalse(verify(label,css='[data-pds-photo-row]{display:flex;flex-wrap:nowrap}')['warnings'])
        self.assertFalse(verify(label,feedback='<span role="status"></span>')['warnings'])

    def test_labelled_button(self):
        dest=self.root/'比较'
        command(ROOT,'init',str(dest),'--id','compare','--purpose','并排比较','--materials','button')
        def verify(width,label='返回浏览'):
            write(dest,dest/'index.html',f'''<!doctype html><link rel="stylesheet" href="design/index.css">
<style>.pds .action{{{width}:var(--pds-button-height)}} .icons .action{{width:42px}}</style>
<body class="pds" data-pds-project="compare"><main><header>
<button id="back" class="pds-button action"><svg></svg>{label}</button><h1>并排比较</h1>
<div class="icons"><button class="pds-button action" aria-label="收藏"><svg></svg></button></div>
</header></main><script type="module">import {{mount}} from "./design/index.js";mount(document);</script>''')
            return json.loads(command(dest,'check'))
        self.assertEqual(verify('min-width')['warnings'],[])
        old=verify('width')
        self.assertTrue(old['ok'])
        self.assertEqual(old['ran'],['U43'])
        self.assertEqual([(w['id'],w['at']) for w in old['warnings']],[('U43','.pds .action')])
        self.assertIn('checkGeometry(document, ["U43"])',old['remaining'])
        self.assertEqual(verify('min-width','返回全部动效')['warnings'],[])
        self.assertEqual(verify('min-width','返回全部动效')['ran'],[])

    def test_feedback_index(self):
        system=json.loads((SYSTEM/'dist/system.json').read_text(encoding='utf-8'))
        guide=(SYSTEM/'经验与纠错.md').read_text(encoding='utf-8')
        for key,info in system['feedback'].items():
            with self.subTest(key=key):
                self.assertEqual(guide.count('#### '+key+' '),1)
                self.assertIn(info['problem'],guide)
                self.assertTrue(info['via'])
                self.assertIn(info['fix'],guide)
                self.assertIn(info['check'],guide)


    def test_render_inputs(self):
        import io
        import pds_markup as markup
        markup._symbols.cache_clear()
        with patch.object(markup.ET,'parse',wraps=markup.ET.parse) as parse:
            markup.icon('check',check_frame=True)
            self.assertNotIn('pds-check-frame',markup.icon('check'))
            self.assertEqual(parse.call_count,1)
        stage=markup.stagger_reveal([{'opacity':0,'height':0}],illustration=True)
        self.assertIn('--o:0',stage)
        self.assertIn('height:0%',stage)
        for key,value in [('opacity',1.1),('height',-1),('height',True),('opacity',float('nan'))]:
            with self.assertRaises(ValueError):
                markup.stagger_reveal([{key:value}])
        main=run_path(str(ROOT/CLI))['main']
        def broken(*args):
            raise TypeError('internal detail')
        with patch.dict(main.__globals__,brief=broken),patch.object(sys,'argv',['pds','brief','导出']), \
                patch.object(sys,'stderr',new_callable=io.StringIO) as error,self.assertRaises(SystemExit):
            main()
        diagnostic=json.loads(error.getvalue())
        self.assertEqual(diagnostic['error'],'internal-error')
        self.assertIn('test_baseline.py:',diagnostic['message'])
        self.assertNotIn('internal detail',diagnostic['message'])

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
        for folder,url in RECORDINGS.items():
            guide=folder/'DESIGN.md'
            self.assertEqual(PUBLIC_LINKS[guide],(url,))
            wrong=next(item for item in RECORDINGS.values() if item!=url)
            for bad in ('![]('+url+')', '[录屏]('+url+'.old)', '[录屏]('+wrong+')'):
                with self.assertRaises(ValueError):
                    Site(ROOT,{guide},{guide:bad},public_links=PUBLIC_LINKS).inspect(guide)
        for addr in ('/tmp/work/file','/整页样板/03_动效素材库/DESIGN.md','/归档/原始对照/demos.html','/工具/preview.py','/.agents/skills/personal-frontend/SKILL.md'):
            self.assertIsNone(public_file(addr))
        for ext,body in [('svelte','<a href={item.url}>详情</a>'),('vue','<img :src="photo.src">')]:
            path=self.root/('item.'+ext)
            write(self.root,path,body)
            self.assertTrue(Site(self.root,profile='host').inspect(path).dynamic)
            write(self.root,path,body+'<img src="missing.jpg">')
            with self.assertRaises(ValueError):
                Site(self.root,profile='host').inspect(path)
        script=self.root/'app.js'
        for statement in ('import "./dep.js"', 'fetch("./data.json")'):
            write(self.root,script,"const a = /'/; "+statement+"; const b = /'/;")
            with self.assertRaisesRegex(ValueError,'缺少本地目标'):
                Site(self.root,profile='host').inspect(script)

    def test_cache_files(self):
        # Leave the real worktree untouched, even if it already has Python caches.
        tool=self.root/'工具/preview.py'
        tool.parent.mkdir()
        write(self.root,tool,'pass')
        cache=tool.parent/'__pycache__'
        cache.mkdir()
        write(self.root,cache/'preview.cpython-312.pyc','bytecode')
        with patch('check_docs.ROOT',self.root), patch('check_docs.targets',return_value={}):
            self.assertEqual(check_tree({tool})['temporaryBytes'],len('bytecode'))
            write(self.root,cache/'notes.md','extra')
            with self.assertRaisesRegex(ValueError,'notes.md'):
                check_tree({tool})

    def test_host(self):
        dest=self.root/'宿主'
        url='https:'+'//example.invalid'
        command(ROOT,'init',str(dest),'--id','app','--materials','field,effect-18','--purpose','导航')
        self.assertEqual(json.loads(command(dest,'render','field','--props','{"typo":3}',success=False))['error'],'invalid-props')
        items=[dict(value='a',label='首页',content='正文'),dict(value='b',label='目录')]
        bad=json.loads(command(dest,'render','tabs','--props',json.dumps(dict(label='导航',items=items)),success=False))
        self.assertEqual(bad['error'],'invalid-props')
        self.assertIn('第 2 项缺少 content',bad['message'])
        page=dest/'index.html'
        write(dest,dest/'info.md',f'[站外说明]({url}/help)')
        write(dest,dest/'app.js',f'''import React from 'react';
import {{
  createApp
}} from "vue";
import "./design/index.js";
// import "./ignored.js"
const example = "import './guide.js'";
fetch('{url}/api/tickets'); fetch('/api/tickets'); fetch('/api/report.json'); fetch('api/tickets');''')
        normal=f'''<link rel="stylesheet" href="design/index.css"><body class="pds" data-pds-project="app">
<a href="{url}">站外</a><a href="info.md">站内</a><script type="module" src="app.js"></script>'''
        write(dest,page,normal)
        report=json.loads(command(dest,'check'))
        self.assertTrue(report['ok'])
        self.assertTrue(all(any(word in s for s in report['deferred']) for word in ('react','vue')))
        command(dest,'check','--profile','offline',success=False)
        write(dest,page,normal.replace('class="pds"', 'class="host"'))
        self.assertIn('missing-project-entry',command(dest,'check',success=False))
        for source in ['<script src="ADDR/lib.js"></script>','<img src="ADDR/pic.jpg">',
                       '<link rel="stylesheet" href="ADDR/a.css">','<style>@import "ADDR/style.css";</style>',
                       '<style>body{background:url(ADDR/asset)}</style>','<iframe data-src="missing.html"></iframe>',
                       '<script>import "./missing.js"</script>','<a href="gone.html">本地</a>',
                       '<script>import "ADDR/lib.js"</script>','<script>fetch("./gone.json")</script>']:
            with self.subTest(source=source):
                write(dest,page,normal+source.replace('ADDR',url))
                command(dest,'check',success=False)
        out=dest/'dist'
        out.mkdir()
        write(dest,out/'app.html','<div id="app"></div><a href="/tickets">路由</a><script type="module" src="/main.tsx"></script>')
        write(dest,out/'main.tsx','import {render} from "react-dom/client";import App from "./App";import(chunk);')
        args=('check','--profile','host','--web-root','dist')
        command(dest,*args,success=False)
        result=json.loads(command(dest,*args,'--entry','dist/app.html'))
        self.assertEqual(result['businessPages'],['dist/app.html'])
        self.assertIn('react-dom/client',str(result['deferred']))
        self.assertIn('/tickets',str(result['deferred']))
        self.assertIn('动态',str(result['deferred']))
        hero=out/'主 图.jpg'
        write(dest,hero,'one')
        write(dest,out/'app.html','<img class="hero" src="/主%20图.jpg?v=2">')
        host=(*args,'--entry','dist/app.html')
        self.assertIn('U41',json.loads(command(dest,*host))['ran'])
        self.assertNotIn('U41',json.loads(command(dest,*host))['ran'])
        write(dest,hero,'two')
        self.assertIn('U41',json.loads(command(dest,*host))['ran'])
        for src in ['/../index.html','/%2e%2e/index.html','//cdn.invalid/image.png','/missing.jpg']:
            write(dest,out/'app.html',f'<img class="hero" src="{src}">')
            command(dest,*host,success=False)
        write(dest,out/'app.html','<script type="module" src="/main.tsx"></script>')
        write(dest,out/'main.tsx',"import './gone.tsx'")
        command(dest,*args,'--entry','dist/app.html',success=False)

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
        # The sum of individual limits may itself be smaller than the global budget.
        for i in range(2):
            name='材料采用.md'
            path=self.root/str(i)/name
            docs[path]=LIMITS[name]
            files.add(path)
        def sample_total(percent):
            units=SOURCE_KIB*1024*percent/(300*sum(docs.values()))
            return {p:'字'*int(limit*units) for p,limit in docs.items()}
        self.assertTrue(any('活动文档' in msg for msg in budgets(files,overrides=sample_total(95))['nearLimit']))
        with self.assertRaisesRegex(ValueError,'活动文档'):
            budgets(files,overrides=sample_total(101))
        self.assertIn('个人设计系统/材料采用.md',review_targets({SYSTEM/'pds_markup.py':1}))
        self.assertNotIn('个人设计系统/材料采用.md',
                         review_targets({SYSTEM/'pds_markup.py':1,SYSTEM/'材料采用.md':0}))
        synthetic=sample_total(95)
        repeated='在不同文件里出现同一整句时，应该给出复核位置并保留原文。\n'
        agents=ROOT/'AGENTS.md'
        for path in (readme,agents):
            synthetic[path]=repeated+synthetic[path]
        notice=budgets(files,overrides=synthetic,changes={agents:9})
        self.assertIn('AGENTS.md',notice['审读位置'])
        self.assertIn(['AGENTS.md:1','README.md:1'],notice['跨文档重复行'])
        for bad in ('[未登记](lost.md)','[错锚点](README.md#none)','[远程](//outside.invalid/a)'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                site=Site(ROOT,{readme},{readme:bad})
                site.inspect(readme)
                site.finish()
        path=self.root/'wrong.json'
        command(ROOT,'--report',str(path),script='工具/check_docs.py',success=False)
        self.assertFalse(path.exists())

    def test_linked_read(self):
        import os
        target=self.root/'business'
        target.mkdir()
        shared=self.root/'shared.css'
        write(self.root,shared,'a{}')
        copy=target/'index.css'
        try:
            os.link(shared,copy)
        except OSError:
            self.skipTest('当前文件系统不支持硬链接')
        Site(target).inspect(copy)
        write(target,copy,'b{}')
        self.assertEqual(shared.read_text(encoding='utf-8'),'a{}')
        self.assertEqual(copy.read_text(encoding='utf-8'),'b{}')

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
        alias=self.root/'linked-parent'
        alias.symlink_to(target,target_is_directory=True)
        project=alias/'project'
        command(ROOT,'init',str(project),'--id','demo','--materials','field','--purpose','软链父目录')
        for action in ('inspect','build','check'):
            command(ROOT,action,'--project',str(project))
        command(ROOT,'build','--project',str(alias),success=False)
        file=target/'project/design/index.css'
        file.unlink()
        file.symlink_to(outside)
        command(ROOT,'build','--project',str(project),success=False)
        self.assertEqual(outside.read_text(encoding='utf-8'),'保留')

    def test_scope_and_css_parser(self):
        from build import scope_css
        from pds_review import css as check_css, css_rules, shared, geometry_source
        runtime=(SYSTEM/'source/runtime.js').read_text(encoding='utf-8')
        self.assertTrue(geometry_source(runtime))
        self.assertEqual(geometry_source(runtime),geometry_source(runtime.replace('\n  ','\n    ')))
        self.assertFalse(geometry_source(runtime.replace('check-geometry:end','removed')))
        nested='.pds-toast-progress{height:3px; &::before{background:red} @media (width>600px){transform-origin:left}}'
        for origin,expected in [('left',False),('right',True)]:
            write(self.root,self.root/'actions.css',nested.replace('left',origin))
            review=Review(self.root,{})
            shared(review,self.root,{})
            self.assertEqual(any(w['id']=='U44' for w in review.run()['warnings']),expected)
        sample='''
.pds{
  /* 声明块内注释不能吞掉后续规则。 */
  --a:1px;
}
@supports (corner-shape:superellipse(1.375)){
  .pds{--pds-corner-factor:1.3865}
}
.pds :where(p){overflow-wrap:anywhere}
@keyframes pds-spin{from{opacity:0}to{opacity:1}}
'''
        scoped=scope_css(sample)
        gate='html:not([data-pds-focus=pointer],[data-pds-focus=quiet])'
        self.assertIn(gate+' :where(.pds[data-pds-project]',scope_css(gate+' .pds .pds-input:focus{outline:auto}'))
        self.assertIn(':where(.pds[data-pds-project],.pds[data-pds-project] *).pds{--pds-corner-factor:1.3865}',scoped)
        self.assertIn(':where(.pds[data-pds-project],.pds[data-pds-project] *).pds :where(p)',scoped)
        self.assertIn('@keyframes pds-spin{from{opacity:0}to{opacity:1}}',scoped)
        for path in sorted((SYSTEM/'dist').glob('*.css')):
            if path.name in ('tokens.css','effects.css'):
                continue
            for sel,_,_ in css_rules(path.read_text(encoding='utf-8')):
                self.assertIn('data-pds-project',sel,f'{path.name} 存在未隔离规则：{sel}')
        rev=Review(ROOT,{})
        check_css(rev,ROOT/'sample.css',['''
.pds-button{height:24px;&:hover{opacity:.9}}
.toolbar{gap:8px;.pds-switch-track{width:60px}}
@media (max-width:900px){[data-pds-sidebar]{width:100%}}
@media (forced-colors:active){.pds-button{border:2px solid Highlight;&:focus{outline:2px solid Highlight}}}
'''])
        codes={code for code,items in rev.samples.items() for _,_,v,probe in items if probe(v)}
        self.assertEqual(codes,{'U32','U33'})
        rev2=Review(ROOT,{})
        check_css(rev2,ROOT/'sample.css',['[data-pds-sidebar]{width:260px}'])
        codes2={code for code,items in rev2.samples.items() for _,_,v,probe in items if probe(v)}
        self.assertEqual(codes2,{'U39'})


if __name__=='__main__':
    unittest.main(verbosity=2)
