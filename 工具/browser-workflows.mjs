// Browser-level contracts shared by the local Chromium and Playwright drivers.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createServer } from 'node:http';

// CSS content areas at 100% browser zoom. DPR affects rasterization only.
export const views = JSON.parse(fs.readFileSync(new URL('./viewports.json',import.meta.url),'utf8'));
// A half-width window on a 1080p monitor still fits the gallery next to its inspector.
export const hdSplit = {...views.hd,label:'1080p 分屏',width:views.hd.width/2};
export const desktops = Object.values(views).filter(view=>view!==views.split);

// Only reveal controls before an ordinary action. Check returned focus without scrolling it into place.
export function visible(selector) {
  const el=document.querySelector(selector),r=el?.getBoundingClientRect();
  return !!r && r.top>=0 && r.bottom<=innerHeight && r.left>=0 && r.right<=innerWidth &&
    el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
}

export async function reach({evaluate,until},selector) {
  if (await evaluate(visible,selector)) return;
  await evaluate(s=>document.querySelector(s).scrollIntoView({block:'center',inline:'nearest',behavior:'instant'}),selector);
  await until(()=>evaluate(visible,selector),'滚动后能操作 '+selector);
}

export function serveFiles(files) {
  // Expose the library's checker only on this temporary test server.
  const inspector = {type:'text/javascript',data:fs.readFileSync('个人设计系统/dist/check-geometry.js')};
  return createServer((req, res) => {
    const name = req.url.split('?')[0];
    const item = name === '/inspector.js' ? inspector : files.get(name);
    if (!item) return res.writeHead(404).end();
    res.writeHead(200, { 'Content-Type': item.type + ';charset=utf-8', 'Cache-Control':'no-store' });
    res.end(item.data);
  });
}

export async function measureColumns(name) {
  const app=await import('/'+name+'/design/index.js');
  app.mount(document);
  const api=app.PersonalDesign;
  (await import('/inspector.js')).installGeometry(api);
  const box=document.querySelector('.pds-columns'), main=box.querySelector('main');
  const rows=[];
  // Embed the same component in a full, two-thirds, half and one-third pane, then expand again.
  const available=document.documentElement.clientWidth;
  for (const fraction of [1,2/3,1/2,1/3,1]) {
    const width=Math.round(available*fraction);
    box.style.width=width+'px';
    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
    const handles=[...box.querySelectorAll('.pds-splitter')].filter(el=>el.offsetWidth);
    const report=api.checkGeometry(box,['U39']);
    if (!report.matched.includes('U39') || report.pending.length || report.issues.length ||
        main.offsetWidth<360 || box.scrollWidth>width+1 ||
        handles.length!==(width>=1000?2:width>=576?1:0) ||
        handles.some(el=>Number(el.ariaValueMax)<=Number(el.ariaValueMin)))
      throw Error('三栏布局 '+width+' '+main.offsetWidth+' '+JSON.stringify(report));
    rows.push(main.offsetWidth);
  }
  return rows;
}

export async function viewChecks(evaluate,name) {
  const result=await evaluate(async name=>{
    const {PersonalDesign:api}=await import('/'+name+'/design/index.js');
    const host=document.createElement('section');
    host.style.cssText='position:fixed;inset:10px auto auto 20px;width:320px;z-index:9999;background:white';
    host.innerHTML='<div data-pds-reorder style="height:120px;overflow:hidden">'+
      '<button class="pds-reorder-item" style="display:block;height:50px;width:100%;transition:none">移位</button>'.repeat(4)+
      '<button hidden>隐藏</button></div>'+
      '<p style="margin:0;line-height:32px">原文<b>人名</b>与注释<br>第二行</p>'+
      '<button disabled>暂不可用</button>'+
      '<div style="position:absolute;top:50px;left:0;width:100%;height:50px;background:white">操作栏</div>';
    document.body.append(host);
    try {
      const rows=host.querySelectorAll('.pds-reorder-item');
      rows[1].focus({preventScroll:true});
      const before=api.measureView({items:'[data-pds-reorder] button',actions:'button',text:'p'},host);
      const warn=()=>api.checkGeometry(host,['U46']).warnings.length;
      const covered=warn();
      host.lastElementChild.remove();
      const after=api.measureView({},host);
      const clear=warn();
      const box=host.firstElementChild, para=host.querySelector('p');
      const read=()=>api.measureView({items:'.pds-reorder-item',text:'p'},host);
      box.scrollTop=25;
      para.style.cssText+=';overflow:hidden;height:48px';
      const crossed=read();
      box.style.height='100px';
      box.scrollTop=50;
      para.style.height='32px';
      const aligned=read();
      box.style.transform='scale(.8)';
      box.scrollTop=25;
      const scaled=read();
      box.style.transform='';
      rows[1].style.position='fixed';
      rows[1].style.top='110vh';
      const outside=api.measureView({},host).focus.state;
      host.append(rows[1]);
      rows[1].style.top=(document.documentElement.clientHeight-29)+'px';
      const edge=api.measureView({actions:'button'},rows[1]);
      return {before,covered,after,clear,outside,crossed,aligned,scaled,edge};
    } finally { host.remove(); }
  },name);
  const {before,after}=result;
  assert.deepEqual(before.items,{total:5,full:1,partial:1,blocked:2,hidden:1,outside:0});
  assert.deepEqual(before.text,{blocks:1,lines:2,characters:10},'行内标记不能多计正文行数');
  assert.equal(before.actions.at(-1).enabled,false);
  assert.deepEqual([before.focus.state,before.focus.centerHit,after.focus.state,result.outside],
    ['blocked',false,'full','outside']);
  assert.deepEqual([result.covered,result.clear],[1,0],'U46 覆盖焦点行时提示，移开后消失');
  const {crossed,aligned,scaled,edge}=result;
  assert.deepEqual(before.cuts.map(c=>[c.kind,c.index,c.inside,c.bottomCut.by,c.bottomCut.px]),
    [['items',3,20,'container',30],['actions',3,20,'container',30]],'遮挡与完全屏外均不报裁切量');
  assert.deepEqual(crossed.cuts.map(c=>[c.kind,c.index,c.line,c.topCut?.by,c.bottomCut?.by]),
    [['items',1,undefined,'container',undefined],['items',3,undefined,undefined,'container'],
     ['text',1,2,undefined,'container']]);
  assert.equal(crossed.cuts[0].topCut.px,25);
  assert.deepEqual(aligned.cuts,[],'完整行后还有下一行，不等于截字');
  assert.equal(scaled.uncertain,true);
  assert.deepEqual(scaled.cuts,[],'缩放容器不混用局部坐标与视口像素');
  assert.equal(edge.actions[0].state,'partial');
  assert.deepEqual(edge.cuts[0]?.bottomCut,{by:'viewport',px:21});
}

async function ticketExportAfterDetail({action,filter=''}) {
  const q = selector => document.querySelector(selector);
  const ticket = id => q('#states [role=tabpanel]:not([hidden]) tr[data-id="' + id + '"]');
  const chosen = () => [...document.querySelectorAll('#states tbody [data-row-select]:checked')]
    .map(input => input.closest('tr').dataset.id);
  const create = URL.createObjectURL, click = HTMLAnchorElement.prototype.click;
  let file;
  try {
    URL.createObjectURL = blob => { file = blob; return create.call(URL, blob); };
    HTMLAnchorElement.prototype.click = function () { if (!this.download) click.call(this); };
    if (!filter) for (const id of ['1036', '1035']) ticket(id).querySelector('input').click();
    ticket('1034').querySelector('.lk').click();
    if (action) q('#' + action).click();
    q('#close-detail').click();
    const focus = document.activeElement.closest('tr')?.dataset.id;
    if (filter) {
      q('#search').value = filter;
      q('#search').dispatchEvent(new Event('input', {bubbles:true}));
    }
    const selection = chosen();
    await PersonalDesign.get(q('#csv'), 'loading-button').run();
    const ids = (await file.text()).trim().split('\r\n').slice(1).map(row => row.match(/^"GW-(\d+)"/)?.[1]);
    return { selection, ids, focus };
  } finally {
    HTMLAnchorElement.prototype.click = click;
    URL.createObjectURL = create;
  }
}

export async function ticketExportChecks({viewport,visit,evaluate}) {
  const ids = ['1036','1035'];
  for (const view of [views.split,views.desktop]) {
    await viewport(view);
    for (const action of ['watch','','advance']) {
      await visit('?detail='+view.width+action);
      assert.deepEqual(await evaluate(ticketExportAfterDetail,{action}),{selection:ids,ids,focus:'1034'},
        '详情返回后的勾选与 CSV：' + view.label + ' ' + (action || '只读'));
    }
  }
  await viewport(views.split);
  assert.deepEqual(await evaluate(ticketExportAfterDetail,{action:'watch',filter:'GW-1035'}),
    {selection:['1035'],ids:['1035'],focus:'1034'},'缩窄后保留勾选，筛掉的工单不导出');
}
