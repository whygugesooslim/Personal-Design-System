// Browser-level contracts shared by the local Chromium and Playwright drivers.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';

export function serveFiles(files) {
  return createServer((req, res) => {
    const item = files.get(req.url.split('?')[0]);
    if (!item) return res.writeHead(404).end();
    res.writeHead(200, { 'Content-Type': item.type + ';charset=utf-8', 'Cache-Control':'no-store' });
    res.end(item.data);
  });
}

export async function measureColumns({name,inspector}) {
  const app=await import('/'+name+'/design/index.js');
  app.mount(document);
  const api=app.PersonalDesign;
  if (!await api.checkReady) (await import(inspector)).installGeometry(api);
  const issues=()=>api.checkGeometry(document,['U39']).issues;
  const box=document.querySelector('.pds-columns'), main=box.querySelector('main');
  const rows=[];
  for (const width of [1512,1000,960,720,620,480,1024]) {
    box.style.width=width+'px';
    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
    const handles=[...box.querySelectorAll('.pds-splitter')].filter(el=>el.offsetWidth);
    if (issues().length || main.offsetWidth<360 || box.scrollWidth>width+1 ||
        handles.length!==(width>=1000?2:width>=576?1:0) ||
        handles.some(el=>Number(el.ariaValueMax)<=Number(el.ariaValueMin)))
      throw Error('三栏布局 '+width+' '+main.offsetWidth+' '+JSON.stringify(issues()));
    rows.push(main.offsetWidth);
  }
  return rows;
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
  for (const [width,action] of [[950,'watch'],[950,''],[950,'advance'],[640,'watch'],[1119,'watch'],[1120,'watch'],[1512,'watch']]) {
    await viewport(width);
    await visit('?detail='+width+action);
    assert.deepEqual(await evaluate(ticketExportAfterDetail,{action}),{selection:ids,ids,focus:'1034'},
      '详情返回后的勾选与 CSV：' + width + ' ' + (action || '只读'));
  }
  await viewport(715);
  assert.deepEqual(await evaluate(ticketExportAfterDetail,{action:'watch',filter:'GW-1035'}),
    {selection:['1035'],ids:['1035'],focus:'1034'},'缩窄后保留勾选，筛掉的工单不导出');
}
