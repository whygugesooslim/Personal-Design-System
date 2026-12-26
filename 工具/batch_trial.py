#!/usr/bin/env python3
"""Build two offline business trials from the real, selected runtime. Never published."""
import argparse
from html import escape
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
SYSTEM=ROOT/'个人设计系统'
sys.path.insert(0,str(SYSTEM))
import pds_markup as ui
from pds_local import inside, write
from project import load_json, project_entries

# The same mechanics serve two different records, dates, eligibility rules and outcomes.
EXAMPLES={
    'approval': ('合同审批','送审部门','送审日','批准所选','待审批','已批准',[
        ('HT-062','展厅照明维护','工程',2),('HT-081','入口标识制作','策展',5),
        ('HT-087','展架运输','后勤',5),('HT-090','四层空调保养','工程',8),('HT-091','讲座手册印制','策展',9)]),
    'ledger': ('设备台账','设备类别','计划盘点日','确认盘点','待盘点','已盘点',[
        ('ZC-104','激光测距仪','测量',3),('ZC-205','无线麦克风','音频',6),
        ('ZC-207','会议投影仪','影像',6),('ZC-208','照度计','测量',11),('ZC-209','数字录音机','音频',12)])
}

CSS='''
body{margin:0}main{max-width:1040px;margin:0 auto;padding:clamp(18px,4vw,64px)}
header,form,fieldset,footer{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header,footer{justify-content:space-between}h1{font-size:26px;line-height:1.4;margin:0}
p,legend{color:var(--pds-muted)}form{align-items:flex-end;margin-top:28px}
fieldset{border:none;padding:0;margin:0 auto 0 0;column-gap:16px}
legend{margin-bottom:8px;padding:0}form .pds-label{width:163px}
footer{padding:18px 0}th,td{text-align:left}td:nth-child(2){font-variant-numeric:tabular-nums}
tr[data-failed] td:last-child{color:var(--pds-danger)}
.pds-table :is(td,th):first-child{width:44px;padding-inline:12px}
.pds-table .pds-checkbox span{position:absolute;clip-path:inset(50%);width:1px;overflow:hidden}
#summary{margin-right:auto}#result{outline-offset:5px}
@media(max-width:840px){fieldset{flex-basis:100%}.pds-table :is(th,td){padding-inline:7px}}
'''

def render(key):
    title,category,date,submit,waiting,done,records=EXAMPLES[key]
    version=load_json(SYSTEM/'dist/release.json')['version']
    config=dict(schemaVersion=1,id=key,baseline=dict(version=version,mode='runtime'),
                materials=['page-layouts','button','field','table','effect-53','effect-59'])
    entry=project_entries(SYSTEM/'design/project.json',candidate=config)
    actions=(ROOT/'工具/batch-trial.js').read_text(encoding='utf-8')
    groups=''.join(ui.checkbox(g,name='group',value=g,checked=True) for g in dict.fromkeys(row[2] for row in records))
    dates=''.join(ui.text_input(label,input_type='date',ident=name,name=name,required=True,value=value)
                  for label,name,value in [('开始日期','start','2026-12-01'),('结束日期','end','2026-12-31')])
    rows=[]
    for i,(ident,name,group,day) in enumerate(records):
        # A pre-completed row and a deterministic first-attempt failure make retry scope observable.
        attrs='data-complete' if i==0 else 'data-fail-once' if i==1 else ''
        box=ui.checkbox('选择 '+ident,disabled=i==0)
        rows.append(f'<tr data-id="{ident}" data-group="{group}" data-attempts="0" {attrs}><td>{box}</td>'
                    f'<td>{ident}</td><td>{escape(name)}</td><td>{group}</td><td><time>2026-12-{day:02}</time></td>'
                    f'<td>{done if i==0 else waiting}</td></tr>')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · 本地试样</title><link rel="icon" href="data:,">
<style>{entry['css']}{CSS}</style></head>
<body class="pds" data-pds-project="{key}"><main data-done="{done}">
<header><h1>{title}</h1><div data-pds-theme-picker></div></header>
<p>本地试样，使用虚构记录。{records[1][0]} 首次提交会失败，可单独重试。</p>
<form novalidate><fieldset><legend>{category} · 可多选</legend>{groups}</fieldset>{dates}
<button type="reset" class="pds-button">重置筛选</button></form>
<p id="error" class="pds-field-error" role="alert"></p>
<div class="pds-table-wrap"><table class="pds-table" data-pds-table aria-label="{title}">
<thead><tr><th>{ui.checkbox('全选当前结果')}</th><th>编号</th><th>名称</th><th>{category}</th><th>{date}</th><th>状态</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<footer><span id="summary" role="status"></span>
{ui.loading_button('重试失败项',ident='retry',success_label='已重试')}
{ui.loading_button(submit,ident='apply',success_label='已处理')}</footer>
<p id="result" role="status" tabindex="-1"></p></main>
<script type="module">{entry['js']}
{actions}</script></body></html>
'''

def write_trials(folder):
    folder=inside(ROOT,folder)
    pages={folder/(example[0]+'.html'):render(key) for key,example in EXAMPLES.items()}
    folder.mkdir(parents=True,exist_ok=True)
    for target,html in pages.items():
        write(ROOT,target,html)
    return list(pages)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stdout',choices=EXAMPLES)
    args=parser.parse_args()
    if args.stdout:
        print(render(args.stdout))
    else:
        for target in write_trials(ROOT/'output/试样'):
            print(target)
