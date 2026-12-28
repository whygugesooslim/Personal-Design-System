#!/usr/bin/env python3
"""Small offline regression test. Work exclusively in a disposable project directory."""
import json
import gzip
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
                        source_files, local_trials, delivery_guides, review_targets, delivery_archive, delivery_entries, package_current)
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


def isolated_kit(folder, platform, archive):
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
    return kit


def isolated_copy(folder, platform, archive):
    kit = isolated_kit(folder,platform,archive)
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
        tokens = json.loads((SYSTEM/'source/system.json').read_text(encoding='utf-8'))['tokens']
        common={key for key,t in tokens.items() if t.get('common')}
        self.assertEqual(len(common),10)
        self.assertLessEqual(common,json.loads(command(ROOT,'brief','普通按钮'))['parameters'].keys())
        from project import control_geometry
        sizes=control_geometry({'tokens':tokens},'48px')
        self.assertEqual(len(sizes),9)
        self.assertEqual(sizes['switch-width'],'41.14286px')
        self.assertEqual(sizes['selection-inset'],'4px')
        for key in ('ui-body','button-height','rail'):
            self.assertIn(tokens[key]['value'].replace('vw','%'),core,key)
        cases = [
            ('普通按钮的按压反馈', {'button'}, 'G03'),
            ('侧边栏宽度', {'page-layouts'}, 'G02'),
            ('搜索框', {'field'}, 'G03'),
            ('开关尺寸', {'effect-52'}, 'G03'),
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
                if 'page-layouts' in expected:
                    layout=next(m for m in data['materials'] if m['id']=='page-layouts')
                    if len(expected)==1:
                        self.assertIn('data-pds-sidebar',layout['example'])
                    else:
                        self.assertNotIn('example',layout)
                        self.assertTrue(all(m['when'] for m in data['materials'] if m['id'].startswith('effect-')))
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
        # The same vocabulary feeds search, brief and the local reference, without a new motion ID.
        cli=run_path(str(ROOT/CLI))
        index=cli['inventory']()
        custom = '保留独立项目明确规定的例外。'*175
        handoff = cli['fit_brief']({'rules':[custom],'materials':[]})
        self.assertEqual(handoff['rules'],[custom])
        with patch.dict(cli['brief'].__globals__,inventory=lambda:index):
            for phrase,renderer in [('输入框','input'),('多行输入框','textarea'),('text area','textarea'),
                                   ('搜索输入框','field'),('单选按钮','radio'),('radio group','radio'),
                                   ('滑块','slider'),('日期选择器','input'),('单选下拉','select'),
                                   ('select','select'),('下拉菜单','dropdown'),('无结果','empty'),
                                   ('no results','empty'),('面包屑','breadcrumb'),('下一页','pagination'),
                                   ('进度条','progress')]:
                with self.subTest(phrase=phrase):
                    first=cli['brief'](phrase)['materials'][0]
                    self.assertEqual(first['render'],renderer)
                    self.assertEqual(cli['search'](phrase,1)['results'][0]['render'],renderer)
                    self.assertIn('render '+renderer,first['example'])
            for phrase,number in [('滚动加载下一页',61),('滚动进度条',45),('环形进度',54),('select all rows',53),
                                  ('自动补全',64),('图片对比滑块',69),('气泡提示',6),('确认对话框',2)]:
                self.assertEqual(cli['brief'](phrase)['materials'][0]['id'],f'effect-{number:02d}',phrase)
            for phrase in ['多选下拉','multi-select dropdown','文件上传','日期范围','图表','树形菜单']:
                first=cli['brief'](phrase)['materials'][0]
                self.assertEqual(first.get('status'),'composition',phrase)
                self.assertNotIn('render',first)
            self.assertFalse(cli['brief']('no tabs')['materials'])
            for query in ['带筛选、排序、批量操作与异步导出的真实桌面工作台',
                          'workbench with filtering, sorting, bulk actions and async export']:
                rows=cli['brief'](query)['materials']
                self.assertTrue({'field','table','effect-53','effect-09','effect-59'} <= {m['id'] for m in rows})
                self.assertIn('排序',next(m['use'] for m in rows if m['id']=='table'))
            for query in ['日期区间 文件上传','date range and file upload']:
                rows=cli['brief'](query)['materials']
                self.assertEqual({m['operation'] for m in rows if m.get('status')=='composition'},{'日期范围','文件上传'})
            rows=cli['brief']('多选下拉，不要单选下拉')['materials']
            self.assertNotIn('select',[m.get('render') for m in rows])
            names=[f'effect-{n:02}' for n in range(1,11)]
            self.assertEqual([m['id'] for m in cli['brief'](' '.join(names))['materials']],names)
            for phrase,expected in [
                ('写一个表单，有输入框、单选下拉、复选框、开关和提交按钮','input select checkbox switch button'),
                ('按钮、复选框、开关、弹窗、轻提示和搜索框','button checkbox switch modal toast field'),
                ('按钮、搜索框、校验抖动、单选下拉和分段切换','button field validation_field select segment'),
                ('设置页，带开关、滑块、单选、分段切换和危险确认弹窗','switch slider radio segment modal'),
                ('工单管理页面、校验抖动、单选下拉、弹窗、搜索、开关、按钮','select field button modal switch validation_field'),
                ('build a kanban task board with drag reorder, modal dialog, toast notification','reorder_list modal toast')]:
                with self.subTest(phrase=phrase):
                    data=cli['brief'](phrase)
                    self.assertTrue(set(expected.split()) <= {m.get('render') for m in data['materials']},data['materials'])
                    self.assertEqual(data['rules'],cli['brief']('按钮')['rules'])
                    for row in data['materials']:
                        self.assertTrue(row['name'] and (row.get('when') or row.get('use')), row)
                    self.assertTrue(data['review'])
                    for key,advice in data['review'].items():
                        self.assertNotEqual(advice,'brief '+key)
                    self.assertLess(len((json.dumps(data,ensure_ascii=False,indent=2)+'\n').replace('\n','\r\n').encode()),6144)
            for phrase in ['分页','空状态','工单列表','按钮，不要主图']:
                self.assertNotIn('U41',cli['brief'](phrase).get('cases',{}),phrase)
            for phrase in ['主图','摄影','hero image']:
                self.assertIn('U41',cli['brief'](phrase)['cases'],phrase)
            page=cli['brief']('写一个工单管理页面，要有侧栏、表格、弹窗确认删除、搜索框和下拉筛选')
            self.assertIn('工务',page['pages'])
            self.assertTrue({'effect-02','page-layouts','table','field','effect-08'} <= {m['id'] for m in page['materials']})
            self.assertEqual(cli['brief']('导航栏')['materials'][0]['id'],'page-layouts')
            # Original workbench requests and independently phrased controls. Compare
            # recommendations with the actual manifest, including built-in effects.
            request_set={'field','table','effect-53','effect-59','effect-09'}
            tasks=[
                '带筛选、排序、批量操作与异步导出的真实桌面工作台',
                '维修工单表，支持筛选、排序、批量分派和异步导出，导出成功后提示。',
                '客户列表，按地区筛选，按成交额从高到低排，勾选多行一起分配销售，后台生成 CSV，文件好了通知我。',
                '合同台账，筛选负责人，按到期日排序，勾选多份合同一起归档，导出要等几秒，完成后给个提示。',
                '报销明细，可按部门过滤、按金额降序排列、批量审批，导出文件时按钮进入等待状态，完成后提示。',
                '书目清单，只看未归还的书，最早到期的排在最上面，勾选多本一起续借。导出选中结果需要等待，成功后轻提示。',
                '排课表，筛选年级和班级、按上课时间排序、批量调整教室，异步导出结果并提示成功。',
                '设备库存，能按仓库筛选，数量少的放前面，允许多选几行一起调拨。生成下载文件时防重复点击，成功后提醒。',
                '文档审校，按作者过滤，按更新时间排序，勾选若干篇一并退回，后台导出清单并提示结果。',
                '发票列表，按开票月份筛选，点表头切换金额升降序，勾选后批量核对，异步导出并反馈成功。',
                'Filter and sort a table, select rows for bulk actions, export asynchronously and show a success toast.',
                'Show orders for a selected region, newest first. Let staff check several rows and assign them together. Generate a CSV in the background, disable the export button until it is ready and show a confirmation.',
            ]
            def recommendations(task):
                result=cli['brief'](task)
                self.assertLess(len((json.dumps(result,ensure_ascii=False,indent=2)+'\n').replace('\n','\r\n').encode()),6144,task)
                return {m['id'] for m in result['materials']}
            kit=self.root/'kit'
            for source in inventory():
                dest=kit/source.relative_to(ROOT)
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source,dest)
            def installed(task,*args):
                target=self.root/'workbench'
                command(kit,'init',str(target),'--mode','runtime','--id','demo','--purpose',task,*args)
                ids=json.loads((target/'design/project.json').read_text(encoding='utf-8'))['materials']
                shutil.rmtree(target)
                return set(ids)
            normalized=cli['material_summary']('field table checkbox loading toast'.split(),index)['materials']
            self.assertEqual({m['id'] for m in normalized},request_set)
            for task in tasks:
                chosen=','.join(m['id'] for m in normalized)
                self.assertEqual(installed(task,'--materials',chosen),request_set|{'page-layouts'},task)
                ids=recommendations(task)
                self.assertTrue(request_set <= ids <= request_set|{'button'},(task,ids))
                self.assertEqual(installed(task),request_set|{'button','page-layouts','selection'},task)
            denials=[
                '客户列表，不要筛选、排序和批量选择，只要异步导出和完成提示。',
                '客户列表，不要筛选，不要排序，不要批量选择，只要异步导出和完成提示。',
                '客户列表，只要异步导出和完成提示。',
                '客户列表，可以筛选、排序和批量选择，还要异步导出和完成提示。',
                '客户列表，不要筛选、排序、批量选择，只要异步导出和完成提示。',
                '客户列表，不要筛选、排序、批量选择，只要导出。',
                '客户列表，不需要筛选、排序和批量选择，只要异步导出和完成提示。',
                '不要筛选、排序和批量选择，但要异步导出并提示成功。',
                'No filtering, sorting or bulk selection, but export asynchronously with a toast.',
                'Without filtering and sorting or bulk actions, only async export and a toast.',
            ]
            for i,task in enumerate(denials):
                expected=request_set if i==3 else {'effect-09'} if i==5 else {'effect-09','effect-59'}
                self.assertEqual(recommendations(task),expected,task)
                actual=installed(task)
                self.assertEqual(actual & request_set - {'field'},expected - {'field'},task)
                if i not in (2,3):self.assertNotIn('field',actual,task)
            audit=[
                '写一个登录注册表单，包含邮箱校验、密码强度提示、记住我和提交加载态',
                'Build a Kanban board with drag-and-drop reordering and inline status dropdown',
                'SaaS 定价页，有卡片切换年付月付、常见问答折叠面板和快捷命令面板',
                '长文博客阅读页，左边可调目录，顶部阅读进度条，底部上一篇下一篇',
                '创建一个支持快捷键 Ctrl+K 搜索命令的弹窗和右上角消息气泡',
                '做一个暗黑模式的React后台管理系统，包含多选下拉框、日期范围选择器、树形表格、拖拽看板、全局Toast',
            ]
            for task,want,skip in zip(audit,[
                    'field 53 59 66','55 08','62 07 04','45 47 page-layouts','07 09','selection field table 55 09'],
                    ['58 65','','52','','02','08 01 18']):
                def names(line):
                    return {'effect-'+s if s.isdigit() else s for s in line.split()}
                result=cli['brief'](task)
                ids=recommendations(task)
                self.assertTrue(names(want)<=ids and ids.isdisjoint(names(skip)),(task,ids))
                self.assertTrue(names(want)<=installed(task),task)
            self.assertIn('dark',result['unavailableTheme'])
            self.assertEqual({i['operation'] for i in result['materials'] if i.get('status')=='composition'},{'多选下拉','日期范围'})
            self.assertIn('树形表格',result['business'])
            self.assertIn('跨列',cli['brief'](audit[1])['business']['看板'])
            self.assertIn('右上',cli['brief'](audit[4])['business']['消息气泡'])
            self.assertNotIn('progress',[m.get('render') for m in cli['brief'](audit[3])['materials']])
            self.assertIn('progress',[m.get('render') for m in cli['brief']('阅读进度条和任务进度条')['materials']])
            self.assertIn('effect-05',recommendations('点开消息气泡查看内容'))
            self.assertNotIn('effect-09',recommendations('点开消息气泡查看内容'))
            self.assertEqual(recommendations('邮箱校验'),{'field'})
            self.assertEqual(recommendations('表单验证'),{'field'})
            self.assertIn('effect-58',recommendations('校验失败时抖动'))
            self.assertNotIn('effect-08',recommendations('multi-select dropdown and a date range'))
            self.assertIn('effect-08',recommendations('多选下拉和单选下拉'))
            self.assertNotIn('effect-59',recommendations('立即导出，无需等待'))
            self.assertNotIn('effect-09',recommendations('异步导出，不要轻提示'))
            self.assertNotIn('effect-53',recommendations('不要勾选多行、批量选择，只要搜索框'))
            self.assertNotIn('effect-59',installed('不要等待提交、异步导出，只要复制订单号'))
            self.assertNotIn('effect-55',installed('海报编辑器'))
        directory=json.loads(command(ROOT,'describe','--summary'))
        self.assertEqual(len(directory['materials']),63)
        self.assertLess(len(json.dumps(directory,ensure_ascii=False,indent=2).encode()),6144)
        self.assertEqual(len({v.split()[0] for v in directory['materials']}),63)
        rows=json.loads(command(ROOT,'describe','--summary','field','树形表格','toast','多选下拉','select'))['materials']
        self.assertEqual([m['status'] for m in rows],['foundation','unknown','portable','composition','portable'])
        self.assertEqual(rows[-1]['render'],'select')
        self.assertEqual(rows[2]['render'],'toast')
        self.assertNotIn('render',rows[3])
        for words,ids in [('tabs and drawer',{'effect-01','effect-18'}),('switches',{'effect-52'}),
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
        rows=json.loads(command(ROOT,'describe','select','dropdown','table','--example'))
        self.assertEqual([r.get('render') for r in rows],['select','dropdown',None])
        self.assertIn('<select ',rows[0]['example'])
        self.assertEqual(rows[1]['id'],'effect-08')
        self.assertIn('data-pds-table',rows[2]['example'])
        self.assertIn('pds:sort',rows[2]['contract']['interaction'])
        rows=json.loads(command(ROOT,'describe','文件上传','日期区间'))
        self.assertEqual([r['status'] for r in rows],['composition']*2)
        self.assertIn('原生文件',rows[0]['contract']['boundary'])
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
        rows=[dict(value='a',label='A')]
        command=ui.command_palette('Actions',rows,placeholder='Type "here"',empty_label='No <hits>',clear_label='Clear')
        for text in ['placeholder="Type &quot;here&quot;"','No &lt;hits&gt;','aria-label="Clear"']:
            self.assertIn(text,command)
        self.assertIn('aria-label="清空搜索"',ui.search_field())
        self.assertIn('aria-description="Alt &amp; arrows"',ui.reorder_list(rows,keyboard_label='Alt & arrows'))
        carousel=ui.snap_carousel(rows,role_label='Carousel',slide_label='Slide',previous_label='Prev',next_label='Next')
        for text in ['roledescription="Carousel"','roledescription="Slide"','aria-label="Prev"','aria-label="Next"']:
            self.assertIn(text,carousel)
        self.assertIn('aria-label="Close"',ui.shared_object('','Photo','Text',close_label='Close'))
        self.assertIn('Load &lt;item&gt;',ui.skeleton_card('Item',controls=True,control_label='Load <item>'))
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
        js=entry['js']
        self.assertNotIn('await import(',js)
        self.assertNotRegex(js,r"""(?:import\s*\(|new URL\()\s*['"][^'"]+check-geometry""")
        self.assertLess(js.rindex('\nimport '),js.index('window.location'))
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
        self.assertEqual((css,js),(['toast.css'],['toast.js']))
        combined=material_files(entry['portable'],['effect-07','effect-09','effect-10','effect-21'])
        for ext,files in zip(('css','js'),combined):
            self.assertEqual(files.count('toast.'+ext),1)
            self.assertEqual(files.count('actions.'+ext),1)
            self.assertEqual(files.count('overlay.'+ext),1)
        lab=(ROOT/'动效演示台-v1/index.html').read_text(encoding='utf-8')
        data=json.loads(re.search(r'<script id="lab-data" type="application/json">(.*?)</script>',lab,re.S)[1])
        drawer,menu,select=json.loads(command(ROOT,'describe','01','dropdown','select','--example'))
        self.assertIn('layouts.css',data['adoption']['effect-01']['files'])
        for item in (drawer,menu,select):
            self.assertEqual(data['adoption'][item['id']]['files'],item['portable']['css']+item['portable']['js'])
        for item in (drawer,menu):
            self.assertEqual(data['adoptionFragments'][item['id']],item['example'])
        self.assertEqual(data['adoption']['effect-08']['variants']['select'],select['example'])
        self.assertIn(select['example'],json.loads((SYSTEM/'dist/fragments.json').read_bytes())['effect-08'])
        def size(ids):
            config=dict(schemaVersion=1,id='bench',materials=ids,baseline=dict(mode='runtime',version=entry['release']['version']))
            built=project_entries(self.root/'design/project.json',candidate=config)
            data=[built[key].encode() for key in ('css','js')]
            return sum(map(len,data)),sum(len(gzip.compress(b,mtime=0)) for b in data)
        core=['page-layouts','button','field']
        raw,gz=size(core)
        plus,packed=size(core+['effect-09'])
        self.assertLessEqual(plus-raw,15000)
        self.assertLessEqual(packed-gz,3000)

    def test_stale_sources(self):
        # Clean reads verify the recorded content, not the wall clock or a Git checkout.
        from build import query_snapshot
        with patch('build.release_files',side_effect=AssertionError('未改动的查询不应重新编译')):
            snapshot, pending=query_snapshot()
        self.assertFalse(pending)
        self.assertIn(SYSTEM/'dist/system.json',snapshot)
        # Simulate an edit in a disposable copy. Never rewrite a live rule as part of a test.
        folder = self.root/'源库'
        for name in ('个人设计系统','.agents'):
            shutil.copytree(ROOT/name,folder/name)
        shutil.copyfile(ROOT/'AGENTS.md',folder/'AGENTS.md')
        shutil.copyfile(ROOT/'LICENSE',folder/'LICENSE')
        system = folder/'个人设计系统'
        app=self.root/'runtime'
        command(folder,'init',str(app),'--mode','runtime','--id','records','--materials','button,field,01,select','--purpose','筛选')
        def state():
            return json.loads(command(folder,'status','--project',str(app)))
        def delivery():
            return {p.name:p.read_bytes() for p in (app/'design').iterdir() if p.is_file()}
        initial=delivery()
        command(folder,'brief','输入框')
        source = system/'source/lessons.json'
        lessons = json.loads(source.read_text(encoding='utf-8'))
        rule = next(r for r in lessons['rules'] if r['id']=='G03')
        rule['check']='在独立测试中复查新的焦点要求。'
        write(folder, source, json.dumps(lessons,ensure_ascii=False))
        generated=system/'dist/system.json'
        previous = generated.read_bytes()
        for args in [('status',),('brief','输入框'),('search','输入框'),('describe','input','--example')]:
            data = json.loads(command(folder,*args))
            self.assertTrue(data['stale'])
            self.assertIn('经验与纠错.md',data['pending'])
            self.assertIn('dist/system.json',[p.replace(chr(92),'/') for p in data['pending']])
            if args[0]=='brief':
                self.assertIn(rule['check'],data['review']['G03'])
        self.assertEqual(previous,generated.read_bytes())
        self.assertIn('尚未同步',command(folder,'build','--project',str(app),success=False))
        self.assertEqual(delivery(),initial)
        command(folder,'init',str(folder/'new'),'--id','new','--purpose','测试','--materials','button',success=False)
        self.assertFalse((folder/'new').exists())
        command(folder,script=system/'build.py')
        self.assertIn(rule['check'],json.loads(command(folder,'brief','输入框'))['review']['G03'])
        def still_compatible():
            status=state()
            self.assertFalse(status['sameSource'])
            self.assertTrue(status['compatible'],status)
            self.assertFalse(status['changedFiles'])
            self.assertFalse(json.loads(command(folder,'upgrade',str(app)))['changed'])
            command(folder,'build','--project',str(app))
            command(folder,'check','--project',str(app))
            self.assertIn('<select',command(folder,'render','select','--project',str(app),
                                '--props',json.dumps(dict(label='组别',options=['一','二']))))
            self.assertEqual(delivery(),initial)
        still_compatible()
        for path,extra in [(folder/CLI,'# extra usage note'),(system/'source/table.js','// table only')]:
            write(folder,path,path.read_text(encoding='utf-8')+'\n'+extra+'\n')
            command(folder,script=system/'build.py')
            still_compatible()
        catalog=system/'materials/catalog.json'
        data=json.loads(catalog.read_bytes())
        next(row for row in data['cases'] if row['id']=='effect-01')['props']['content']='只显示今天的记录。'
        menu=next(row for row in data['cases'] if row['id']=='effect-08')
        menu['props']['items'][0]['label']='修改名称'
        menu['portable']['variants']['select']['props']['options'][0]='等待分派'
        write(folder,catalog,json.dumps(data,ensure_ascii=False))
        command(folder,script=system/'build.py')
        still_compatible()
        # A new table depends on the current table.js. An existing project without it does not.
        command(folder,'add',str(app),'--materials','table')
        self.assertIn(b'// table only',delivery()['index.js'])
        command(folder,'remove',str(app),'--materials','table')
        self.assertEqual(delivery()['index.js'],initial['index.js'])
        # Moving a kit or checking it out with CRLF is not a dependency change.
        for name in ('icons.svg','runtime.js','anchored.css'):
            path=system/'dist'/name
            path.write_bytes(path.read_text(encoding='utf-8').replace('\n','\r\n').encode())
        self.assertTrue(state()['compatible'])
        self.assertFalse(json.loads(command(folder,'upgrade',str(app)))['changed'])
        def needs_upgrade(key):
            before=delivery()
            status=state()
            self.assertFalse(status['compatible'])
            self.assertIn(key,status['affected'])
            self.assertIn('upgrade',command(folder,'build','--project',str(app),success=False))
            self.assertIn('upgrade',command(folder,'remove',str(app),'--materials','08',success=False))
            plan=json.loads(command(folder,'upgrade',str(app)))
            self.assertIn(key,plan['affected'])
            self.assertTrue(plan['changed'])
            self.assertEqual(delivery(),before)
            self.assertTrue(json.loads(command(folder,'upgrade',str(app),'--apply'))['applied'])
            self.assertFalse(json.loads(command(folder,'upgrade',str(app)))['changed'])
            self.assertTrue(state()['compatible'])
        js=system/'source/anchored.js'
        write(folder,js,js.read_text(encoding='utf-8')+'\n// selected\n')
        command(folder,script=system/'build.py')
        needs_upgrade('anchored.js')
        factory=system/'pds_markup.py'
        write(folder,factory,factory.read_text(encoding='utf-8').replace('class="pds-input"','class="pds-input" data-example',1))
        command(folder,script=system/'build.py')
        needs_upgrade('render/field')
        # Losing the default option breaks form.reset(), even when the gallery uses no default.
        text=factory.read_text(encoding='utf-8')
        write(folder,factory,text.replace("chosen=' selected' if selected is not None", "chosen='' if selected is not None"))
        command(folder,script=system/'build.py')
        needs_upgrade('render/effect-08/form')
        text=factory.read_text(encoding='utf-8')
        write(folder,factory,text.replace("locked=' disabled' if isinstance(item,dict)", "locked='' if isinstance(item,dict)"))
        command(folder,script=system/'build.py')
        needs_upgrade('render/effect-08/form')
        css = system/'source/primitives.css'
        write(folder,css,css.read_text(encoding='utf-8')+'\n')
        self.assertIn('primitives.css',command(folder,'brief','按钮'))
        self.assertIn('primitives.css',command(folder,'add','new','--materials','08',success=False))
        command(folder,str(folder/'copy'),script=system/'export.py',success=False)
        self.assertFalse((folder/'copy').exists())
        command(folder,script=system/'build.py')
        needs_upgrade('primitives.css')


    def test_scenarios(self):
        for task,sample,component,case in [
                ('阅读器','间页','selection','U30'),('工单系统','工务','table','U47'),
                ('素材库','动效库','field','U48'),('摄影集','光册','selection','U25'),
                ('经营分析','刻度','table','U38'),('海报编辑器','叠印','context-actions','U46')]:
            with self.subTest(page=task):
                raw=command(ROOT,'brief',task)
                self.assertLess(len(raw.encode()),6*1024)
                data=json.loads(raw)
                page=data['pages'][sample]
                self.assertTrue(page['layout'])
                self.assertTrue(inside(ROOT,ROOT/page['sample']).is_file())
                self.assertEqual([m['id'] for m in data['materials'][:2]],['page-layouts',component])
                self.assertTrue(any(m['id'].startswith('effect-') for m in data['materials']))
                self.assertIn('G02',data['review'])
                self.assertIn('U24',data['cases'])
                self.assertIn(case,data['cases'])
        for task,action,case in [('做一套工单系统，支持批量选择','effect-53','U37'),
                                 ('给摄影集做缩略图轻微放大','effect-68','U25')]:
            with self.subTest(page_action=task):
                data=json.loads(command(ROOT,'brief',task))
                self.assertEqual(data['materials'][0]['id'],action)
                self.assertTrue({'U24',case} <= data['cases'].keys())
                self.assertNotIn('U45',data['cases'])
        self.assertNotIn('pages',json.loads(command(ROOT,'brief','分段控件')))
        for phrase in ('侧栏','侧边栏宽度','左侧栏','右侧边栏','拖动右边栏','拖动调宽','标题滚动'):
            with self.subTest(phrase=phrase):
                self.assertEqual(json.loads(command(ROOT,'search',phrase))['results'][0]['id'],'page-layouts')
        for query,expected in [('切换工单状态',[18,62]),('批量选择',[53]),('查看详细资料',[1,4]),
                                ('收藏成功',[9]),('数量变化',[41]),('处理进度',[54,63]),('下一篇',[47]),('effect-47',[47])]:
            with self.subTest(query=query):
                result=json.loads(command(ROOT,'search',query))['results']
                self.assertEqual([r['id'] for r in result[:len(expected)]],[f'effect-{n:02}' for n in expected])

    def test_workflow_goals(self):
        # Task priorities may overlap, but never add a layout or an optional implementation.
        from examples import PAGES
        cli=run_path(str(ROOT/CLI))
        release,system,catalog,portable=cli['inventory']()
        for row in catalog['workflows'].values():
            self.assertTrue(set(row.get('samples',()))<=catalog['profiles'].keys())
            for action,key in row.get('examples',{}).items():
                self.assertIn(action,PAGES[key][1].MATERIALS)
        def brief(text,registry):
            with patch.dict(cli['brief'].__globals__,inventory=lambda:(release,system,registry,portable)):
                return cli['brief'](text)
        for task,goals in [
                ('审批工作台，批量审批，失败后重试',{'高频办公'}),
                ('长文校对，在对话框修改人名',{'长文阅读','编辑校对'}),
                ('Proofread a long article',{'长文阅读','编辑校对'}),
                ('播出单，支持拖动排序和撤销',{'排序编排'}),
                ('摄影集',{'展示创作'}),('阅读器，不要校对',{'长文阅读'}),
                ('不要批量审批，只看记录',set()),('长文本输入框',set()),('复制按钮',set())]:
            with self.subTest(task=task):
                data=brief(task,catalog)
                self.assertEqual(set(data.get('workflows',{})),goals)
                old=brief(task,dict(catalog,workflows={}))
                self.assertEqual([m['id'] for m in data['materials']],[m['id'] for m in old['materials']])
                if '对话框' in task:
                    self.assertIn('编辑',next(m for m in data['materials'] if m['id']=='effect-02')['when'])
        for text,key in [('批量审批','approval'),('长文校对，在对话框修改人名','proofread'),
                         ('播出单，拖动排序','reorder')]:
            self.assertEqual(brief(text,catalog)['examples'],['example '+key])
        for text in ('长文校对，不要弹窗','阅读器，不要校对','只看节目单，不要拖动排序','复制按钮'):
            self.assertNotIn('examples',brief(text,catalog))
        app=self.root/'proof'
        command(ROOT,'init',str(app),'--id','proof','--purpose','长文校对')
        self.assertEqual(set(json.loads(command(app,'brief'))['workflows']),{'长文阅读','编辑校对'})
        self.assertNotIn('examples',json.loads(command(app,'brief','批量审批')))
        self.assertEqual(set(json.loads((app/'design/project.json').read_text(encoding='utf-8'))['materials']),
                         {'button','field','selection','page-layouts'})

    def test_task_handoff(self):
        kit=isolated_kit(self.root,'Mac',self.root/'offline.zip')
        task='工单系统，批量审批，等待提交，只重试失败项，按状态下拉筛选'
        flags=('--action','行操作菜单','--exclude','导出')
        app=self.root/'审批'
        installed=json.loads(command(kit,'init',str(app),'--id','queue','--purpose',task,*flags))
        self.assertEqual(set(installed['materials']),{'page-layouts','button','field','selection',
                                                      'effect-08','effect-53','effect-59'})
        self.assertEqual(installed['materials'].count('effect-08'),1)
        self.assertEqual((app/'design/index.js').read_text(encoding='utf-8').count('anchored.js'),1)
        self.assertIn('system/pds_intent.py',json.loads((app/'design/pds.lock.json').read_bytes())['files'])
        for root in (ROOT,kit,app):
            # The moved copy can repeat the decision from DESIGN.md, without source navigation.
            raw=command(root,'brief',*((task,*flags) if root!=app else ()))
            self.assertLess(len(raw.replace('\n','\r\n').encode()),6144)
            data=json.loads(raw)
            self.assertEqual(next(iter(data['cases'])),'U52')
            self.assertIn('两条',data['retest']['U52'])
            self.assertIn('仍选中的失败编号',data['retest']['U52'])
            self.assertEqual(data['excluded'],['导出'])
            self.assertEqual(data.get('examples'),None if root==app else ['example approval'])
            self.assertEqual([r['render'] for r in data['materials'] if r['id']=='effect-08'],['select','dropdown'])
        explicit=json.loads(command(kit,'init',str(self.root/'other'),'--id','other','--purpose',task,
                                    '--mode','runtime','--materials','button'))
        self.assertEqual(explicit['materials'],['button','page-layouts'])

    def test_brief_next(self):
        cli=run_path(str(ROOT/CLI))
        snapshot=cli['inventory']()
        offline='check --project 交付目录 --profile offline --entry index.html'
        with patch.dict(cli['brief'].__globals__,inventory=lambda:snapshot):
            brief=cli['brief']
            data=brief('工单列表',actions=['select'],exclusions=['导出'])
            self.assertLess(list(data).index('next'),list(data).index('rules'))
            self.assertIn('init 新目录 --id app --purpose',data['next'])
            self.assertIn(offline,data['next'])
            self.assertIn('describe select --example',data['next'])
            self.assertIn('排除',data['next'])
            self.assertEqual(data['excluded'],['导出'])
            self.assertIn('init 新目录',brief('静态页面，取用按钮')['next'])
            for text in ('摄影集只展示静态图','工单列表，只参考设计','纯静态页面','只参考设计，做普通离线页'):
                hint=brief(text)['next']
                self.assertIn(offline,hint)
                self.assertNotRegex(hint,'init|render|describe')
            self.assertNotIn('next',brief('U33'))
            self.assertIn('brief',brief('')['next'])
            self.assertIn('排除',brief('',exclusions=['导出'])['next'])
            self.assertIn('composition',brief('日期区间 文件上传')['next'])
            self.assertNotIn('init',brief('effect-99')['next'])
            dense=brief('工单列表，侧栏、批量选择和状态切换')
            self.assertIn('parameters',dense)
            self.assertIn(offline,dense['next'])

    def test_task_boundaries(self):
        cli=run_path(str(ROOT/CLI))
        snapshot=cli['inventory']()
        with patch.dict(cli['brief'].__globals__,inventory=lambda:snapshot):
            for text,include,exclude in [
                ('候场队列，用键盘调整出场顺序，可撤销并复制名单',{'effect-55','effect-60'},{'table'}),
                ('候场队列，按出场时间降序，不要手动调序',{'table'},{'effect-55'}),
                ('校外活动，批量批准，部分失败后重试，无需等待',{'effect-53'},{'effect-59'}),
                ('只读工单系统，查看批量审批失败项',{'table'},{'effect-53','effect-59'}),
                ('只读工单列表，勾选多行复制编号',{'effect-53','effect-60'},{'effect-59'}),
                ('只读工单列表，勾选多行异步导出，无动效',{'table'},{'effect-09','effect-53','effect-59'}),
                ('工单列表，只参考设计，批量选择和异步导出',{'table'},{'effect-09','effect-53','effect-59'}),
                ('导出 CSV，导出 PNG，不要导出 PNG',{'effect-09'},{'effect-59'}),
                ('异步保存，保存成功提示，不要 loading',{'effect-09'},{'effect-59'}),
                ('阅读器，不要目录，保留阅读进度',{'effect-45'},{'effect-01','effect-18'}),
                ('摄影集只展示静态图',{'page-layouts'},set())]:
                with self.subTest(text=text):
                    data=cli['brief'](text)
                    hits=cli['search'](text,20)['results']
                    for rows in (data['materials'],hits):
                        ids={row['id'] for row in rows}
                        self.assertTrue(include<=ids and ids.isdisjoint(exclude),ids)
                        if '静态' in text:
                            self.assertFalse(any(key.startswith('effect-') for key in ids))
                    if 'effect-55' in include:
                        self.assertEqual(data['examples'],['example reorder'])
                        self.assertIn('撤销',data['business'])
                        self.assertIn('U46',data['retest'])
                    if '只读' in text or 'effect-55' in exclude:
                        self.assertNotIn('examples',data)
                        self.assertNotIn('U52',data.get('cases',{}))
                    if '无需等待' in text:
                        self.assertIn('U52',data['retest'])
                    if '不要目录' in text:
                        self.assertNotIn('目录',str([data[k] for k in ('pages','workflows','materials','review')]))
        for folder,task,flags,expected in [
                ('save','异步保存，保存成功提示',('--exclude','导出 PNG'),{'effect-09','effect-59'}),
                ('export','只读工单列表，勾选多行异步导出 CSV',('--action','59'),{'effect-09','effect-53','effect-59'})]:
            app=self.root/folder
            for cmd,key in [('brief','materials'),('search','results')]:
                rows=json.loads(command(ROOT,cmd,task,*flags))[key]
                self.assertTrue(expected <= {row['id'] for row in rows},task)
            installed=json.loads(command(ROOT,'init',str(app),'--id',folder,'--purpose',task,*flags))
            self.assertTrue(expected <= set(installed['materials']),task)
            self.assertIn('loading-button',command(app,'render','loading','--props','{"label":"确认","value":"submit"}'))
        for action,excluded in [('select','dropdown'),('dropdown','select')]:
            args=('--action','select','--action','dropdown','--exclude',excluded)
            for cmd,key in [('brief','materials'),('search','results')]:
                rows=json.loads(command(ROOT,cmd,*args))[key]
                self.assertEqual([row['render'] for row in rows if row['id']=='effect-08'],[action])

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
        # A fresh agent should be able to follow the guide without knowing any material IDs.
        guide=(src/'AGENTS.md').read_text(encoding='utf-8')
        example=re.search(r'`init [^`\n]*--purpose "([^"]+)"',guide)
        self.assertIsNotNone(example)
        first=self.root/'first'
        command(src,'init',str(first),'--id','first','--purpose',example[1])
        local_guide=(first/'AGENTS.md').read_text(encoding='utf-8')
        self.assertNotIn('`init ',local_guide)
        usage=re.search(r'`describe (\S+) --example`',local_guide)
        self.assertIsNotNone(usage)
        spec=json.loads(command(first,'describe',usage[1],'--example'))
        self.assertIn('render '+spec['render']+' --props',local_guide)
        self.assertEqual(command(first,'render',spec['render'],'--props',json.dumps(spec['props'])).strip(),spec['example'])
        command(src,'init','../my-project','--id','my-project','--purpose','批量整理资料',
                '--materials','page-layouts,button,input,textarea,radio,table,effect-53,popover,08,59,copy_button')
        project=self.root/'my-project'
        command(project,'preview')
        config = project/'design/project.json'
        settings = json.loads(config.read_text(encoding='utf-8'))
        image = project/'work.txt'
        write(project,image,'业务内容')
        settings['assets']={'work':{'path':'../work.txt'}}
        settings['tokens']={'page':'1080px'}
        write(project,config,json.dumps(settings))
        command(project,'build')
        added = ('add','../my-project','--materials','search,skeleton,autocomplete,badge,43')
        def snapshot():
            return {p.relative_to(project):p.read_bytes() for p in project.rglob('*') if p.is_file()}
        skeleton=json.loads(command(project,'describe','skeleton'))
        self.assertEqual(skeleton['status'],'indexed')
        self.assertIn('boundary',skeleton['contract'])
        self.assertEqual(json.loads(command(src,'status'))['revision'],json.loads(command(project,'status'))['revision'])
        hint=json.loads(command(project,'brief','skeleton effect-99'))
        self.assertIn('add 项目目录 --materials effect-43',hint['next'])
        self.assertNotIn('effect-99',hint['next'])
        self.assertIn('effect-99',hint['warningMaterial'])
        self.assertEqual(json.loads(command(project,'describe','骨架屏')),skeleton)
        rows=json.loads(command(project,'describe','skeleton','select'))
        self.assertEqual([r['status'] for r in rows],['indexed','portable'])
        self.assertEqual(command(project,'render','下拉菜单','--props',json.dumps(json.loads(
            command(project,'describe','下拉菜单'))['props'])),
            command(project,'render','08','--props',json.dumps(json.loads(command(project,'describe','08'))['props'])))
        pristine = snapshot()
        for name in ('design/index.css','system/catalog.json','design/reference.html','system/forms.js'):
            path = project/name
            write(project,path,'{}' if path.suffix=='.json' else '私人改动')
            before=snapshot()
            command(src,*added,success=False)
            self.assertEqual(snapshot(),before,name)
            if Path(name) in pristine: path.write_bytes(pristine[Path(name)])
            else: path.unlink()
        command(src,'add','../my-project','--materials','unknown',success=False)
        command(src,'add','../my-project','--materials',' , ',success=False)
        self.assertEqual(snapshot(),pristine)
        # A failure after changing the indexes and project config must not strand half an update.
        import export
        from pds_local import write_bytes
        def fail_once(root,path,content):
            if path.name=='index.js':
                raise OSError('模拟写入中断')
            write_bytes(root,path,content)
        with patch.object(export,'write_bytes',side_effect=fail_once),self.assertRaisesRegex(OSError,'模拟写入'):
            export.add(project,['effect-43','effect-64','effect-67'])
        self.assertEqual(snapshot(),pristine)
        self.assertEqual(json.loads(command(src,*added))['added'],['effect-43','effect-64','effect-67'])
        updated=snapshot()
        for path in ('work.txt','DESIGN.md','AGENTS.md'):
            self.assertEqual(updated[Path(path)],pristine[Path(path)])
        self.assertNotEqual(updated[Path('design/reference.html')],pristine[Path('design/reference.html')])
        restored=json.loads(updated[Path('design/project.json')])
        self.assertEqual({**restored,'materials':settings['materials']},settings)
        self.assertFalse(json.loads(command(src,*added))['changed'])
        self.assertEqual(snapshot(),updated)
        self.assertFalse((project/'system/specimen.css').exists())
        command(src,'add','../my-project','--materials','specimen')
        self.assertIn('specimen.css',(project/'design/index.css').read_text(encoding='utf-8'))
        shutil.rmtree(src)
        self.assertEqual(json.loads(command(project,'status'))['mode'],'project-copy')
        self.assertTrue(json.loads(command(project,'preview'))['preview'])
        self.assertTrue((project/'design/reference.html').is_file())
        for material in ('button','checkbox','switch','input','textarea','radio','slider','progress','empty','breadcrumb','pagination'):
            info=json.loads(command(project,'describe',material,'--example'))
            result=command(project,'render',material,'--props',json.dumps(info['props'],ensure_ascii=False))
            self.assertEqual(result.strip(),info['example'],material)
            self.assertNotIn('type="search"',result)
        # The same props must work under the public name and the numbered entry, after removing the source.
        for alias,number in [('popover','05'),('dropdown','effect-08'),('loading','59'),('copy_button','60'),
                             ('search','field'),('skeleton','43'),('autocomplete','64'),('badge','67')]:
            info=json.loads(command(project,'describe',alias,'--example'))
            self.assertEqual(info,json.loads(command(project,'describe',number,'--example')))
            for key in (alias,number):
                output=command(project,'render',key,'--props',json.dumps(info['props'])).strip()
                self.assertEqual(output,info['example'],key)
                self.assertNotIn('230px',output)
        select=json.loads(command(project,'describe','select','--example'))
        self.assertEqual(select['id'],'effect-08')
        self.assertIn('<select ',select['example'])
        for filename,markup in pages.items():
            write(project,project/filename,markup)
        report=json.loads(command(project,'check','--profile','offline'))
        self.assertTrue(report['ok'])
        self.assertEqual(set(report['businessPages']),set(pages))
        self.assertFalse(report['warnings'])
        # Business pages and the fixed system remain valid after dropping development assets.
        from project import PREVIEW_FILES
        self.assertFalse(any((project/'system'/f).exists() for f in PREVIEW_FILES))
        shipped='\n'.join(f.read_text(encoding='utf-8') for f in (project/'system').glob('*.css'))
        self.assertNotRegex(shipped,r'\.pds-(demo|studio|catalog|reference|anchor-preview|material-reference|layout-sample)\b|\bheight:\s*230px')
        self.assertIn('--stage:var(--pds-stage)',shipped)
        self.assertIn('.pds-demo',(project/'design/preview/foundation-preview.css').read_text(encoding='utf-8'))
        (project/'design/reference.html').unlink()
        shutil.rmtree(project/'design/preview')
        lean=json.loads(command(project,'check','--profile','offline'))
        self.assertTrue(lean['ok'])
        self.assertFalse(lean['warnings'])
        # Project-specific notes may contain long non-ASCII content and custom decisions.
        write(project,project/'DESIGN.md','中文项目约定。'*140)
        raw=command(project,'brief','输入框、按钮、轻提示、开关、搜索框、单选下拉、弹窗和表单验证')
        summary=json.loads(raw)
        self.assertLess(len(raw.encode()),6144)
        self.assertTrue(summary['rules'])
        self.assertTrue(summary['project']['design'])
        self.assertIn('effect-02',[m['id'] for m in summary['materials']])
        self.assertTrue(all(m['name'] and (m.get('use') or m.get('when')) for m in summary['materials']))
        self.assertTrue(summary['review'])
        self.assertFalse(any(note.startswith('brief ') for note in summary['review'].values()))

    def test_inline_delivery(self):
        root=self.root/'登记'
        command(ROOT,'init',str(root),'--mode','runtime','--id','records','--purpose','工单','--materials','08')
        def page(name):
            return command(ROOT,'inline','--project',str(root),'--entry',name)
        def review():
            return json.loads(command(ROOT,'check','--project',str(root),'--profile','offline'))['deferred']
        entry=root/'design/index.js'
        self.assertIn(entry.read_text(encoding='utf-8'),page('旧页.html'))
        command(ROOT,'inline','--project',str(root),'--entry','../越界.html',success=False)
        config=root/'design/project.json'
        data=json.loads(config.read_bytes())
        data['assets']={'name':{'path':'../标题.txt'}}
        write(root,root/'标题.txt','维修工单')
        write(root,config,json.dumps(data,ensure_ascii=False))
        command(ROOT,'build','--project',str(root))
        linked=entry.read_text(encoding='utf-8')
        (root/'资料').mkdir()
        for name,path in [('index.html','design/index.js'),('资料/详情.html','../design/index.js')]:
            html=page(name).replace('<script type="module">','<button class="pds-button">打开</button><script type="module">')
            self.assertFalse((root/name).exists())
            self.assertIn('new URL("'+path+'",import.meta.url)',html)
            write(root,root/name,html.replace('mount(document);','assetURL("name");mount(document);'))
        self.assertEqual(review(),[])
        top=root/'index.html'
        original=top.read_text(encoding='utf-8')
        raw=original.replace('new URL("design/index.js",import.meta.url)','import.meta.url')
        self.assertIn(linked,raw)
        write(root,top,raw)
        self.assertIn('assetURL',str(review()))
        write(root,root/'业务.js','export const ready = true;')
        for code in ('import "./业务.js";','import(window.chunk);','fetch(window.asset);',
                     '</script><script type="module" src="业务.js">'):
            write(root,top,original.replace('mount(document);','mount(document);'+code))
            self.assertIn('双击',str(review()))
        write(root,top,original.replace('mount(document);','new XMLHttpRequest();'))
        self.assertIn('业务请求',str(review()))
        (root/'脚本').mkdir()
        write(root,root/'脚本/取数.js','fetch("./标题.txt")')
        write(root,top,original.replace('mount(document);','import "./脚本/取数.js";'))
        self.assertIn('业务请求',str(review()))
        write(root,root/'脚本/取数.js','fetch("./缺件.txt")')
        self.assertIn('缺件.txt',command(ROOT,'check','--project',str(root),'--profile','offline',success=False))
        write(root,root/'缺件.txt','只有页面能读到')
        write(root,top,original.replace('mount(document);','new Worker("./脚本/取数.js");'))
        self.assertIn('缺件.txt',command(ROOT,'check','--project',str(root),'--profile','offline',success=False))
        write(root,top,original.split('<script')[0]+'<script src="design/index.js"></script>')
        self.assertIn('type="module"',str(review()))
        self.assertEqual(entry.read_text(encoding='utf-8'),linked)

    def test_runtime_delivery(self):
        root=self.root/'已有工程'
        root.mkdir()
        write(root,root/'AGENTS.md','保留宿主规则')
        (root/'.agents').mkdir()
        write(root,root/'.agents/custom.py','保留')
        args=('init',str(root),'--mode','runtime','--id','simple','--purpose','极简按钮','--materials','button')
        def snapshot():
            return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
        host=snapshot()
        design=root/'design'
        design.mkdir()
        self.assertIn('target-exists',command(ROOT,*args,success=False))
        design.rmdir()
        info=json.loads(command(ROOT,*args))
        self.assertEqual(info['mode'],'runtime')
        self.assertIsNone(info['baseline'])
        initial=snapshot()
        self.assertEqual(set(initial)-set(host),{'design/'+name for name in
            ('index.css','index.js','icons.svg','project.json','pds.lock.json','LICENSE')})
        self.assertLessEqual(sum(len(v) for k,v in initial.items() if k not in host),150*1024)
        self.assertNotIn(b'@import',initial['design/index.css'])
        self.assertNotRegex(initial['design/index.js'].decode(),r'check-geometry|pds-check[="\' ]|window.PersonalDesign|^import ')
        self.assertFalse(any(str(ROOT).encode() in data for data in initial.values()))
        self.assertIn('target-exists',command(ROOT,*args,success=False))
        for name in ('check','build','inspect','status'):
            command(ROOT,name,'--project',str(root))
        command(ROOT,'preview','--project',str(root),success=False)
        self.assertEqual(initial,snapshot())
        # A runtime can be opened directly from disk with both generated entries inlined.
        # Keep the user CSS and JS subject to the normal review and link checks.
        single=root/'单页.html'
        css,js=(initial['design/index.'+ext].decode() for ext in ('css','js'))
        page=(f'<style>\n{css}</style><body class="pds" data-pds-project="simple">'
              f'<button class="pds-button">保存</button><script type="module">\n{js}mount(document);</script>')
        def check_single(text,success=True):
            write(root,single,text)
            return command(ROOT,'check','--project',str(root),'--profile','offline',success=success)
        inline=json.loads(check_single(page))
        self.assertFalse(inline['warnings'] or inline['deferred'])
        linked=page.replace(js,'import {mount} from "./design/index.js";')
        self.assertIn('双击',str(json.loads(check_single(linked))['deferred']))
        hybrid=page.replace(f'<style>\n{css}</style>','<link rel="stylesheet" href="design/index.css">')
        self.assertFalse(json.loads(check_single(hybrid))['deferred'])
        custom=page.replace('</style>','.pds-button{height:15px}</style>')
        self.assertIn('U32',[i['id'] for i in json.loads(check_single(custom))['warnings']])
        self.assertIn('missing.js',check_single(page.replace('mount(document);','import "./missing.js"'),False))
        for bad in (page.replace(css,css[6:]),page.replace(js,js[6:]),page.replace('type="module"',''),
                    page.replace('<style>','<style media="print">'),'<template>'+page+'</template>',
                    page.replace('data-pds-project="simple"','data-pds-project="other"')):
            self.assertIn('missing-project-entry',check_single(bad,False))
        single.unlink()
        self.assertEqual(initial,snapshot())
        for action,changed in [('add',True),('add',False),('remove',True),('remove',False)]:
            result=json.loads(command(ROOT,action,str(root),'--materials','08,select'))
            self.assertEqual(result['changed'],changed)
            if action=='add':
                self.assertEqual((design/'index.js').read_text(encoding='utf-8').count("register('anchored'"),1)
                self.assertIn('<select',command(ROOT,'render','select','--project',str(root),
                                  '--props',json.dumps(dict(options=['甲','乙'],label='班组'))))
        self.assertEqual(initial,snapshot())
        lock=design/'pds.lock.json'
        data=json.loads(lock.read_bytes())
        self.assertEqual(data['format'],2)
        self.assertEqual(data['materials'],info['materials'])
        self.assertIn('render/button',data['inputs'])
        self.assertNotIn('table.js',data['inputs'])
        # An old lock has no evidence of compatibility. Read it strictly until explicit migration.
        data.pop('inputs')
        data.pop('materials')
        data['format']=1
        write(root,lock,json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        legacy=snapshot()
        command(ROOT,'build','--project',str(root))
        self.assertEqual(snapshot(),legacy)
        self.assertEqual(json.loads(command(ROOT,'upgrade',str(root)))['replace'],['design/pds.lock.json'])
        self.assertEqual(snapshot(),legacy)
        data['revision']='f'*24
        write(root,lock,json.dumps(data))
        previous=snapshot()
        for name in ('build','check'):
            command(ROOT,name,'--project',str(root),success=False)
        command(ROOT,'add',str(root),'--materials','08',success=False)
        self.assertFalse(json.loads(command(ROOT,'status','--project',str(root)))['compatible'])
        self.assertFalse(json.loads(command(ROOT,'upgrade',str(root)))['applied'])
        self.assertEqual(snapshot(),previous)
        command(ROOT,'upgrade',str(root),'--apply')
        self.assertEqual(initial,snapshot())
        lock.unlink()
        self.assertIn('恢复原清单',command(ROOT,'upgrade',str(root),'--apply',success=False))
        self.assertFalse(lock.exists())
        lock.write_bytes(initial['design/pds.lock.json'])
        config=design/'project.json'
        settings=json.loads(config.read_bytes())
        settings.update(density='compact',theme='neutral',tokens={'button-height':'40px'})
        write(root,config,json.dumps(settings))
        command(ROOT,'build','--project',str(root))
        self.assertIn('--pds-button-height:40px;', (design/'index.css').read_text(encoding='utf-8'))
        self.assertIn('"theme": "neutral"', (design/'index.js').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(lock.read_bytes())['inputs'],json.loads(initial['design/pds.lock.json'])['inputs'])
        config.write_bytes(initial['design/project.json'])
        command(ROOT,'build','--project',str(root))
        self.assertEqual(snapshot(),initial)
        import export
        from pds_local import write_bytes
        def interrupt(scope,path,content):
            write_bytes(scope,path,content)
            if path==lock:
                raise OSError('模拟写入中断')
        with patch.object(export,'write_bytes',side_effect=interrupt),self.assertRaisesRegex(OSError,'模拟写入中断'):
            export.migrate(root,add=['effect-08'],apply=True)
        self.assertEqual(snapshot(),initial)
        write(root,design/'index.js','业务改动')
        edited=snapshot()
        status=json.loads(command(ROOT,'status','--project',str(root)))
        self.assertTrue(status['compatible'])
        self.assertEqual(status['changedFiles'],['design/index.js'])
        for name in ('build','check'):
            command(ROOT,name,'--project',str(root),success=False)
        self.assertIn('design/index.js',command(ROOT,'upgrade',str(root),'--apply',success=False))
        self.assertEqual(edited,snapshot())

    def test_project_install_and_connect(self):
        from export import ENTRIES
        cli=run_path(str(ROOT/CLI))
        root=self.root/'记录'
        args=['init',str(root),'--id','notes','--purpose','记录','--materials','button']
        replace=Path.replace
        def fail_after(key):
            def interrupt(src,dest):
                result=replace(src,dest)
                if dest==root/key:
                    raise OSError('模拟写入中断')
                return result
            return patch.object(Path,'replace',interrupt)
        from io import StringIO
        with patch.object(sys,'argv',[str(CLI),*args]),patch('sys.stderr',new_callable=StringIO) as error:
            with fail_after('AGENTS.md'),self.assertRaises(SystemExit):
                cli['main']()
            self.assertIn('模拟写入中断',error.getvalue())
        self.assertFalse(root.exists())
        command(ROOT,*args)
        def snapshot():
            return {p.relative_to(root):p.read_bytes() if p.is_file() else None for p in root.rglob('*')}
        custom=root/'.agents/notes.txt'
        write(root,custom,'保留')
        original=snapshot()
        for key in ENTRIES[1:]:
            (root/key).unlink()
        shutil.rmtree(root/'.workbuddy')
        missing=snapshot()
        with fail_after(ENTRIES[-1]),self.assertRaisesRegex(OSError,'模拟写入中断'):
            cli['connect'](root)
        self.assertEqual(snapshot(),missing)
        self.assertTrue(cli['connect'](root)['changed'])
        self.assertFalse(cli['connect'](root)['changed'])
        self.assertEqual(snapshot(),original)
        (root/ENTRIES[0]).unlink()
        write(root,root/ENTRIES[-1],'本地入口')
        before=snapshot()
        self.assertIn('entry-exists',command(ROOT,'connect',str(root),success=False))
        self.assertEqual(snapshot(),before)

    def test_project_provenance(self):
        import export
        from project import CONFIG, LOCK, build
        root=self.root/'记录'
        command(ROOT,'init',str(root),'--id','notes','--purpose','记录','--materials','button')
        config=root/CONFIG
        lock=root/LOCK
        settings=json.loads(config.read_bytes())
        record=json.loads(lock.read_bytes())
        def snapshot():
            return {p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
        original=snapshot()
        for file,value,reason in (
                (lock,dict(record,revision='0'*24),'清单与本地固定包'),
                (lock,dict(record,mode='runtime'),'交付方式'),
                (config,dict(settings,baseline=dict(settings['baseline'],mode='runtime')),'baseline'),
                (config,dict(settings,baseline=dict(settings['baseline'],version='1.0.0')),'项目声明'),
                (config,dict(settings,baseline=dict(settings['baseline'],path='../other')),'system'),
                (config,dict(settings,materials='button'),'materials')):
            with self.subTest(reason=reason):
                write(root,file,json.dumps(value))
                before=snapshot()
                for args in [('status','--project',str(root)),('upgrade',str(root)),('connect',str(root))]:
                    self.assertIn(reason,command(ROOT,*args,success=False))
                with self.assertRaisesRegex(ValueError,reason):
                    build(config)
                with self.assertRaisesRegex(ValueError,reason):
                    export.migrate(root,apply=True,add=['field'])
                self.assertEqual(snapshot(),before)
                file.write_bytes(original[file.relative_to(root)])
        # Equivalent relative paths identify the same local copy even after a move.
        settings['baseline']['path']='./../system'
        write(root,config,json.dumps(settings))
        self.assertTrue(json.loads(command(ROOT,'status','--project',str(root)))['compatible'])
        self.assertFalse(export.migrate(root)['changed'])
        self.assertFalse(json.loads(command(ROOT,'connect',str(root)))['changed'])
        build(config)

    def test_project_status_repairs(self):
        import export
        from project import CONFIG, LOCK
        for mode in ('full','runtime'):
            root=self.root/mode
            command(ROOT,'init',str(root),'--id','records','--purpose','记录','--mode',mode,'--materials','button')
            def status(source=ROOT):
                return json.loads(command(source,'status','--project',str(root)))
            def snapshot():
                return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
            for name in ('notes.txt','design/.pds-staging'):
                write(root,root/name,'本地内容')
            original=snapshot()
            clean=status()
            self.assertTrue(clean['compatible'])
            self.assertFalse(clean['configChanged'] or clean['needsUpgrade'] or clean['changedFiles'] or clean['missingFiles'])
            self.assertFalse(export.migrate(root)['changed'])
            self.assertEqual(snapshot(),original)
            config=json.loads(original[CONFIG])
            write(root,root/CONFIG,json.dumps(dict(config,tokens={'page':'1080px'})))
            edit=root/'design/index.js'
            write(root,edit,'本地改动')
            (root/'design/index.css').unlink()
            before=snapshot()
            state=status()
            self.assertEqual(state['changedFiles'],['design/index.js'])
            self.assertEqual(state['missingFiles'],['design/index.css'])
            self.assertTrue(state['configChanged'] and state['compatible'])
            self.assertIn('核对',state['next'])
            self.assertEqual(export.migrate(root,apply=True)['conflicts'],state['changedFiles'])
            command(ROOT,'build','--project',str(root),success=False)
            self.assertEqual(snapshot(),before)
            edit.write_bytes(original['design/index.js'])
            self.assertIn('build',status()['next'])
            command(ROOT,'build','--project',str(root))
            self.assertFalse(status()['configChanged'])
            (root/CONFIG).write_bytes(original[CONFIG])
            command(ROOT,'build','--project',str(root))
            self.assertEqual(snapshot(),original)
            missing='system/release.json' if mode=='full' else 'design/icons.svg'
            (root/missing).unlink()
            state=status()
            self.assertEqual(state['missingFiles'],[missing])
            self.assertFalse(state['changedFiles'] or state['needsUpgrade'])
            self.assertIn('upgrade',state['next'])
            self.assertEqual(export.migrate(root)['create'],[missing])
            self.assertTrue(export.migrate(root,apply=True)['applied'])
            self.assertEqual(snapshot(),original)
            if mode=='runtime':
                continue
            (root/OTHER).unlink()
            self.assertIn('connect',status()['next'])
            command(ROOT,'connect',str(root))
            self.assertEqual(snapshot(),original)
            command(root,'preview')
            (root/'design/reference.html').unlink()
            self.assertIn('preview',status()['next'])
            shutil.rmtree(root/'design/preview')
            for source in (root,ROOT):
                state=status(source)
                self.assertEqual(state['optionalMissing'],state['missingFiles'])
                self.assertIn('check',state['next'])
            command(root,'check','--profile','offline')
            self.assertFalse(export.migrate(root,add=['button'],apply=True)['changed'])
            self.assertFalse((root/'design/preview').exists())
            config['materials'].append('effect-43')
            write(root,root/CONFIG,json.dumps(config))
            self.assertIn('upgrade',status()['next'])
            self.assertTrue(export.migrate(root,apply=True)['applied'])
            self.assertFalse(status()['configChanged'])
            self.assertFalse({'notes.txt','design/.pds-staging'} & json.loads((root/LOCK).read_bytes())['files'].keys())

    def test_managed_upgrade(self):
        import export
        from project import digest
        from pds_local import write_bytes
        root=self.root/'任务'
        command(ROOT,'init',str(root),'--id','task','--purpose','表单','--materials','button,select,05',
                '--theme','neutral','--density','compact','--tokens','{"page":"1080px"}')
        command(root,'preview')
        def snapshot():
            return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
        lock=root/'design/pds.lock.json'
        initial=snapshot()
        data=json.loads(lock.read_bytes())
        self.assertEqual(data['mode'],'full')
        for key,value in data['files'].items():
            self.assertEqual(value,digest(initial[key]))
        # User-owned files never participate in removal or replacement.
        for name in ('AGENTS.md','DESIGN.md','index.ts','system/customer.js'):
            original=(root/name).read_text(encoding='utf-8') if (root/name).exists() else ''
            write(root,root/name,original+'业务内容')
            self.assertNotIn(name,data['files'])
        selected=lambda name:json.loads(command(ROOT,'remove',str(root),'--materials',name))['removed']
        self.assertEqual(selected('select'),['effect-08'])
        self.assertTrue((root/'system/anchored.js').is_file())
        self.assertEqual(selected('05'),['effect-05'])
        self.assertFalse((root/'system/anchored.js').exists())
        self.assertEqual(selected('05'),[])
        self.assertEqual(json.loads(command(root,'describe','table'))['status'],'indexed')
        self.assertIn('add 项目目录 --materials table',json.loads(command(root,'brief','table'))['next'])
        command(ROOT,'add',str(root),'--materials','table')
        self.assertEqual(json.loads(command(root,'describe','table'))['status'],'foundation')
        self.assertIn('table.js',(root/'design/index.js').read_text(encoding='utf-8'))
        self.assertEqual(selected('table'),['table'])
        self.assertFalse((root/'system/table.js').exists())
        command(ROOT,'add',str(root),'--materials','select')
        old=snapshot()
        key='design/pds.lock.json'
        # Reproduce an installed older build with a different index and an obsolete file.
        data=json.loads(old[key])
        data['revision']='0'*24
        release='system/release.json'
        previous=json.loads(old[release])
        previous['revision']=data['revision']
        for path,content in [(release,json.dumps(previous)),('system/runtime.js','旧运行时'),
                             ('system/check-geometry.js','旧检查器')]:
            write(root,root/path,content)
            data['files'][path]=digest(content.encode())
        write(root,lock,json.dumps(data))
        before=snapshot()
        args=('upgrade',str(root))
        result=json.loads(command(ROOT,*args))
        self.assertEqual(result['remove'],['system/check-geometry.js'])
        self.assertIn('system/runtime.js',result['replace'])
        self.assertFalse(result['applied'])
        self.assertEqual(before,snapshot())
        for name in ('system/runtime.js','system/check-geometry.js','design/reference.html'):
            write(root,root/name,'定制文件')
            dirty=snapshot()
            conflict=json.loads(command(ROOT,*args,'--apply',success=False))
            self.assertEqual(conflict['conflicts'],[name])
            self.assertEqual(dirty,snapshot())
            (root/name).write_bytes(before[name])
        data['files']['system/customer.js']=digest(before['system/customer.js'])
        write(root,lock,json.dumps(data))
        self.assertIn('未知文件',command(ROOT,*args,'--apply',success=False))
        lock.write_bytes(before[key])
        def fail_write(scope,path,content):
            write_bytes(scope,path,content)
            if path==lock:
                raise OSError('中断')
        with patch.object(export,'write_bytes',side_effect=fail_write),self.assertRaisesRegex(OSError,'中断'):
            export.migrate(root,apply=True)
        self.assertEqual(before,snapshot())
        with patch.object(export,'verify_entries',side_effect=ValueError('重建异常')),self.assertRaisesRegex(ValueError,'重建异常'):
            export.migrate(root,apply=True)
        self.assertEqual(before,snapshot())
        self.assertTrue(json.loads(command(ROOT,*args,'--apply'))['applied'])
        self.assertEqual(old,snapshot())
        self.assertFalse(json.loads(command(ROOT,*args,'--apply'))['changed'])
        self.assertEqual(old,snapshot())
        lock.unlink()
        before=snapshot()
        self.assertFalse(json.loads(command(ROOT,'status','--project',str(root)))['managed'])
        self.assertFalse(json.loads(command(ROOT,*args))['applied'])
        self.assertEqual(before,snapshot())
        command(ROOT,*args,'--apply')
        self.assertEqual(old,snapshot())
        lock.unlink()
        write(root,root/release,json.dumps({'version':previous['version']}))
        self.assertIn('revision',json.loads(command(ROOT,'status','--project',str(root)))['notice'])
        before=snapshot()
        self.assertIn(release,json.loads(command(ROOT,*args,'--apply',success=False))['conflicts'])
        self.assertEqual(before,snapshot())
        # Exercise the explicit old-source path without relying on Git history in a CI checkout.
        kit=self.root/'旧库'
        for path in inventory():
            target=kit/path.relative_to(ROOT)
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(path,target)
        # This fixture emulates a historical release with a different revision and no lock.
        (kit/'个人设计系统/dist/release.json').write_bytes(json.dumps(previous).encode())
        (root/release).write_bytes(json.dumps(previous).encode())
        original=snapshot()
        self.assertFalse(json.loads(command(ROOT,*args,'--from',str(kit)))['applied'])
        self.assertEqual(snapshot(),original)
        self.assertTrue(json.loads(command(ROOT,*args,'--from',str(kit),'--apply'))['applied'])
        self.assertEqual(snapshot(),old)

    def test_retired_module_upgrade(self):
        import export
        from project import digest
        kit=self.root/'旧取用源'
        for path in inventory():
            target=kit/path.relative_to(ROOT)
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(path,target)
        dist=kit/'个人设计系统/dist'
        retired='system/old-anchor.js'
        (dist/'anchored.js').rename(dist/'old-anchor.js')
        for name in ('portable.json','system.json'):
            path=dist/name
            write(kit,path,path.read_text(encoding='utf-8').replace('"anchored.js"','"old-anchor.js"'))
        release=json.loads((dist/'release.json').read_bytes())
        write(kit,dist/'release.json',json.dumps(dict(release,revision='1'*24)))
        root=self.root/'项目'
        command(kit,'init',str(root),'--id','task','--purpose','登记进度','--materials','select')
        lock=root/'design/pds.lock.json'
        initial=lock.read_bytes()
        def snapshot():
            return {path.relative_to(root):path.read_bytes() for path in root.rglob('*') if path.is_file()}
        original=snapshot()
        self.assertIn('--from',command(ROOT,'upgrade',str(root),'--apply',success=False))
        self.assertIn('system/release.json',export.migrate(root,old_source=ROOT,apply=True)['conflicts'])
        def upgrade(**kw):
            return export.migrate(root,old_source=kit,**kw)
        self.assertEqual(upgrade()['remove'],[retired])
        self.assertEqual(original,snapshot())
        with patch.object(export,'verify_entries',side_effect=ValueError('中断')),self.assertRaises(ValueError):
            upgrade(apply=True)
        self.assertEqual(original,snapshot())
        # Neither editing the old file nor rewriting the lock grants permission to remove it.
        for key in (retired,'system/customer.js'):
            write(root,root/key,'手改')
            data=json.loads(initial)
            data['files'][key]=digest((root/key).read_bytes())
            write(root,lock,json.dumps(data))
            before=snapshot()
            self.assertEqual(upgrade(apply=True)['conflicts'],[key])
            self.assertEqual(before,snapshot())
            lock.write_bytes(initial)
            if key==retired:
                self.assertEqual(upgrade(apply=True)['conflicts'],[key])
                (root/key).write_bytes(original[Path(key)])
        unlocked=shutil.copytree(root,self.root/'无清单')
        (unlocked/'design/pds.lock.json').unlink()
        for folder in (root,unlocked):
            self.assertTrue(export.migrate(folder,old_source=kit,apply=True)['applied'])
            self.assertFalse((folder/retired).exists())
            self.assertTrue((folder/'system/anchored.js').is_file())
            self.assertEqual((folder/'system/customer.js').read_text(encoding='utf-8'),'手改')

    def test_sample_upgrade(self):
        import check_docs
        from project import project_entries
        from pds_review import stamp
        system=json.loads((SYSTEM/'dist/system.json').read_bytes())
        portable=json.loads((SYSTEM/'dist/portable.json').read_bytes())
        originals={}
        for folder in sorted(check_docs.SAMPLE_COVERS)[:2]:
            dest=self.root/folder.name
            dest.mkdir()
            text=(folder/'index.html').read_text(encoding='utf-8')
            guide=(folder/'DESIGN.md').read_text(encoding='utf-8')
            version=check_docs.sample_config(text)[1]['version']
            if version!=system['version']:
                text=check_docs.embedded_sample(text,system,portable,upgrade=True)
                guide=guide.replace('取用 '+version,'取用 '+system['version'])
            originals[dest]=(text,guide)
            raw,config=check_docs.sample_config(text)
            # Compare with a real lightweight entry. Page-owned assets (e.g. #plate) stay in the HTML.
            runtime={k:config[k] for k in ('id','materials','theme','density','tokens') if k in config}
            runtime.update(schemaVersion=1, baseline=dict(mode='runtime',version=config['version']))
            entry=project_entries(dest/'design/project.json',candidate=runtime)
            self.assertTrue(check_docs.sample_block(text,'css',config['id'])[1] in entry['css'],folder.name)
            script=check_docs.sample_block(text,'js',config['id'])[1].removesuffix('window.PersonalDesign = PersonalDesign;')
            self.assertTrue(re.sub(r'\n+', '\n', script) in re.sub(r'\n+', '\n', entry['js']),folder.name)
            # Stand in for an older, correctly stamped single-file delivery.
            config.update(version='0.0.1',release='0.0.1')
            text=text.replace(raw,json.dumps(config,ensure_ascii=False),1)
            text=text.replace('personal-frontend-'+system['version'],'personal-frontend-0.0.1',1)
            start='/* pds:js '
            head,block=text.split(start)
            _,rest=block.split(' */\n',1)
            js,tail=rest.split('\n/* /pds:js */')
            js=js.replace("const release = '"+system['version']+"'","const release = '0.0.1'")
            write(dest,dest/'index.html',head+start+stamp(js)+' */\n'+js+'\n/* /pds:js */'+tail)
            write(dest,dest/'DESIGN.md',guide.replace('取用 '+system['version'],'取用 0.0.1'))
        with patch.object(check_docs,'ROOT',self.root),patch.object(check_docs,'SAMPLE_COVERS',originals):
            def run(*codes):
                return check_docs.refresh_samples(system,portable,set(codes))
            a,b=originals
            self.assertEqual(run()['pinned'],['01','02'])
            second=b/'index.html'
            frozen=second.read_bytes()
            write(b,second,frozen.decode().replace('/* /pds:css */','.custom{}\n/* /pds:css */'))
            def snapshot():
                return [p.read_bytes() for p in sorted(self.root.glob('*/*'))]
            before=snapshot()
            with self.assertRaisesRegex(ValueError,'手工改动'):
                run('01','02')
            self.assertEqual(before,snapshot())
            second.write_bytes(frozen)
            result=run('01')
            self.assertEqual(result['upgraded'],['01'])
            self.assertEqual(result['pinned'],['02'])
            self.assertEqual(second.read_bytes(),frozen)
            self.assertEqual(run('02')['upgraded'],['02'])
            self.assertEqual(run()['current'],['01','02'])
            for folder,(text,guide) in originals.items():
                self.assertEqual((folder/'index.html').read_text(encoding='utf-8'),text)
                self.assertEqual((folder/'DESIGN.md').read_text(encoding='utf-8'),guide)

    def test_rollback_conflicts(self):
        from pds_local import apply_files, file_bytes
        before={'restore':b'old','new':None,'replace':b'old','delete':b'old'}
        updates={'restore':b'next','new':b'next','replace':b'next','delete':None}
        for key,data in before.items():
            if data is not None:
                (self.root/key).write_bytes(data)
        conflicts=('new','replace','delete')
        def concurrent_write():
            for key in conflicts:
                (self.root/key).write_bytes(b'external')
        with self.assertRaisesRegex(ValueError,'写后复核不一致') as caught:
            apply_files(self.root,before,updates,verify=concurrent_write)
        self.assertEqual(str(caught.exception.__cause__),'写后复核不一致：new')
        for key in conflicts:
            self.assertIn(key,str(caught.exception))
            self.assertEqual(file_bytes(self.root,key),b'external')
        self.assertEqual(file_bytes(self.root,'restore'),b'old')

    def test_package_pair(self):
        import 打包迁移库 as pack
        from pds_local import write_bytes
        files={ROOT/'README.md'}
        folder=self.root/'output/delivery'
        folder.mkdir(parents=True)
        with patch('check_docs.DELIVERY',folder),patch.object(pack,'ROOT',self.root), \
             patch.object(pack,'inventory',return_value=files),patch.object(pack,'check'), \
             patch.object(pack,'check_documents'),patch('builtins.print'):
            paths=targets()
            for path in paths.values():
                path.write_bytes(b'previous')
            def interrupt(root,path,data):
                write_bytes(root,path,data)
                if path==paths['Windows']:
                    self.assertNotEqual(paths['Mac'].read_bytes(),b'previous')
                    raise OSError('第二份写入中断')
            with patch.object(pack,'write_bytes',interrupt),self.assertRaisesRegex(OSError,'第二份写入中断'):
                pack.package()
            for path in paths.values():
                self.assertEqual(path.read_bytes(),b'previous')
            pack.package()
            for platform,path in paths.items():
                self.assertTrue(package_current(path,delivery_entries(files,delivery_guides(platform))))

    def test_optional_exports(self):
        folder=self.root/'output/delivery'
        folder.mkdir(parents=True)
        current=folder/'个人前端双基准库_1.2.3_Mac.zip'
        old=folder/'个人前端双基准库_1.2.2_Mac.zip'
        with patch('check_docs.ROOT',self.root),patch('check_docs.DELIVERY',folder), \
             patch('check_docs.targets',return_value={'Mac':current}):
            warning='本地离线包与当前交付不符'
            self.assertNotIn(warning,check_tree(set(),delivery_files=set()))
            write(self.root,old,'previous local build')
            self.assertEqual(check_tree(set(),delivery_files=set())[warning],[old.name])
            with self.assertRaisesRegex(ValueError,'归档'):
                check_tree(set(),packaging=True)
            write(self.root,current,'current local build')
            with self.assertRaisesRegex(ValueError,'版本混杂'):
                check_tree(set())
            old.unlink()
            check_tree(set(),packaging=True)
            guide=self.root/'guide'
            guide.write_bytes(b'first build')
            current.write_bytes(delivery_archive(delivery_entries({guide},{})).getvalue())
            with patch('check_docs.delivery_guides',return_value={}):
                self.assertNotIn(warning,check_tree({guide},delivery_files={guide}))
                guide.write_bytes(b'second build')
                self.assertEqual(check_tree({guide},delivery_files={guide})[warning],[current.name])
            write(self.root,folder/'extra.zip','unrelated')
            with self.assertRaisesRegex(ValueError,'extra.zip'):
                check_tree({guide})

    def test_compositions(self):
        for platform,archive in targets().items():
            with self.subTest(platform=platform):
                folder=self.root/platform
                folder.mkdir()
                kit=isolated_kit(folder,platform,archive)
                names=json.loads(command(kit,'example'))['examples']
                self.assertEqual(set(names),{'approval','ledger','proofread','reorder'})
                command(kit,'example','missing',success=False)
                for key,title in names.items():
                    dest=folder/title
                    data=json.loads(command(kit,'example',key,str(dest)))
                    self.assertTrue(all((kit/p).is_file() for p in data['sources']))
                    page=dest/'index.html'
                    self.assertEqual(Path(data['entry']),page)
                    original=page.read_bytes()
                    command(kit,'example',key,str(dest),success=False)
                    self.assertEqual(page.read_bytes(),original)
                    result=json.loads(command(kit,'check','--project',str(dest),'--profile','offline'))
                    self.assertTrue(result['ok'])
                    self.assertFalse(result['warnings'])
                    if key in ('approval','ledger'):
                        self.assertIn('U52',[m['id'] for m in result['manual']])

    def test_independent_projects(self):
        for platform,archive in targets().items():
            with self.subTest(platform=platform):
                folder=self.root/platform
                folder.mkdir()
                dest=isolated_copy(folder,platform,archive)
                self.assertFalse((dest/'system/examples').exists())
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
                self.assertNotIn('checkGeometry',runtime)
                self.assertIn('PersonalDesign.checkGeometry = checkGeometry',
                              (dest/'design/preview/check-geometry.js').read_text(encoding='utf-8'))
                self.assertIn('PersonalDesign.checkReady', (dest/'design/index.js').read_text(encoding='utf-8'))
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
                    combined=json.loads(command(dest,'brief','工单列表、表格、搜索框、单选下拉、弹窗、开关、按钮、复选框和表单校验'))
                    self.assertEqual(combined['parameters']['button-height'],f'{height}px')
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

        # Keep cache keys independent of line numbers. Even a transitive helper change
        # must invalidate just its own rule and retain an unresolved warning next time.
        rules=self.root/'color_rule.py'
        def verify_rule(text,source=True):
            write(self.root,rules,text)
            scope={'__name__':'test_rules'}
            exec(compile(text,str(rules) if source else '<generated>','exec'),scope)
            review=Review(self.root,{})
            review.add('U16',self.root/'page.css','color',[1],scope['inspect_color'])
            review.add('U33',self.root/'page.css','switch',True,lambda value:None)
            return review.run(cache='helpers.json')
        text="""def invalid(value):
    return value > 1
def any_invalid(values):
    return any(invalid(item) for item in values)
def inspect_color(values):
    return '色偏' if any_invalid(values) else ''
"""
        self.assertEqual(verify_rule(text)['ran'],['U16','U33'])
        self.assertEqual(verify_rule('# comment\n'+text.replace(' > ','>'))['ran'],[])
        changed=text.replace(' > ',' >= ')
        update=verify_rule(changed)
        self.assertEqual(update['ran'],['U16'])
        self.assertEqual(update['warnings'][0]['reason'],'色偏')
        repeated=verify_rule(changed)
        self.assertEqual(repeated['ran'],[])
        self.assertEqual(repeated['warnings'],update['warnings'])
        for _ in range(2):
            self.assertEqual(verify_rule(changed,False)['ran'],['U16'])
        self.assertFalse(verify_rule(text)['warnings'])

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
        observed=verify(body=cover)['manual']
        self.assertEqual([r['id'] for r in observed].count('U41'),1)
        self.assertEqual(verify(body=cover)['manual'],observed)
        write(dest,hero,'second')
        self.assertEqual(verify(body=cover)['ran'],['U41'])
        search=verify('#q{background:#eee}',body=cover)
        self.assertEqual([w['id'] for w in search['warnings']],['U34'])
        overrides='.pds-switch-track{background:#ddd}.pds-search{border-color:#ddd}.pds-content-segment>.thumb{box-shadow:inset 0 0 0 1px #ddd}'
        self.assertEqual({w['id'] for w in verify(overrides)['warnings']},{'U33','U34','U35'})
        picker='.desk [data-pds-theme-picker] > .pds-content-segment > button{width:auto;font-size:13px}'
        self.assertEqual([w['id'] for w in verify(picker)['warnings']],['U35'])
        self.assertFalse(verify('[data-pds-theme-picker]{width:auto}.pds-content-segment>button{width:auto}')['warnings'])
        self.assertFalse(verify('@media (forced-colors:active){'+overrides+'}')['warnings'])
        # Ordinary infrastructure errors keep the established blocking behaviour.
        write(dest,page,page.read_text(encoding='utf-8')+'<a href="gone.html">失效</a>')
        self.assertIn('缺少本地目标',command(dest,'check',success=False))

    def test_page_review(self):
        app=self.root/'复制'
        command(ROOT,'init',str(app),'--id','copy','--purpose','复制资料','--materials','button,60')
        button=command(app,'render','effect-60','--props','{"text":"测试原文"}')
        page=f'''<link rel="stylesheet" href="design/index.css"><body class="pds" data-pds-project="copy">
<main>{button}<p>正文</p></main><script type="module">import {{mount}} from "./design/index.js";mount(document);</script>'''
        write(app,app/'a.html',page)
        write(app,app/'b.html',page.split('<script')[0]+'''<link rel="stylesheet" href="app.css">
<script type="module" src="app.js"></script>''')
        write(app,app/'app.js','''import {mount,PersonalDesign} from "./design/index.js";
import {onCopy} from "./copy.js";
PersonalDesign.create("copy-button",document.querySelector("[data-pds-feedback]"),{onCopy});
mount(document);''')
        write(app,app/'copy.js','export async function onCopy(text){await navigator.clipboard.writeText(text);return true}')
        write(app,app/'app.css','@import "button.css";')
        style=app/'button.css'
        write(app,style,'')
        def check():
            return json.loads(command(app,'check','--profile','offline'))
        first=check()
        write(app,app/'a.html',page.replace('正文','修改文字'))
        same=check()
        self.assertEqual((same['mode'],same['ran'],same['pageReview']),('unchanged',[],{}))
        self.assertEqual(same['manual'],first['manual'])
        write(app,app/'copy.js','export function onCopy(text){return Promise.resolve(true)}')
        changed=check()
        self.assertEqual(changed['pageReview'],{'b.html':['script']})
        self.assertTrue({'U12','U17'}<=set(changed['ran']))
        self.assertEqual([r['file'] for r in changed['manual'] if r['id']=='U12'],['b.html'])
        self.assertNotIn('Promise.resolve',(app/'tmp/check/pds-review.json').read_text())
        write(app,style,'.pds-button{block-size:80px}')
        bad=check()
        self.assertEqual(bad['ran'],['U32'])
        self.assertEqual([w['id'] for w in bad['warnings']],['U32'])
        self.assertEqual(bad['geometryReview'][0]['properties'],['block-size'])
        self.assertIn('checkGeometry(document, ["U32"])',bad['remaining'])
        self.assertEqual(check()['manual'],bad['manual'])
        write(app,style,'.btn{--custom-size:48px;block-size:var(--custom-size)}')
        self.assertFalse(check()['warnings'])
        write(app,style,'.btn{--custom-size:80px;block-size:var(--custom-size)}')
        scoped=check()
        self.assertEqual((scoped['ran'],scoped['mode'],scoped['status']),([], 'affected','review'))
        self.assertEqual(scoped['pageReview'],{'b.html':['style']})
        self.assertIn('PersonalDesign.checkGeometry()',scoped['remaining'])
        write(app,app/'a.html',page.replace('mount(document);','mount(document.body);'))
        self.assertEqual(check()['pageReview'],{'a.html':['script']})
        write(app,app/'a.html',page.replace(button,''))
        empty=check()
        self.assertTrue(any('a.html' in row and '未发现静态控件' in row for row in empty['deferred']))

    def test_batch_recovery(self):
        task='工单列表，批量审批，部分失败后只重试失败项'
        self.assertIn('U52',json.loads(command(ROOT,'brief',task))['retest'])
        for mode in ('full','runtime'):
            app=self.root/mode
            args=('--mode','runtime','--materials','field,table,53,59') if mode=='runtime' else ()
            installed=json.loads(command(ROOT,'init',str(app),'--purpose',task,'--id','queue',*args))
            self.assertEqual('effect-59' in installed['materials'],mode=='runtime')
            html='''<!doctype html><link rel="stylesheet" href="design/index.css">
<body class="pds" data-pds-project="queue"><main><form><input name="category"></form>
<table data-pds-table><tr data-id="1"><td><input type="checkbox" data-row-select></td></tr></table>
<button>批准所选</button></main><script type="module" src="submit.js"></script>'''
            script='import {mount} from "./design/index.js";mount(document);'
            def check():
                result=json.loads(command(ROOT,'check','--project',str(app)))
                self.assertEqual(result['level'],'static-only')
                ids=[m['id'] for m in result['manual']]
                self.assertEqual(len(ids),len(set(ids)))
                self.assertNotEqual(result['status'],'ok')
                return result,ids
            if mode=='full':
                html=html.replace('批准所选</button>','批量审批</button><button id="retry">重试失败项</button>')
            write(app,app/'submit.js',script)
            write(app,app/'index.html',html)
            first,ids=check()
            self.assertIn('U52',ids)
            repeated,ids=check()
            self.assertEqual(repeated['manual'],first['manual'])
            self.assertIn('manual',repeated['remaining'])
            if mode=='full':
                self.assertEqual(repeated['ran'],[])
                self.assertIn('保留',repeated['remaining'])
                write(app,app/'submit.js',script+'document.querySelector("#retry").onclick=()=>document.querySelector("form").requestSubmit();')
                changed,ids=check()
                self.assertIn('U52',ids)
                self.assertIn('U52',changed['ran'])
                self.assertIn('U52',changed['remaining'])
            write(app,app/'index.html',html.replace('data-row-select',''))
            self.assertIn('U52',check()[1])
            write(app,app/'index.html',html.replace('type="checkbox" data-row-select','type="text"'))
            self.assertNotIn('U52',check()[1])
            submit=html[html.index('<button>'):html.index('</main>')]
            write(app,app/'index.html',html.replace(submit,'<button>导出所选</button><p>批量提交后可重试失败项</p>'))
            self.assertNotIn('U52',check()[1])
            # Even when a table is installed, the button alone only needs its own action.
            write(app,app/'submit.js',script)
            write(app,app/'index.html',html.split('<main>')[0]+'''<main><button class="pds-button">确认</button></main>
<script type="module" src="submit.js"></script>''')
            for _ in range(2):
                self.assertEqual(check()[1],['U40'])

    def test_layout_advice(self):
        side=json.loads(command(ROOT,'brief','右侧栏'))
        self.assertIn('U39',side['cases'])
        self.assertIn('data-pds-side="right"',side['materials'][0]['example'])
        row=json.loads(command(ROOT,'brief','工单标题'))
        self.assertEqual([entry['id'] for entry in row['materials']],['table'])
        self.assertIn('U51',row['cases'])
        for query,code in [('右侧栏','U49'),('信息密度','U50'),('selection stripe','U51')]:
            brief=json.loads(command(ROOT,'brief',query))
            self.assertIn(code,brief['cases'])
            self.assertEqual(json.loads(command(ROOT,'brief',code))['checks'],['check','checkGeometry'])
        dest=self.root/'资料库'
        command(ROOT,'init',str(dest),'--id','shelf','--purpose','整理记录','--materials','page-layouts')
        def inspect(bar='',panel='对照',row='记录',extra=''):
            html=f'''<!doctype html><link rel="stylesheet" href="design/index.css">
<style>nav a[aria-current=page]{{background:#ddd;{bar}}}
{extra}
@media (forced-colors:active){{nav a[aria-current=page]{{background:Highlight;border-left:3px solid CanvasText}}}}</style>
<body class="pds" data-pds-project="shelf"><nav><a aria-current="page">当前</a><a>其他</a></nav>
<main><ul><li>{row}</li></ul></main><aside>{panel}</aside>
<script type="module">import {{mount}} from "./design/index.js";mount(document);</script></body>'''
            write(dest,dest/'index.html',html)
            return json.loads(command(dest,'check'))
        normal=inspect()
        self.assertFalse(normal['warnings'])
        self.assertTrue({'U49','U50','U51'} <= {w['id'] for w in normal['manual']})
        checker=dest/'design/preview/check-geometry.js'
        source_text=checker.read_text(encoding='utf-8')
        write(dest,checker,source_text.replace('相比相邻项同时增加底色','相比相邻项增加底色'))
        affected=inspect()
        self.assertEqual(affected['ran'],['U18','U51'])
        self.assertEqual({m['id'] for m in affected['warnings']},{'U18'})
        self.assertEqual(inspect()['ran'],[])
        write(dest,checker,source_text)
        self.assertEqual(inspect()['warnings'],[])
        bar='border-inline-start:3px solid var(--pds-accent)'
        flagged=inspect(bar)
        self.assertTrue(flagged['ok'])
        self.assertEqual(flagged['status'],'warning')
        self.assertEqual(flagged['ran'],['U51'])
        self.assertEqual([w['id'] for w in flagged['warnings']],['U51'])
        same=inspect(bar)
        self.assertEqual(same['ran'],[])
        self.assertEqual(same['warnings'],flagged['warnings'])
        self.assertEqual(inspect(bar,'已选记录')['ran'],['U49'])
        self.assertEqual(inspect(bar,'已选记录','对象名称')['ran'],['U49','U50'])
        self.assertEqual(inspect(bar,'已选记录','对象名称','main{overflow-x:auto}')['ran'],['U49'])
        self.assertFalse(inspect('border-left:3px solid transparent')['warnings'])
        marker='content:"";position:absolute;left:0;width:3px;top:8px;bottom:8px;background:var(--pds-accent)'
        current='.entry[aria-pressed=true]'
        combined=current+'{background:var(--pds-soft)}'
        for suffix in [
            current+'::before{'+marker+'}',
            '.entry::before{'+marker+';opacity:0}'+current+'::before{opacity:1}',
        ]:
            self.assertEqual([w['id'] for w in inspect(extra=combined+suffix)['warnings']],['U51'])
        for suffix in [current+':focus-visible::before{'+marker+'}',
                       '@media(forced-colors:active){'+current+'::before{'+marker+'}}',
                       current+'::after{'+marker+';opacity:0}']:
            self.assertFalse(inspect(extra=combined+suffix)['warnings'])

    def test_tab_and_dropdown_review(self):
        from pds_review import attributes, css
        from pds_markup import dropdown, select_control, tabs
        catalog=json.loads((SYSTEM/'dist/catalog.json').read_text(encoding='utf-8'))['cases']
        def inspect(markup,style=''):
            doc=Markup()
            doc.feed(markup)
            doc.close()
            review=Review(self.root,{})
            page=self.root/'index.html'
            attributes(review,page,doc,[],False,[])
            css(review,page,[style])
            hints=inspect_actions(review,page,doc,catalog)
            result=review.run()
            return {w['id'] for w in result['warnings']},{s['id'] for s in hints['suggestions']},result['ran']
        raw='<select aria-label="任务进度"><option>未发放</option></select>'
        bar='<nav role="tablist"><button role="tab" aria-selected="true">任务</button><button role="tab">素材</button></nav>'
        errors,hints,_=inspect(bar+raw)
        self.assertEqual(errors,{'U27','U28'})
        self.assertEqual(hints,{'effect-08','effect-18'})
        self.assertEqual(inspect(bar+raw)[2],[])
        items=[dict(label=t,value=i,content=t) for i,t in enumerate(('任务','素材'))]
        proper=tabs(items,label='切换页面',ident='views')
        field=select_control(['门店','全部门店'],label='门店')
        menu=dropdown('进度',items,ident='progress')
        self.assertEqual(inspect(proper+field+menu)[:2],(set(),set()))
        self.assertEqual(inspect(proper+field+menu,'.pds-select-chevron{inset-inline-end:0}')[2],['U28'])
        self.assertIn('pds-select-chevron',menu)
        self.assertEqual(inspect(menu.replace('aria-expanded="false"', ''))[0],{'U28'})
        self.assertEqual(inspect(re.sub(r'<svg.*?</svg>','',menu))[0],{'U28'})
        self.assertFalse(inspect(re.sub(r'<svg.*?</svg>','<svg aria-hidden="true"></svg>',menu))[0])
        for css_override in ('.pds-select-chevron{transition:none}',
                             '[aria-expanded=true]>.pds-select-chevron{transform:none}'):
            self.assertEqual(inspect(field+menu,css_override)[0],{'U28'})
        self.assertFalse(inspect(field,'@media(prefers-reduced-motion:reduce){.pds-select-chevron{transition:none}}')[0])
        preview='<div class="pds-anchor-preview">{}</div>'
        self.assertEqual(inspect(preview.format(menu))[0],{'U36'})
        self.assertFalse(inspect(preview.format('<div class="stage"></div><div class="pds-demo-controls">'+menu+'</div>'))[0])
        for wrong in (proper.replace('>任务</button>','><span data-pds-sweep>任务</span></button>'),
                      proper.replace('<i class="ind"','<i data-indicator></i><i class="ind"')):
            self.assertEqual(inspect(wrong)[:2],({'U27'},{'effect-18'}))
        exceptions='<select multiple></select><select size="3"></select><div role="tablist" aria-orientation="vertical"></div>'
        self.assertEqual(inspect(exceptions)[:2],(set(),set()))
        self.assertIn('effect-08',action_materials('表格行内进度下拉框'))
        self.assertIn('effect-08',action_materials('下拉栏箭头旋转'))
        self.assertNotIn('effect-08',action_materials('下拉刷新'))
        task='表格行内进度下拉框与标签页'
        dest=self.root/'下拉选择'
        brief=json.loads(command(ROOT,'brief',task))
        self.assertTrue({'U27','U28'}<=brief['cases'].keys())
        command(ROOT,'init',str(dest),'--id','review','--purpose',task)
        single=command(dest,'render','select','--props',json.dumps(dict(label='进度',name='status',selected=0,
            options=[dict(label='待发放',value=0),dict(label='已收回',value=1,disabled=True)])))
        self.assertIn('pds-select-chevron',single)
        self.assertIn('name="status"',single)
        self.assertIn('value="0" selected',single)
        self.assertIn('value="1" disabled',single)
        self.assertEqual(json.loads(command(dest,'describe','select'))['render'],'select')
        self.assertTrue({'effect-08','effect-18'}<=set(json.loads((dest/'design/project.json').read_text(encoding='utf-8'))['materials']))
        self.assertIn('anchored.js',(dest/'design/index.js').read_text(encoding='utf-8'))

    def test_motion_discovery(self):
        cli=run_path(str(ROOT/CLI))
        _,system,catalog,portable=cli['inventory']()
        dest=self.root/'新工程'
        init=json.loads(command(ROOT,'init',str(dest),'--id','studio','--purpose','会员管理后台','--materials','button,field'))
        self.assertTrue({'effect-01','effect-18','effect-53'} <= {m['id'] for m in init['motion']})
        local=json.loads((dest/'system/catalog.json').read_text(encoding='utf-8'))
        self.assertEqual([row['id'] for row in local['cases']],list(portable))
        self.assertLess((dest/'system/catalog.json').stat().st_size,64*1024)
        rows=json.loads(command(dest,'describe','--summary','table','field','checkbox','toast'))['materials']
        self.assertEqual([r['status'] for r in rows],['indexed','foundation','available','indexed'])
        self.assertEqual([r['selected'] for r in rows],[False,True,False,False])
        self.assertFalse((dest/'system/actions.js').exists())
        self.assertFalse((dest/'system/results.js').exists())
        self.assertTrue(json.loads(command(dest,'brief'))['materials'])
        brief=json.loads(command(dest,'brief','工单系统'))
        self.assertIn('并排',brief['pages']['工务']['layout'])
        self.assertNotIn('sample',brief['pages']['工务'])
        self.assertNotIn('U48',brief['cases'])
        self.assertFalse(brief['materials'][1]['selected'])
        self.assertNotIn('table',init['materials'])
        for query,expected in [('搜索后显示匹配的工单数量',False),('筛选结果数量变化',False),
                               ('统计数字滚动，筛选结果数量即时更新',True),
                               ('统计数字滚动和筛选结果数量即时更新',True),
                               ('营收数字滚动，搜索结果数量不要数字滚动',True),
                               ('营收数字与搜索结果数量都不要数字滚动',False),
                               ('显示营收数字和筛选数量，不要数字滚动',False),
                               ('已选条数即时更新，同时显示营收数字',True),
                               ('筛选结果数量变化，不需要数字滚动',False),
                               ('filtered ticket count and KPI counter',True)]:
            with self.subTest(count=query):
                result=json.loads(command(dest,'brief',query))
                self.assertIn('instant',result)
                self.assertIn('U38',result['cases'])
                self.assertNotIn('未匹配到材料',result['next'])
                self.assertEqual('数字滚动（41）只用于汇总统计' in result['instant'],expected)
                self.assertEqual(any(m['id']=='effect-41' for m in result['materials']),expected)
                hits=json.loads(command(dest,'search',query))['results']
                self.assertEqual(any(m['id']=='effect-41' for m in hits),expected)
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
        for key,html in portable_examples(catalog).items():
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
        for factory in (markup.checkbox,markup.switch):
            self.assertIn('value="0" checked',factory('开关',name='choice',value=0,checked=True))
            with self.assertRaises(ValueError):factory('开关',disabled='false')
        for factory in (markup.floating_field,markup.validation_field):
            html=factory('检索',input_type='search',value='资料',disabled=True,required=True)
            for attr in ('data-pds-search','data-search-clear','type="search"',' required disabled'):
                self.assertIn(attr,html)
        self.assertIn('value="0"',markup.text_input('金额',input_type='number',value=0))
        self.assertIn('value="0"',markup.slider('比例',value=0))
        self.assertIn('value="0" checked',markup.radio('等级',[{'label':'低','value':0},'高'],name='level',value=0))
        self.assertIn('&lt;/textarea&gt;',markup.textarea('描述',value='</textarea>'))
        self.assertIn('&lt;内容&gt;',markup.empty_state('<内容>'))
        for invalid in [lambda:markup.text_input('查找',input_type='search'),lambda:markup.textarea('备注',rows=0),
                        lambda:markup.radio('等级',['a','a'],name='level'),lambda:markup.slider('比例',step=0),
                        lambda:markup.progress('进度',101),lambda:markup.pagination([{'label':'1'}],current=1),
                        lambda:markup.breadcrumb([{'label':'站外','href':'//invalid.example'},{'label':'当前'}])]:
            with self.assertRaises(ValueError):invalid()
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
        def broken(*args,**kwargs):
            raise TypeError('internal detail')
        with patch.dict(main.__globals__,brief=broken),patch.object(sys,'argv',['pds','brief','导出']), \
                patch.object(sys,'stderr',new_callable=io.StringIO) as error,self.assertRaises(SystemExit):
            main()
        diagnostic=json.loads(error.getvalue())
        self.assertEqual(diagnostic['error'],'internal-error')
        self.assertIn('test_baseline.py:',diagnostic['message'])
        self.assertNotIn('internal detail',diagnostic['message'])

    def test_links(self):
        from preview import inject_checker
        template=b'<body><script>const template="</body>";</script>'
        self.assertEqual(inject_checker(template+b'</body></html>',b'check()'),
                         template+b'<script data-pds-inspect>check()</script></body></html>')
        tail=b'</BODY></html><!-- </body> -->'
        head=template+'\n中文'.encode()
        self.assertEqual(inject_checker(head+tail,b'x()'),head+b'<script data-pds-inspect>x()</script>'+tail)
        with self.assertRaisesRegex(ValueError,'缺少结束标签'):
            inject_checker(template,b'check()')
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

    def test_offline_delivery_entries(self):
        kit=isolated_kit(self.root,'Windows',self.root/'offline.zip')
        root=self.root/'成品 目录'
        root.mkdir()
        args=('check','--project',str(root))
        chosen=(*args,'--profile','offline','--entry','index.html')
        hint=json.loads(command(kit,*args,success=False))
        self.assertEqual(hint['error'],'invalid-input-or-dependency')
        self.assertIn('--profile offline --entry index.html',hint['message'])
        self.assertIn('index.html',command(kit,*chosen,success=False))
        self.assertFalse(list(root.iterdir()))
        page=root/'index.html'
        write(root,page,'<!doctype html><body><main><button>保存</button></main></body>')
        single=json.loads(command(ROOT,*chosen))
        self.assertEqual((single['target'],single['managed'],single['level']),('delivery',False,'static-only'))
        self.assertEqual(single['dependencies'],{'index.html':[]})
        self.assertEqual(single['staticCoverage'],{'index.html':{'controls':1}})
        self.assertNotIn('projectId',single)
        self.assertNotIn('portableMaterials',single)
        self.assertNotIn('PersonalDesign',single['remaining'])
        self.assertIn('实测',single['remaining'])
        self.assertFalse(single['warnings'])
        self.assertEqual(list(root.iterdir()),[page])
        for folder in ('design','sub','scripts'):
            (root/folder).mkdir()
        write(root,root/'design/index.css','@import "theme.css";')
        write(root,root/'design/theme.css','main{background:url(../cover.svg)}')
        write(root,root/'cover.svg','<svg></svg>')
        write(root,root/'scripts/data.js','fetch("./data.txt")')
        write(root,root/'other.html','<img src="missing.png">')
        html=('<link rel="stylesheet" href="design/index.css"><body><main><input type="search">'
              '<button>导出</button></main><script src="scripts/data.js"></script></body>')
        write(root,page,html)
        write(root,root/'data.txt','甲')
        write(root,root/'sub/detail.htm',html.replace('href="','href="../').replace('src="','src="../'))
        write(root,root/'sub/data.txt','乙')
        multi=(*chosen,'--entry','sub/detail.htm','--entry','index.html','--compact')
        def snapshot():
            return {p.relative_to(root):(p.stat().st_mtime_ns,p.read_bytes() if p.is_file() else None)
                    for p in root.rglob('*')}
        before=snapshot()
        report=json.loads(command(kit,*multi,script=OTHER))
        self.assertEqual(report,json.loads(command(ROOT,*multi,'--full')))
        self.assertEqual(before,snapshot())
        self.assertEqual(report['pages'],['index.html','sub/detail.htm'])
        common={'design/index.css','design/theme.css','cover.svg','scripts/data.js'}
        self.assertEqual(set(report['dependencies']['index.html']),common|{'data.txt'})
        self.assertEqual(set(report['dependencies']['sub/detail.htm']),common|{'sub/data.txt'})
        self.assertEqual({item['id'] for item in report['warnings']},{'U17','U34'})
        self.assertTrue(all('导出' in w['reason'] for w in report['warnings'] if w['id']=='U17'))
        self.assertEqual(report['manual'][0]['pages'],report['pages'])
        self.assertTrue(any('业务请求' in item for item in report['deferred']))
        self.assertFalse(any('status' in item for row in report['motion'] for item in row['suggestions']))
        (root/'sub/data.txt').unlink()
        self.assertIn('data.txt',command(kit,*multi,success=False))
        self.assertEqual(json.loads(command(kit,*chosen))['pages'],['index.html'])
        (root/'cover.svg').unlink()
        self.assertIn('cover.svg',command(kit,*chosen,success=False))

    def test_offline_delivery_rejections(self):
        root=self.root/'成品'
        root.mkdir()
        args=('check','--project',str(root))
        chosen=(*args,'--profile','offline','--entry','index.html')
        page=root/'index.html'
        write(root,page,'<main>目录</main>')
        write(self.root,self.root/'outside.html','<main>页</main>')
        write(root,root/'style.css','main{}')
        for options in (('--profile','offline'),('--entry','index.html'),('--profile','host','--entry','index.html')):
            command(ROOT,*args,*options,success=False)
        for entry in ('style.css','not-found.html','../outside.html',str(page),''):
            command(ROOT,*chosen,'--entry',entry,success=False)
        self.assertIn('invalid-profile',command(ROOT,*chosen,'--web-root','.',success=False))
        for html in ('','text','<img src="//cdn.invalid/asset">','<a href="https:'+'//example.invalid">说明</a>',
                     '<link rel="stylesheet" href="missing.css">','<script>import "./missing.js"</script>',
                     '<img src="../outside.html">','<label for="gone">名称</label>','<a href="#missing">位置</a>',
                     '<i id="x"></i><i id="x"></i>','<style>main{background:url(/image.png)}</style>'):
            write(root,page,html)
            with self.subTest(html=html):
                self.assertFalse(json.loads(command(ROOT,*chosen,success=False))['ok'])
        write(root,page,'<main>目录</main>')
        (root/'design').mkdir()
        for name in ('design/project.json','design/pds.lock.json'):
            write(root,root/name,'{')
            command(ROOT,*chosen,success=False)
            (root/name).unlink()
        (root/'system').mkdir()
        write(root,root/'system/pds_review.py','')
        write(root,root/'system/release.json','{}')
        self.assertIn('恢复原配置',command(ROOT,*chosen,success=False))

    def test_offline_project_entries(self):
        kit=isolated_kit(self.root,'Mac',self.root/'offline.zip')
        for mode in ('runtime','full'):
            app=self.root/mode
            command(kit,'init',str(app),'--mode',mode,'--id','items','--purpose','清单','--materials','button')
            if mode=='runtime':
                first=command(kit,'inline','--project',str(app))
                runner,args=kit,('check','--project',str(app))
            else:
                first=('<link rel="stylesheet" href="design/index.css"><body class="pds" data-pds-project="items">'
                       '<button>保存</button><script type="module" src="design/index.js"></script>')
                runner,args=app,('check',)
                shutil.rmtree(app/'design/preview')
                shutil.rmtree(kit)
            self.assertEqual(json.loads(command(runner,'inspect',*args[1:]))['mode'],mode)
            self.assertIn('保存',command(runner,'render','button',*args[1:],'--props','{"label":"保存"}'))
            (app/'pages').mkdir()
            sub=app/'pages/detail.html'
            write(app,app/'index.html',first)
            write(app,sub,'<link rel="stylesheet" href="../design/index.css"><body class="pds" data-pds-project="items">'
                  '<script type="module" src="../design/index.js"></script><img src="icon.svg">')
            write(app,app/'pages/icon.svg','<svg></svg>')
            write(app,app/'draft.html','<img src="absent.svg">')
            check=(*args,'--profile','offline')
            chosen=(*check,'--entry','index.html','--entry','pages/detail.html','--entry','index.html')
            def snapshot():
                return {f.relative_to(app):f.stat().st_mtime_ns for f in app.rglob('*')}
            prior=snapshot()
            report=json.loads(command(runner,*chosen))
            self.assertEqual((report['target'],report['managed'],report['projectMode']),('project',True,mode))
            self.assertEqual(report['pages'],['index.html','pages/detail.html'])
            self.assertEqual(report['pages'],report['businessPages'])
            self.assertIn('pages/icon.svg',report['dependencies']['pages/detail.html'])
            self.assertNotIn('pages/icon.svg',report['dependencies']['index.html'])
            if mode=='runtime':
                self.assertEqual(report['dependencies']['index.html'],[])
            else:
                self.assertIn('system/runtime.js',report['dependencies']['index.html'])
            self.assertEqual(prior,snapshot())
            self.assertIn('absent.svg',command(runner,*check,success=False))
            self.assertIn('invalid-profile',command(runner,*chosen,'--web-root','.',success=False))
            self.assertIn('invalid-profile',command(runner,*args,'--entry','index.html',success=False))
            bad_config='invalid-project' if mode=='full' else 'invalid-input-or-dependency'
            for key,bad,reason in [('pages/detail.html','<main>详情</main>','missing-project-entry'),
                                   ('design/index.js','changed','stale-project'),
                                   ('design/pds.lock.json','{}','pds.lock.json'),
                                   ('design/project.json','{',bad_config)]:
                path=app/key
                original=path.read_bytes()
                write(app,path,bad)
                with self.subTest(mode=mode,file=key):
                    self.assertIn(reason,command(runner,*chosen,success=False))
                path.write_bytes(original)
            (app/'pages/icon.svg').unlink()
            self.assertIn('icon.svg',command(runner,*chosen,success=False))
            write(app,app/'pages/icon.svg','<svg></svg>')
            lock=app/'design/pds.lock.json'
            manifest=json.loads(lock.read_bytes())
            manifest['files']['design/index.css']='0'*64
            write(app,lock,json.dumps(manifest))
            self.assertIn('stale-project',command(runner,*chosen,success=False))
            lock.unlink()
            if mode=='runtime':
                self.assertIn('恢复原清单',command(runner,*chosen,success=False))
            else:
                self.assertFalse(json.loads(command(runner,*chosen))['managed'])
                (app/'system/runtime.js').unlink()
                self.assertIn('runtime.js',command(runner,*check,'--entry','index.html',success=False))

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
        self.assertEqual(result['staticCoverage'],{'dist/app.html':{'roots':0,'controls':0}})
        self.assertEqual(result['status'],'review')
        self.assertIn('react-dom/client',str(result['deferred']))
        self.assertIn('/tickets',str(result['deferred']))
        self.assertIn('动态',str(result['deferred']))
        write(dest,out/'shell.html','<section class="pds" data-pds-project="app"></section>')
        write(dest,out/'static.html','''<button>宿主</button><section class="pds" data-pds-project="app">
            <input type="hidden"><button>分派</button><a href="#here" id="here">定位</a>
            <template><button>模板</button></template><span hidden><input></span>
            <div style="display:none"><select></select></div>
            <div class="pds" data-pds-project="other"><button>其他项目</button></div></section>
            <div class="pds" data-pds-project="app"><input type="search"></div>
            <style>.pds[data-pds-project="other"]{--pds-button-height:15px}</style>''')
        multi=(*args,'--entry','dist/app.html','--entry','dist/shell.html','--entry','dist/static.html')
        result=json.loads(command(dest,*multi))
        self.assertEqual(result['staticCoverage'],{'dist/app.html':dict(roots=0,controls=0),
            'dist/shell.html':dict(roots=1,controls=0),'dist/static.html':dict(roots=2,controls=3)})
        self.assertIn('项目根内未发现静态控件',str(result['deferred']))
        self.assertNotIn('U32',[w['id'] for w in result['warnings']])
        mixed='.pds[data-pds-project="other"],.pds[data-pds-project="app"]{--pds-button-height:15px}'
        write(dest,out/'shell.html','<style>'+mixed+'</style>')
        self.assertIn('U32',[w['id'] for w in json.loads(command(dest,*multi))['warnings']])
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

    def test_review_changes(self):
        from contextlib import redirect_stdout
        from io import StringIO
        import os
        import review_changes as review
        def report(*args):
            with patch.object(sys,'argv',['review_changes.py',*args]), redirect_stdout(StringIO()) as out:
                review.main()
                return out.getvalue()
        with patch.object(review,'ROOT',self.root):
            git=review.git
            git('init','-q')
            def commit():
                git('add','.')
                git('-c','user.name=Codex','-c','user.email=codex@users.noreply.github.com','commit','-qm','fixture')
            shutil.copy(ROOT/'.gitignore',self.root)
            commit()
            base=git('rev-parse','HEAD').strip()
            write(self.root,self.root/'README.md','committed\n')
            commit()
            write(self.root,self.root/'README.md','local edit\n')
            write(self.root,self.root/'新 模块.py','untracked body')
            for name in ('tmp/a','output/b','归档/c','.env'):
                (self.root/name).parent.mkdir(exist_ok=True)
                write(self.root,self.root/name,'ignored')
            index=self.root/'.git/index'
            before=index.read_bytes()
            for flags in ((),('--patch',)):
                local=report('HEAD',*flags)
                self.assertIn('README.md',local)
                self.assertIn('未跟踪',local)
                self.assertIn('`新 模块.py`',local)
                self.assertEqual('local edit' in local, bool(flags))
                for text in ('untracked body','tmp/a','output/b','归档/c','.env',str(self.root)):
                    self.assertNotIn(text,local)
            log,out=self.root/'summary',self.root/'output.txt'
            with patch.dict(os.environ,BASE=base,GITHUB_EVENT_NAME='pull_request',
                            GITHUB_STEP_SUMMARY=str(log),GITHUB_OUTPUT=str(out)):
                ci=report('--ci','--patch')
            self.assertTrue(ci.endswith(log.read_text(encoding='utf-8')))
            self.assertIn('committed',ci)
            self.assertNotIn('local edit',ci)
            self.assertNotIn('新 模块',ci)
            self.assertEqual(out.read_text().strip(),'full=false')
            self.assertEqual(index.read_bytes(),before)
            self.assertEqual(review.committed(base,'README.md'),b'')
            run=subprocess.run
            def unreadable(args,**kwargs):
                if args[:2]==['git','show']:
                    return subprocess.CompletedProcess(args,128,b'',b'read failed')
                return run(args,**kwargs)
            with patch.object(subprocess,'run',unreadable), self.assertRaises(subprocess.CalledProcessError):
                review.committed('HEAD','README.md')

    def test_documents(self):
        from check_docs import embedded_sample, shorthand_lines
        from batch_trial import write_trials
        from review_changes import business, explanations_only
        self.assertTrue(explanations_only('base',['README.en.md','工具/维护.md']))
        for files in [[],['AGENTS.md'],['个人设计系统/source/toast.js'],['README.md','个人设计系统/project.py']]:
            self.assertFalse(explanations_only('base',files))
        self.assertFalse(explanations_only(None,['README.md']))
        self.assertFalse(local_trials() & source_files(inventory()))
        self.assertFalse(any('试样' in p.parts or '工具' in p.parts for p in inventory()))
        with patch('check_docs.ROOT',self.root):
            self.assertEqual(local_trials(),set())
            folder=self.root/'output/试样'
            trials=write_trials(folder)
            self.assertEqual(local_trials(),set(trials))
            self.assertEqual({p.name for p in trials},{'合同审批.html','设备台账.html','长文校对.html','播出编排.html'})
            for name in ('合同审批','设备台账'):
                self.assertIn('data-fail-once',(folder/(name+'.html')).read_text(encoding='utf-8'))
        system=json.loads((SYSTEM/'dist/system.json').read_text(encoding='utf-8'))
        portable=json.loads((SYSTEM/'dist/portable.json').read_text(encoding='utf-8'))
        page=(ROOT/'整页样板/05_数据分析与可视化/index.html').read_text(encoding='utf-8')
        custom=page.replace('<title>','<title>自定义')
        content,sections=business(page)
        self.assertNotIn('/* pds:js ',content)
        self.assertEqual(set(sections),{'版本','css','js'})
        self.assertNotEqual(business(custom)[0],content)
        self.assertEqual(business(custom)[1],sections)
        self.assertNotEqual(business(page.replace('"materials": [','"materials": ["extra", ',1))[0],content)
        version=system['version']
        updated=page.replace('personal-frontend-'+version,'personal-frontend-next')
        for key in ('version','release'):
            updated=updated.replace(f'"{key}": "{version}"',f'"{key}": "next"')
        self.assertEqual(business(updated)[0],content)
        with self.assertRaisesRegex(ValueError,'手工改动'):
            business(page.replace('/* /pds:js */','custom();\n/* /pds:js */'))
        self.assertEqual(embedded_sample(custom,system,portable),custom)
        with self.assertRaisesRegex(ValueError,'手工改动'):
            embedded_sample(page.replace('/* /pds:js */','custom();\n/* /pds:js */'),system,portable)
        self.assertEqual(embedded_sample(page,{**system,'version':'1.0.0-next'},portable),page)
        readme=ROOT/'README.md'
        limit=LIMITS['README.md']*1024
        threshold=(limit*9+9)//10
        self.assertFalse(budgets({readme},overrides={readme:'a'*(threshold-1)})['nearLimit'])
        sample='## 内容\n'+('完整的句子用于测试重复内容，工具只给出位置并保留原文。\n'*2)
        text=sample+'a'*(threshold-len(sample.encode()))
        result=budgets({readme},overrides={readme:text})
        self.assertIn('查词表',result['审读要求'])
        self.assertEqual(shorthand_lines('同层切换用 18。\n41 仅用于汇总。\n只复测 `ran` 和受影响处。'),[1,2,3])
        self.assertEqual(shorthand_lines('用62切换。\n按 `U28` 处理。\n核对 G03。'),[1,2,3])
        self.assertFalse(shorthand_lines('采用 17 项动效。使用标签页（18），标题 18px。用 render select 保留值。复测 `ran` 列出的案例。'))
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
        self.assertIn('个人设计系统/materials/catalog.json',review_targets({SYSTEM/'pds_markup.py':1}))
        self.assertNotIn('个人设计系统/materials/catalog.json',
                         review_targets({SYSTEM/'pds_markup.py':1,SYSTEM/'materials/catalog.json':0}))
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
        runtime=(SYSTEM/'source/check-geometry.js').read_text(encoding='utf-8')
        self.assertTrue(geometry_source(runtime))
        self.assertEqual(geometry_source(runtime),geometry_source(runtime.replace('\n  ','\n    ')))
        self.assertFalse(geometry_source(runtime.replace('check-geometry:end','removed')))
        for rules,alerts in [
            ('body.pds{min-width:900px} .pds[data-pds-project]{min-inline-size:900px}',set()),
            ('@media(min-width:1650px){body.pds{--row-h:65px;--font:15px}}',{'U47'}),
            ('@media(min-width:1650px){body.pds[data-density=compact]{--row-h:44px;--font:13px}}',set()),
            ('@media(max-width:1179px){#inspector{position:absolute}}',{'U48'}),
            ('@container lab (max-width:960px){#inspector{grid-row:3;width:340px}}',set())]:
            review=Review(self.root,{})
            check_css(review,self.root/'catalog.css',[rules])
            self.assertEqual({w['id'] for w in review.run()['warnings']},alerts)
        (self.root/'design').mkdir()
        gestures_to_review={code:dict(check='复测手势') for code in ('U04','U11','U46')}
        for rename in [False,True]:
            entry=(SYSTEM/'design/index.js').read_text(encoding='utf-8')
            gestures=(SYSTEM/'dist/list-gestures.js').read_text(encoding='utf-8')
            anchored=(SYSTEM/'dist/anchored.js').read_text(encoding='utf-8')
            if rename:
                entry=entry.replace('owns','belongsToProject')
                gestures=re.sub(r'\bdrag\b','currentDrag',gestures)
                anchored=re.sub(r'\bholding\b','pressed',anchored)
            write(self.root,self.root/'design/index.js',entry)
            write(self.root,self.root/'list-gestures.js',gestures)
            write(self.root,self.root/'anchored.js',anchored)
            review=Review(self.root,gestures_to_review)
            shared(review,self.root,{})
            report=review.run()
            self.assertFalse(report['warnings'])
            self.assertLessEqual(gestures_to_review.keys(),set(report['ran']))
            self.assertEqual({m['id'] for m in report['manual']},gestures_to_review.keys())
            self.assertEqual(review.run()['ran'],[])
        nested='.pds-toast-progress{height:3px; &::before{background:red} @media (width>600px){transform-origin:left}}'
        for origin,expected in [('left',False),('right',True)]:
            write(self.root,self.root/'toast.css',nested.replace('left',origin))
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
        from pds_review import geometry_cases,split_selectors
        body=geometry_source((SYSTEM/'source/check-geometry.js').read_text())
        self.assertIn('U51',geometry_cases(body))
        self.assertTrue(set(geometry_cases(body))<=set(geometry_cases(body.replace('pds:group','old'))))
        for selector in ['.a:is(.b,.c),.d','[data-name="a,b"],.tab:has(input,button)', '.a,/* , */.b']:
            syntax=('@supports (display:grid){@media (width>400px){'+selector+
                    '{content:"x,};/* literal */"; color:red}}}'+
                    '@keyframes pulse{from{opacity:0}to{opacity:1}}')
            for data,scoped_rule in [(syntax,False),(scope_css(syntax),True)]:
                (head,props,groups),=css_rules(data)
                self.assertEqual(groups,('@supports (display:grid)','@media (width>400px)'))
                self.assertEqual(props,{'content':'"x,};/* literal */"','color':'red'})
                selectors=split_selectors(head)
                self.assertEqual(len(selectors),2)
                for item in selectors:
                    self.assertEqual('data-pds-project' in item,scoped_rule)
        scoped=scope_css(sample)
        gate='html:not([data-pds-focus=pointer],[data-pds-focus=quiet])'
        self.assertIn(gate+' :where(.pds[data-pds-project]',scope_css(gate+' .pds .pds-input:focus{outline:auto}'))
        self.assertIn(':where(.pds[data-pds-project],.pds[data-pds-project] *).pds{--pds-corner-factor:1.3865}',scoped)
        self.assertIn(':where(.pds[data-pds-project],.pds[data-pds-project] *).pds :where(p)',scoped)
        self.assertIn('@keyframes pds-spin{from{opacity:0}to{opacity:1}}',scoped)
        for path in sorted((SYSTEM/'dist').glob('*.css')):
            if path.name in ('tokens.css','effects.css'):
                continue
            css = path.read_text(encoding='utf-8')
            if path.name!='foundation-preview.css':
                self.assertNotRegex(css,r'\.pds-(demo|studio|catalog|reference|anchor-preview|material-reference|layout-sample)\b',path.name)
            for sel,_,_ in css_rules(css):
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
