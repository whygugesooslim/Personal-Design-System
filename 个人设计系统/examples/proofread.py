"""A single correction inside an independently scrolling manuscript."""
import pds_markup as ui

MATERIALS = ['button', 'field', 'effect-02', 'effect-45', 'effect-47']

CSS = '''
body{margin:0;--book:"Songti SC","Noto Serif CJK SC",SimSun,serif}
main{height:100dvh;display:grid;grid-template-rows:auto minmax(0,1fr)}
header,nav{display:flex;align-items:center}
header{padding:12px clamp(18px,5vw,86px);gap:24px;background:var(--pds-paper)}
header strong{font:600 19px var(--book);letter-spacing:.08em}
nav{margin:auto;gap:clamp(16px,3vw,44px)}
nav a{display:flex;align-items:center;gap:6px;min-height:42px;text-decoration:none}
nav small{font-size:13px;color:var(--pds-accent)}
nav a[aria-current]{color:var(--pds-accent);font-weight:600}
#percent{min-width:4ch;text-align:right;font:15px var(--pds-mono);color:var(--pds-muted)}
#reading{height:100%;background:var(--pds-paper)}
#reading .pds-progress-content{padding:0 32px}
#reading .pds-progress-viewport:focus-visible{box-shadow:var(--pds-focus-inset)}
article{max-width:var(--pds-measure);margin:auto;padding:clamp(22px,5vh,68px) 0 4em;font:18px/2 var(--book)}
h1,h2{margin:0;line-height:1.45}
h1{font-size:clamp(32px,4vw,46px);letter-spacing:.05em}
h2{font-size:24px;display:flex;gap:16px;align-items:center}
h2::after{content:"";height:1px;flex:auto;background:var(--pds-line)}
h2 span{font:14px var(--pds-mono);color:var(--pds-accent)}
article>section{margin-top:1.7em;scroll-margin-top:24px}
article p,.passage{margin:1em 0 0;text-wrap:pretty}
.note{font:14px/1.6 var(--pds-font);color:var(--pds-muted);margin-top:12px}
#rename,#rename .pds-overlay-viewport{display:inline}
#rename>[data-overlay-trigger]{vertical-align:baseline;--pds-button-pad-x:6px;color:var(--pds-accent);
  font:inherit;font-weight:600;max-width:100%;--pds-button-fill:var(--pds-checked)}
#rename .pds-overlay-layer{font-family:var(--pds-font);--pds-overlay-dialog-width:340px}
#rename .pds-overlay-content p{margin:0 0 12px}
@media(max-height:540px){
  header{padding-block:6px}article{padding-top:16px}article>section{margin-top:16px}
  article p,.passage{margin-top:12px}
}
'''


def content(_):
    name = '叶青'
    field = ui.text_input('姓名', ident='person', value=name, required=True)
    dialog = ui.dialog('校正人名', '<p>请核对签名。排字房的名册上写的是“叶晴”。</p>'+field,
                       trusted_html=True, trigger=name, confirm_label='保存', ident='rename')
    article = f'''<article>
<h1>排字房的午后</h1>
<section id="sort"><h2><span>01</span>拣字</h2>
<p>我跟父亲到印刷厂取校样那天，恰逢厂里搬家。院子里摆了十几张长凳，凳上铺着拆下来的窗玻璃。看门的老周递给我们两把蒲扇，说楼上热，走到楼梯口就知道了。</p>
<p>排字房的窗开在屋顶上。光照到半人高的字架上，沿着一排排斜放的木盘往下走。每只盘子里又分出许多小格，铅字紧挨着站在里面，朝上露出一个反写的字。</p>
<p>有个姑娘左手托着字夹，右手在木盘里走得飞快。我问她怎么找得这么准。她把手停下来，叫我闭着眼睛从衣兜里掏一枚硬币。我一下就摸到了。</p></section>
<section id="ink"><h2><span>02</span>上墨</h2>
<p>靠窗的桌上搁着一块石板。有人拿小铲从铁罐里挑出指甲盖大的一点黑墨，在石板上刮了两下，拿起胶辊，来来回回地滚。起初声音发黏，后来就只剩下均匀的沙沙声。</p>
<p>父亲把蒲扇插在椅背上，俯身看那块刚排好的版。我也凑过去，认出自己的姓。那是本县头一本桥梁志，父亲量过其中三座桥，在书末占了半行。</p>
<p>辊子从版上走过一趟，先前灰暗的字面一下子亮起来。白纸盖上去，压实，揭开。纸边留了一道黑指印，老周说别碰，还得晾一会儿。</p></section>
<section id="proof"><h2><span>03</span>对样</h2>
<p class="note" id="note" role="status">名册里写的是“叶晴”。点正文中的姓名核对。</p>
<div class="passage" role="paragraph">拿红铅笔的是{dialog}师傅。她从最后一页往前读，遇到人名，便从手边的牛皮纸袋里抽出一张登记表，压在字旁逐笔对照。</div>
<p>她在一座桥的名字下画了道短线。父亲说乡里人一直这么叫，她把一张旧照片翻到背面，铅笔字已经很淡，末尾还看得出一个“埠”字。两个人商量了一阵，决定在括号里把旧名也留下。</p>
<p>下楼时天已转阴。老周收了长凳，把玻璃一块一块竖到墙根。父亲卷好校样递给我，我握住没有字的那一头，一路举着，怕蹭花那半行小字。</p></section>
</article>'''
    reader = ui.scroll_progress(article, trusted_html=True, label='排字房的午后', ident='reading')
    return f'''<main><header><strong>铅印手记</strong>
<nav aria-label="篇内目录"><a href="#sort"><span data-pds-sweep>拣字</span></a>
<a href="#ink"><span data-pds-sweep>上墨</span></a><a href="#proof"><span data-pds-sweep>对样</span><small>待校</small></a></nav>
<span id="percent" aria-hidden="true">0%</span><div data-pds-theme-picker></div></header>{reader}</main>'''
