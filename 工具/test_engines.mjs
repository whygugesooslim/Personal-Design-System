// Optional maintenance check. All pages and package installations are disposable.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { once } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { format, pathToFileURL } from 'node:url';
import { serveFiles, measureColumns, viewChecks, ticketExportChecks } from './browser-workflows.mjs';
import { reactFixture, exerciseHost } from './host-fixture.mjs';
import { exampleChecks } from './example-checks.mjs';
import { reorderVisibility } from './gesture-checks.mjs';

const install=process.argv.includes('--install');
const work=path.resolve('tmp/work');
for (const dir of [path.dirname(work),work]) {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir);
  assert.equal(fs.realpathSync(dir),dir);
}
const tmp=fs.mkdtempSync(path.join(work,'engines-'));
const files=new Map(), server=serveFiles(files);

function fixtures() {
  const host=path.join(tmp,'app');
  fs.mkdirSync(host);
  reactFixture(host,{install})(files,false);
  files.set('/tickets.html',{type:'text/html',data:fs.readFileSync('整页样板/02_维修工单/index.html')});
  const cli=(...args)=>execFileSync('python3',['-B','.agents/skills/personal-frontend/scripts/pds.py',...args]);
  const root=path.join(tmp,'layout');
  cli('init',root,'--id','layout','--purpose','三栏阅读','--mode','runtime','--materials','page-layouts,button,55');
  const {example}=JSON.parse(cli('describe','page-layouts','--example'));
  for (const [name,type] of [['index.js','text/javascript'],['index.css','text/css'],['icons.svg','image/svg+xml']])
    files.set('/layout/design/'+name,{type,data:fs.readFileSync(path.join(root,'design',name))});
  files.set('/columns.html',{type:'text/html',data:'<!doctype html><meta charset=utf-8><link rel=icon href="data:,">'+
    '<link rel=stylesheet href="/layout/design/index.css"><body style="margin:0" class="pds" data-pds-project="layout">'+
    example+JSON.parse(cli('describe','55','--example')).example});
}

async function exercise(engine,origin) {
  // A fresh macOS account may have no Firefox directories. Keep them out of the user's home.
  const env={...process.env};
  if (process.platform==='darwin' && engine.name()==='firefox') {
    const home=fs.mkdtempSync(path.join(tmp,'firefox-'));
    // Create plain temporary directories before macOS gives new home folders persistent permissions.
    for (const folder of ['Library/Application Support','Desktop','Documents','Downloads'])
      fs.mkdirSync(path.join(home,folder),{recursive:true});
    Object.assign(env,{HOME:home,CFFIXED_USER_HOME:home});
  }
  const browser=await engine.launch({env});
  try {
    const page=await browser.newPage({viewport:{width:1512,height:982}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.setDefaultTimeout(6000);
    const evaluate=(fn,arg)=>page.evaluate(fn,arg);
    const viewport=width=>page.setViewportSize({width,height:982});
    const until=async (check,label)=>{
      const end=Date.now()+8000;
      while (Date.now()<end) {
        if (await check()) return;
        assert.deepEqual(errors,[]);
        await delay(60);
      }
      throw Error('等待超时 '+label);
    };
    console.log(engine.name(),browser.version());
    await ticketExportChecks({evaluate,viewport,visit:query=>page.goto(origin+'/tickets.html'+query)});
    console.log('  CSV OK');
    await viewport(1512);
    await page.goto(origin+'/columns.html');
    const widths=await evaluate(measureColumns,{name:'layout',inspector:'/inspector.js'});
    console.log('  U39',widths.join(' '));
    await viewChecks(evaluate,'layout');
    await reorderVisibility({evaluate,viewport:(width,height)=>page.setViewportSize({width,height}),
      click:s=>page.locator(s).click(),key:k=>page.keyboard.press('Alt+'+k)});
    console.log('  U46 focus in viewport and scroll container OK');
    await viewport(1512);
    await page.goto(origin+'/index.html');
    await exerciseHost({evaluate,until,click:s=>page.locator(s).click(),key:k=>page.keyboard.press(k),
      insert:text=>page.keyboard.insertText(text)},false);
    assert.deepEqual(errors,[]);
    console.log('  React select, dialog, Esc and remount OK');
    await exampleChecks({work:tmp,errors,evaluate,until,visit:url=>page.goto(url),
      viewport:(width,height)=>page.setViewportSize({width,height}),click:s=>page.locator(s).click(),
      mouse:async (type,{x,y})=>{
        await page.mouse.move(x,y);
        if (type==='mousePressed') await page.mouse.down();
        if (type==='mouseReleased') await page.mouse.up();
      },
      key:(k,code,alt)=>page.keyboard.press((alt?'Alt+':'')+k),insert:text=>page.keyboard.insertText(text)});
  } finally {
    await browser.close();
  }
}

try {
  execFileSync('npm',['install',...(install?[]:['--offline']),'--no-fund','--no-audit','--no-save',
    '--ignore-scripts','--package-lock=false','--prefix',tmp,'playwright@1.66.1'],{timeout:120000});
  const pkg=path.join(tmp,'node_modules/playwright');
  if (install) execFileSync(process.execPath,[path.join(pkg,'cli.js'),'install','webkit','firefox'],
    {stdio:'inherit',env:{...process.env,PLAYWRIGHT_SKIP_BROWSER_GC:'1'}});
  const {webkit,firefox}=await import(pathToFileURL(path.join(pkg,'index.mjs')));
  fixtures();
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  const {address,port}=server.address();
  const origin=format({protocol:'http',hostname:address,port});
  for (const engine of [webkit,firefox]) {
    try {
      await exercise(engine,origin);
    } catch(error) {
      console.error(engine.name(),error);
      process.exitCode=1;
    }
  }
} finally {
  server.closeAllConnections();
  server.close();
  fs.rmSync(tmp,{recursive:true,force:true,maxRetries:6,retryDelay:150});
}
