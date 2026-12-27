"""Order, clock and clipboard preview all describe the same live programme."""
import pds_markup as ui

MATERIALS = ['button', 'effect-55', 'effect-60']
SHOWS = [('news', '清晨简讯', 105, 95), ('street', '街角来信', 305, 52),
         ('books', '书店一刻', 222, 76), ('next', '下期预告', 58, 32)]


def content(_):
    rows = []
    for key,title,seconds,tone in SHOWS:
        duration = f'{seconds//60:02}:{seconds%60:02}'
        body = f'''<i class="grip" aria-hidden="true"></i><span class="position"></span>
<strong>{title}</strong><span class="start"><small>起播</small><time></time></span>
<span class="duration" data-seconds="{seconds}" data-tone="{tone}"><small>时长</small><time>{duration}</time></span>'''
        rows.append(dict(value=key, label=title, content=body))
    queue = ui.reorder_list(rows, label='节目顺序', ident='queue', trusted_html=True)
    copy = ui.copy_button('', ident='copy', label='复制顺序', success_label='已复制',
                          error_label='复制失败，可重试或选取预览文字。')
    return f'''<main>
<header><strong class="station"><svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
<path d="M2 25H30M5 20a11 11 0 0 1 22 0M10 20a6 6 0 0 1 12 0" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
<circle cx="16" cy="19" r="2" fill="currentColor"/></svg>回声电台</strong><div data-pds-theme-picker></div></header>
<h1>周六晨间<span>播出单</span></h1>
<div class="desk">
<section class="schedule"><div class="lead"><h2>节目顺序</h2><span>拖动节目，或按 Alt + ↑ / ↓ 调整</span></div>
{queue}
<p id="feedback" role="status"></p></section>
<section class="clock" aria-label="播出时间">
<h2>播出时钟</h2>
<div class="dial"><svg viewBox="0 0 100 100" aria-hidden="true"></svg>
<div>总时长<strong id="total"></strong></div></div>
<div class="span"><span>开播<time id="start">08:00:00</time></span><span>收播<time id="end"></time></span></div>
</section>
<footer><div class="preview"><span>复制预览</span><p id="preview"></p></div>
<button id="undo" type="button" class="pds-button" disabled>撤销</button>{copy}</footer>
</div></main>'''


CSS = '''
body{margin:0;--title:"Songti SC","Noto Serif CJK SC",SimSun,serif}
main{max-width:1160px;margin:auto;padding:clamp(20px,3vw,42px)}
header,.station,.lead,.span{display:flex;align-items:center;justify-content:space-between;gap:12px}
.station{font-size:17px;letter-spacing:.06em;gap:10px}
.station svg,h1 span{color:var(--pds-accent)}
h1{font:600 clamp(38px,5vw,64px)/1.35 var(--title);margin:clamp(14px,4vh,42px) 0 24px}
h2{font:600 22px/1.5 var(--title);margin:0}
p{margin:0}
.desk{--gap:clamp(18px,2.5vw,32px);display:grid;grid-template-columns:minmax(0,1fr) 30%;
  border:1px solid var(--pds-line);background:var(--pds-paper);overflow:hidden;
  border-radius:var(--pds-corner-surface);corner-shape:var(--pds-corner-profile)}
.schedule,.clock,footer{padding:var(--gap);min-width:0}
.lead span,.position,small,.clock .span,.dial div,.preview span,#feedback{color:var(--pds-muted)}
#queue{margin:14px -6px 0;padding:6px;gap:10px}
#queue .pds-reorder-item{gap:16px;min-height:74px;padding-inline:18px}
#queue .pds-reorder-item:not([data-dragging]):is(:hover,:focus){background:var(--pds-checked)}
#queue .pds-reorder-item[data-dragging] :is(small,.position){color:inherit}
.grip{width:12px;height:18px;background:radial-gradient(circle,currentColor 1.2px,transparent 1.45px) 0 0/6px 6px;opacity:.6}
.position,time,#total{font-family:var(--pds-mono);font-variant-numeric:tabular-nums}
.position{display:inline-flex;gap:7px;align-items:center}
.position::before{content:"";width:7px;height:7px;flex:none;border-radius:50%;background:var(--tone)}
#queue strong{font:600 20px/1.5 var(--title);margin-right:auto}
small{display:block;font-size:13px;margin-bottom:2px}
time{display:block;font-size:16px}
.duration{padding-left:16px;border-left:1px solid var(--pds-line)}
#feedback{margin:8px 0 -8px;min-height:1.6em}
.clock{background:color-mix(in srgb,var(--pds-paper) 50%,var(--pds-checked));border-left:1px solid var(--pds-line);display:flex;flex-direction:column}
.dial{position:relative;width:min(100%,246px);margin:auto;display:grid;place-items:center;aspect-ratio:1}
.dial::before{content:"";position:absolute;inset:0;border-radius:50%;opacity:.45;
  background:repeating-conic-gradient(var(--pds-muted) 0deg .55deg,transparent .6deg 6deg);
  mask:radial-gradient(circle closest-side,transparent 95%,black 96%)}
.dial svg{width:100%;height:100%;transform:rotate(-90deg)}
.dial div{position:absolute;text-align:center}
#total{display:block;font-size:clamp(28px,3vw,40px);color:var(--pds-ink);font-weight:500}
.span time{margin-top:4px;color:var(--pds-ink)}
footer{grid-column:1/-1;border-top:1px solid var(--pds-line);padding-block:16px;
  display:grid;grid-template-columns:1fr auto auto;align-items:center;column-gap:12px;line-height:1.45}
.preview{display:contents}
.preview span,#copy [data-feedback-status]{grid-area:1/1;margin:0;font-size:13px;line-height:20px}
footer:has([data-feedback-status]:not([hidden])) .preview span{display:none}
#copy [data-feedback-status]{color:var(--pds-danger)}
#preview{grid-area:2/1;user-select:all}
#undo,#copy button{grid-row:1/3}
@media(max-width:920px){
  .desk{display:block}.clock{flex-direction:row;align-items:center;gap:10px;border:0;padding-block:12px}
  .clock h2,.dial svg,.dial::before{display:none}
  .dial{display:block;width:auto;margin:0 auto 0 0;aspect-ratio:auto}
  .dial div{position:static}
  #total,.span time{display:inline;font-size:16px;margin:0 0 0 8px}
  #queue .pds-reorder-item{min-height:66px}
}
@media(max-height:825px){
  main{padding-block:16px}h1{font-size:clamp(42px,7vh,54px);margin:10px 0 16px}
  .desk{--gap:clamp(16px,calc(8vh - 32px),32px)}#queue{gap:8px;margin-top:6px}
  #queue .pds-reorder-item{min-height:clamp(56px,calc(10vh - 2px),74px)}
  .dial{max-width:204px}footer{padding-block:10px}
}
@media(max-height:600px),(max-width:920px) and (max-height:670px){
  main{padding:5px 18px}header{float:right}h1{font-size:28px;line-height:42px;margin:0 0 5px}
  .station{display:none}.desk{--gap:14px;clear:both}.schedule{padding-block:4px}
  .lead h2{font-size:18px}#queue{margin-top:0;max-height:max(114px,calc(100dvh - 201px));overflow:auto;gap:5px;padding-block:4px}
  #queue .pds-reorder-item{min-height:44px;gap:12px}
  #queue time,small{display:inline}small{margin-right:6px}
  #queue strong{font-size:17px}#feedback{margin:0;line-height:20px;min-height:20px}
  .clock{padding-block:5px;line-height:1.4}.dial{max-width:150px}
  footer{padding-block:6px}
}
'''
