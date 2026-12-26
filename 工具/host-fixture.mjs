// Maintenance-only Vite fixture. Two independent projects run in the same React document.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const cli = (...args) => execFileSync('python3',
  ['-B','.agents/skills/personal-frontend/scripts/pds.py',...args], {encoding:'utf8'});

// Keep observation and controllable requests outside the component example.
const harness = `
const test = (window.fixtures ??= {})[project.id] = {
  api: PersonalDesign, events: [], requests: [], changes: [], assignments: []
};
const create = PersonalDesign.create;
PersonalDesign.create = (kind, node, options) => {
  const instance = create(kind, node, options);
  test.events.push('+' + kind);
  const release = instance.destroy;
  instance.destroy = () => { test.events.push('-' + kind); release(); };
  return instance;
};
const props = {
  loadTeams: signal => new Promise((resolve, reject) => test.requests.push({signal,resolve,reject})),
  onTeamChange: value => test.changes.push(value),
  onAssign: (data, signal) => new Promise((resolve, reject) => test.assignments.push({data,signal,resolve,reject}))
};
const app = renderWorkbench(document.getElementById(project.id), props);
test.readOnly = readOnly => app.update({...props,readOnly});
`;

export function reactFixture(tmp,{install=false}={}) {
  const source=fs.readFileSync('工具/react-host.jsx','utf8');
  fs.writeFileSync(path.join(tmp,'index.html'),`<!doctype html><html lang="zh"><meta charset=utf-8><link rel=icon href="data:,">
    <style>body{margin:0;display:flex;gap:16px}body>div{min-width:0;flex:1}
    [data-overlay-local]{height:308px}form{display:flex;flex-wrap:wrap;gap:8px}</style>
    <div id="host"></div><div id="peer"></div>
    <script type="module" src="./host.jsx"></script><script type="module" src="./peer/host.jsx"></script>`);
  for (const id of ['host','peer']) {
    const root=id==='host'?tmp:path.join(tmp,'peer');
    cli('init',root,'--mode','runtime','--id',id,'--purpose','工作台','--materials','field,02');
    cli('add',root,'--materials','select');
    if (id==='peer') {
      const file=path.join(root,'design/pds.lock.json');
      const {materials,inputs,...legacy}=JSON.parse(fs.readFileSync(file));
      fs.writeFileSync(file,JSON.stringify({...legacy,format:1},null,2)+'\n');
      cli('build','--project',root);
      assert.equal(JSON.parse(fs.readFileSync(file)).format,1);
    }
    fs.writeFileSync(path.join(root,'host.jsx'),source+harness);
  }
  fs.writeFileSync(path.join(tmp,'package.json'),JSON.stringify({private:true,type:'module'}));
  execFileSync('npm',['install',...(install?[]:['--offline']),'--no-fund','--no-audit','--no-save','--ignore-scripts',
    '--package-lock=false','react@19.3.0','react-dom@19.3.0','vite@5.4.21','nanoid@3.3.12','rollup@4.62.0','postcss@8.5.15'],
    {cwd:tmp,timeout:60000});
  return (files,dev) => {
    const dist=path.join(tmp,'dist');
    execFileSync(process.execPath,['node_modules/vite/bin/vite.js','build'],{
      cwd:tmp,env:{...process.env,NODE_ENV:dev?'development':'production'},stdio:'pipe',timeout:60000});
    files.clear();
    for (const file of fs.readdirSync(dist,{recursive:true})) {
      const type={'.js':'text/javascript','.css':'text/css','.html':'text/html','.svg':'image/svg+xml'}[path.extname(file)];
      if (!type) continue;
      const data=fs.readFileSync(path.join(dist,file),'utf8');
      assert(!/check-geometry|pds-check(?=["'=])|design\/preview/.test(data),'构建产物含检查器');
      files.set('/'+file.replaceAll('\\','/'),{type,data});
    }
    if (!dev) {
      const check=()=>JSON.parse(cli('check','--project',tmp,'--profile','host','--entry','dist/index.html','--web-root','dist'));
      const report=check();
      assert.deepEqual(report.warnings,[]);
      assert(report.ok && report.level==='static-only' && report.status==='review');
      assert.deepEqual(report.staticCoverage,{'dist/index.html':{roots:0,controls:0}});
      assert(report.deferred.some(item=>item.includes('dist/index.html')));
      const cssName=[...files.keys()].find(f=>f.endsWith('.css'));
      const cssPath=path.join(dist,cssName), css=files.get(cssName).data;
      try {
        fs.writeFileSync(cssPath,css+'\n:where(.pds[data-pds-project]){--pds-button-height:15px}');
        assert.deepEqual(check().warnings.map(w=>w.id),['U32'],'保留宿主覆盖告警');
      } finally {
        fs.writeFileSync(cssPath,css);
      }
      console.log('Host deferred',report.deferred);
    }
    // Inject only in the test server after inspecting the production assets.
    files.set('/inspector.js',{type:'text/javascript',data:fs.readFileSync('个人设计系统/dist/check-geometry.js','utf8')});
  };
}

// These observations also run in Firefox and WebKit.
export function selectState(id) {
  const root=document.getElementById(id), select=root.querySelector('select');
  const selected=root.querySelector('[role=option][aria-selected=true]');
  return {
    state:root.querySelector('output').textContent.split('·').at(-1),
    native:select.value, submitted:new FormData(select.form).get('team'),
    open:select.getAttribute('aria-expanded')==='true',
    selected:selected?.textContent, rows:[...root.querySelectorAll('[role=option]')].map(row=>row.textContent),
    active:document.getElementById(select.getAttribute('aria-activedescendant'))?.textContent
  };
}

export function dialogState(id) {
  const root=document.getElementById(id), dialog=root.querySelector('[role=dialog]');
  const button=root.querySelector('[data-overlay-trigger]');
  return {
    local:dialog?.getAttribute('aria-modal')==='false',
    open:button?.getAttribute('aria-expanded')==='true',
    input:dialog?.querySelector('input')===document.activeElement,
    returned:document.activeElement===button && button.getClientRects().length>0,
    isolated:root.querySelector('[data-overlay-background]')?.inert,
    outside:!document.documentElement.style.overflow && !document.querySelector('[data-route]').closest('[inert]')
  };
}

export function mounted(id) {
  const root=document.getElementById(id), api=window.fixtures[id].api;
  return [['.pds-select-wrap','anchored'],['[data-pds-search]','search'],['[data-pds-overlay]','overlay']]
    .every(([selector,kind])=>!!api.get(root.querySelector(selector),kind)) && root.querySelectorAll('[data-anchor-panel]').length===1;
}

export async function checkHostGeometry() {
  const inspector='/inspector.js';
  const {installGeometry}=await import(inspector);
  const reports=[];
  for (const [id,{api}] of Object.entries(window.fixtures)) {
    const root=document.querySelector('#'+id+' .pds');
    if (!api.checkGeometry) installGeometry(api);
    for (const theme of ['clay','neutral']) {
      root.dataset.pdsTheme=theme;
      await document.fonts.ready;
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      const end=performance.now()+3000;
      let report=api.checkGeometry(root);
      while (report.pending.length && performance.now()<end) {
        await new Promise(requestAnimationFrame);
        report=api.checkGeometry(root);
      }
      const {issues,pending}=report;
      reports.push({id,theme,issues,pending});
    }
  }
  return reports;
}

export async function exerciseHost({evaluate,until,click,key,insert}, dev) {
  const state=()=>evaluate(selectState,'host'), dialog=()=>evaluate(dialogState,'host');
  const press=selector=>click('#host '+selector);
  const load=()=>evaluate(()=>document.querySelector('#host [data-reload]').click());
  const resolve=(index,items)=>evaluate(([i,teams])=>window.fixtures.host.requests[i].resolve(teams),[index,items]);
  async function expectMenu(value,label,rows) {
    const data=await state();
    assert.deepEqual([data.state,data.native,data.submitted,data.open,data.selected,data.active,data.rows],
      [value,value,value,true,label,label,rows],'受控值、表单及菜单必须一致');
  }
  await until(()=>evaluate(()=>document.querySelectorAll('[data-anchor-trigger]').length===2),'两个 React 项目挂载');
  for (const id of ['host','peer']) assert(await evaluate(mounted,id),'缺少挂载 '+id);
  assert.deepEqual(await evaluate(()=>[typeof window.PersonalDesign,
    window.fixtures.host.api!==window.fixtures.peer.api,getComputedStyle(document.querySelector('select')).height]),
    ['undefined',true,'42px']);
  const events=()=>evaluate(()=>window.fixtures.host.events.filter(s=>s.endsWith('anchored')));
  assert.deepEqual(await events(),dev?['+anchored','-anchored','+anchored']:['+anchored'],'按模式装卸');
  await until(()=>evaluate(()=>[...document.querySelectorAll('.pds-icon use')].every(use=>use.getBBox().width>0)),'SVG 资源');
  const geometry=await evaluate(checkHostGeometry);
  assert.equal(geometry.length,4);
  assert.deepEqual(geometry.filter(r=>r.issues.length || r.pending.length),[],'双项目双主题几何检查');
  await press('[data-search-clear]');
  assert.equal(await evaluate(()=>document.querySelector('#host output').textContent),'·a');
  await press('select');
  await expectMenu('a','一组',['一组','二组']);
  await key('ArrowDown',40);
  await key('Enter',13);
  assert.deepEqual(await evaluate(()=>window.fixtures.host.changes),['b']);
  await press('select');
  await expectMenu('b','二组',['一组','二组']);

  // Both requests finish, newest first. An old response may not replace the open menu.
  await load();
  await load();
  await resolve(1,[{label:'四组',value:'d'},{label:'三组',value:'c'},{label:'暂停',value:'x',disabled:true}]);
  await until(async()=>(await state()).native==='d','班组更新');
  await resolve(0,[{label:'旧组',value:'old'}]);
  assert(await evaluate(()=>window.fixtures.host.requests[0].signal.aborted));
  const labels=['四组','三组','暂停'];
  await expectMenu('d','四组',labels);
  assert.equal(await evaluate(()=>document.querySelector('#host [role=option]:last-child').getAttribute('aria-disabled')),'true');
  await press('[role=option]:nth-child(2)');
  await press('select');
  await expectMenu('c','三组',labels);
  await evaluate(()=>document.querySelector('#host form').reset());
  await expectMenu('d','四组',labels);
  assert.deepEqual(await evaluate(()=>window.fixtures.host.changes),['b','c'],'重置不伪造业务回调');

  await evaluate(()=>window.fixtures.host.readOnly(true));
  await until(()=>evaluate(()=>document.querySelector('#host select').disabled),'禁用');
  assert.equal((await state()).open,false,'禁用时收回列表');
  assert.equal((await state()).submitted,null);
  assert(!await evaluate(()=>document.querySelector('#host [data-pds-overlay]')));
  await evaluate(()=>window.fixtures.host.readOnly(false));
  await until(()=>evaluate(mounted,'host'),'条件挂载');
  await press('select');
  await load();
  await resolve(2,[]);
  await until(async()=>(await state()).native==='','清空选项');
  assert.equal((await state()).open,false,'清空时收回列表');
  await load();
  await resolve(3,[{label:'新组',value:'new'}]);
  await until(()=>evaluate(mounted,'host'),'恢复选项');

  await press('[data-overlay-trigger]');
  assert.deepEqual(await dialog(),{local:true,open:true,input:true,returned:false,isolated:true,outside:true});
  await insert('明早交接');
  await key('Escape',27);
  assert((await dialog()).returned,'Esc 应归还焦点');
  assert.equal((await dialog()).isolated,false);
  await press('[data-overlay-trigger]');
  await press('[data-overlay-action]');
  const submitted=()=>evaluate(()=>window.fixtures.host.assignments.map(item=>item.data));
  assert.deepEqual(await submitted(),[{team:'new',note:'明早交接'}]);
  await evaluate(()=>document.querySelector('#host [data-overlay-action]').click());
  assert.equal((await submitted()).length,1);
  await evaluate(()=>window.fixtures.host.assignments[0].resolve(true));
  await until(async()=>(await dialog()).returned,'提交回焦');
  await press('[data-overlay-trigger]');
  await insert('补充');
  await press('[data-overlay-action]');
  await load();
  await evaluate(()=>{window.retired=document.querySelector('#host .pds');});
  await press('[data-route]');
  assert.deepEqual(await evaluate(()=>{
    const {api,assignments,requests}=window.fixtures.host;
    const retired=window.retired;
    const leaked=[];
    if (!assignments.at(-1).signal.aborted) leaked.push('assignment');
    if (!requests.at(-1).signal.aborted) leaked.push('request');
    for (const [selector,kind] of [['.pds-select-wrap','anchored'],['[data-pds-overlay]','overlay'],['[data-pds-search]','search']])
      if (api.get(retired.querySelector(selector),kind)) leaked.push(kind);
    if (retired.querySelector('[data-anchor-panel],[data-overlay-background][inert]')) leaked.push('retired');
    if (document.querySelector('#host .pds,:popover-open,#peer [data-route]:is([inert], [inert] *)')) leaked.push('document');
    return leaked;
  }),[],'路由卸载释放控制器、隔离和请求');
  assert(await evaluate(mounted,'peer'));
  await click('#peer select');
  await click('#peer [role=option]:last-child');
  assert.deepEqual(await evaluate(()=>window.fixtures.peer.changes),['b']);
  await press('[data-route]');
  await until(()=>evaluate(mounted,'host'),'重挂一次');
  await resolve(4,[{label:'旧请求',value:'late'}]);
  await evaluate(()=>window.fixtures.host.assignments.at(-1).resolve(true));
  assert.equal(await evaluate(()=>document.querySelector('#host output').textContent),'维修·a');
  assert.equal((await evaluate(selectState,'peer')).native,'b');
  assert.equal(await evaluate(()=>document.querySelector('#host [role=dialog] input').value),'');
  await press('select');
  await expectMenu('a','一组',['一组','二组']);
  await press('[role=option]:last-child');
  assert.deepEqual(await evaluate(()=>window.fixtures.host.changes),['b','c','b']);

  // Negative controls: a stale list, missing focus target and missing mount must all be visible.
  await press('select');
  await evaluate(()=>document.querySelector('#host [role=option][aria-selected=true]').textContent='过期');
  await assert.rejects(expectMenu('b','二组',['一组','二组']),/受控值/);
  await key('Escape',27);
  await press('[data-overlay-trigger]');
  await evaluate(()=>document.querySelector('#host [data-overlay-trigger]').hidden=true);
  await key('Escape',27);
  assert(!(await dialog()).returned,'隐藏返回入口必须被检出');
  await evaluate(()=>window.fixtures.host.api.get(document.querySelector('#host .pds-select-wrap'),'anchored').destroy());
  assert(!await evaluate(mounted,'host'),'遗漏挂载必须被检出');
}
