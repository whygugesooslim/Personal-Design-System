"""Two small data sets share the same selection and recovery flow."""
from html import escape
import pds_markup as ui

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
header span{margin-right:auto;color:var(--pds-muted)}h1{font-size:26px;line-height:1.4;margin:0}
p{margin:0}legend{color:var(--pds-muted)}form{align-items:flex-end;margin:26px 0 18px}
fieldset{border:none;padding:0;margin:0 auto 0 0;column-gap:16px}
legend{margin-bottom:8px;padding:0}form .pds-label{width:163px}
footer{padding:16px 0;scroll-margin-block:6px}footer>div:first-child{flex:1 1 240px}
.pds-table :is(th,td){padding-block:4px;font-variant-numeric:tabular-nums}
td:nth-child(2){font-family:var(--pds-mono)}tr[data-failed] td:last-child{color:var(--pds-danger)}
.pds-table :is(td,th):first-child{width:44px;padding-inline:12px}
.pds-table .pds-checkbox span{position:absolute;clip-path:inset(50%);width:1px;overflow:hidden}
#empty{text-align:center;padding:24px}#error:not(:empty){margin-bottom:14px}
#result{outline-offset:4px;color:var(--pds-muted)}#result:not(:empty){margin-top:4px}
@media(max-width:920px){
  fieldset{flex-basis:100%}legend{float:left;margin:0 6px 0 0}
  form .pds-label{display:flex;width:auto;align-items:center}form .pds-input{width:151px}
  .pds-table :is(th,td){padding-inline:7px}
}
@media(max-height:540px){
  main{display:flex;flex-direction:column;max-height:100dvh;padding-block:6px}
  header,form,footer,#error{flex:none}
  form{margin:4px 0 8px;row-gap:4px}
  #error:empty{display:none}
  .pds-table-wrap{min-height:96px}
  .pds-table :is(th,td){padding-block:0}
  .pds-table .pds-checkbox{display:flex}
  footer{padding:6px 0 0}
  #result:not(:empty){margin-top:0}
}
'''

MATERIALS = ['page-layouts','button','field','table','effect-53','effect-59']


def content(key):
    title,category,date,submit,waiting,done,records=EXAMPLES[key]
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
                    f'<td data-status>{done if i==0 else waiting}</td></tr>')
    reason='签章超时' if key=='approval' else '同步超时'
    return f'''<main data-done="{done}" data-failure="{reason}">
<header><h1>{title}</h1><span>模拟数据 · {records[1][0]} 首次提交会失败</span><div data-pds-theme-picker></div></header>
<form novalidate><fieldset><legend>{category} · 可多选</legend>{groups}</fieldset>{dates}
<button type="reset" class="pds-button">重置筛选</button></form>
<p id="error" class="pds-field-error" role="alert"></p>
<div class="pds-table-wrap"><table class="pds-table" data-pds-table aria-label="{title}">
<thead><tr><th>{ui.checkbox('全选当前结果')}</th><th>编号</th><th>名称</th><th>{category}</th><th>{date}</th><th>状态</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table><p id="empty" hidden>没有符合条件的记录，可调整或重置筛选。</p></div>
<footer><div><span id="summary" role="status"></span><p id="result" role="status" tabindex="-1"></p></div>
{ui.loading_button('重试失败项',ident='retry',success_label='已重试')}
{ui.loading_button(submit,ident='apply',success_label=done)}</footer></main>'''
