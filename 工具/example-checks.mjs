// Exercise the generated examples as offline pages using the same inputs in each engine.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { views, reach, visible } from './browser-workflows.mjs';

export async function exampleChecks(browser) {
  // Scroll for ordinary clicks only. Focus and visibility assertions inspect the page as it is.
  const driver={...browser,async click(selector) {
    await reach(browser,selector);
    await browser.click(selector);
  }};
  const {work,errors,evaluate,viewport,visit,click,until}=driver;
  const tmp=fs.mkdtempSync(path.join(work,'examples-'));
  const load=async (name,theme,long=false)=>{
    const page=path.join(tmp,name+(long?'-long':'')+'.html');
    if (!fs.existsSync(page))
      fs.writeFileSync(page,execFileSync('python3',['-B','工具/batch_trial.py','--stdout',name,...(long?['--long']:[])]));
    const href=pathToFileURL(page).href+'?theme='+theme;
    await viewport();
    await visit(href);
    await until(()=>evaluate(url=>location.href===url && !!document.querySelector('[data-theme-ready]'),href),name);
    await click('[data-pds-theme-picker] button[data-value="'+theme+'"]');
    assert(await evaluate(value=>document.body.dataset.pdsTheme===value &&
      document.documentElement.scrollWidth<=innerWidth+1,theme),name);
  };
  try {
    for (const [name,exercise] of [['approval',batch],['ledger',batch],['proofread',proofread],['reorder',reorder]]) {
      for (const theme of ['clay','dark']) {
        await load(name,theme);
        await exercise(driver,name,{theme,keyboard:theme==='dark'});
        assert.deepEqual(errors,[],name);
      }
      console.log('  Offline example',name,'OK');
    }
    for (const [name,exercise] of [['reorder',longReorder],['approval',longApproval]]) {
      await load(name,'clay',true);
      await exercise(driver);
      assert.deepEqual(errors,[],name);
      console.log('  Long list',name,'OK');
    }
  } finally {
    fs.rmSync(tmp,{recursive:true,force:true});
  }
}

async function batch(driver,name,{keyboard}) {
  const {evaluate,viewport,click,key,until}=driver;
  const date=name==='approval'?'2026-12-05':'2026-12-06';
  assert(await evaluate(()=>document.querySelector('table').clientWidth<=innerWidth));
  const setRange=(from,to)=>evaluate(([start,end])=>{
    document.querySelector('#start').value=start;
    document.querySelector('#end').value=end;
    document.querySelector('#end').dispatchEvent(new Event('input',{bubbles:true}));
  },[from,to]);
  const checked=()=>evaluate(()=>[...document.querySelectorAll('tbody input')].map(el=>el.checked));
  const attempts=()=>evaluate(()=>[...document.querySelectorAll('tbody tr')].map(el=>Number(el.dataset.attempts)));
  const filters=()=>evaluate(()=>[...new FormData(document.querySelector('form'))]);
  await setRange('2026-12-31','2026-12-31');
  assert(await evaluate(()=>!document.querySelector('#empty').hidden && document.querySelector('#apply button').disabled));
  await setRange('2026-12-01','2026-12-31');
  await click('thead input');
  assert.deepEqual(await checked(),[false,true,true,true,true]);
  await setRange(date,'2026-12-01');
  assert(await evaluate(()=>document.querySelector('#end[aria-invalid=true][aria-describedby=error]') &&
    !!document.querySelector('#error').textContent && document.querySelector('#apply button').disabled));
  await setRange('',date);
  assert(await evaluate(()=>document.querySelector('#start').getAttribute('aria-invalid')==='true'));
  await setRange(date,date);
  assert.deepEqual(await checked(),[false,true,true,false,false]);
  await click('fieldset label:nth-of-type(2) input');
  assert.deepEqual(await checked(),[false,false,true,false,false]);
  await click('fieldset label:nth-of-type(2) input');
  assert.deepEqual(await checked(),[false,false,true,false,false]);
  await click('thead input');
  assert(await evaluate(async()=>{
    const controller=new AbortController();
    let pending;
    const detail={signal:controller.signal,respondWith:value=>{pending=value;}};
    document.querySelector('#apply').dispatchEvent(new CustomEvent('pds:action',{detail}));
    const form=document.querySelector('form'),table=document.querySelector('table');
    if (!form.inert || !table.inert || !pending) return false;
    controller.abort();
    return await pending===false && !form.inert && !table.inert &&
      !document.querySelector('#apply button').disabled && document.querySelector('#result').textContent.includes('已取消');
  }),'取消等待后恢复筛选和提交');
  assert.deepEqual(await attempts(),[0,0,0,0,0]);
  assert.deepEqual(await checked(),[false,true,true,false,false]);
  const before=await filters();
  await click('#apply button');
  assert(await evaluate(()=>{
    const button=document.querySelector('#apply button');
    button.click();
    return button.disabled && document.querySelector('table').inert;
  }));
  await until(()=>evaluate(()=>!!document.querySelector('tr[data-failed]') && !document.querySelector('table').inert),'保留失败项');
  assert.deepEqual(await attempts(),[0,1,1,0,0]);
  assert.deepEqual(await filters(),before);
  assert(await evaluate(()=>{
    const main=document.querySelector('main'),failure=main.querySelector('tr[data-failed]');
    return failure.querySelector('[data-status]').textContent===main.dataset.failure &&
      main.querySelector('#result').textContent.includes(failure.dataset.id+' '+main.dataset.failure) &&
      !main.querySelector('#apply button').textContent.includes(main.dataset.done);
  }));
  assert.deepEqual(await checked(),[false,true,false,false,false]);
  assert(await evaluate(()=>{
    const el=document.querySelector('#retry button'),r=el.getBoundingClientRect();
    return document.activeElement===el && r.top>=0 && r.bottom<=innerHeight &&
      el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
  }),'失败后焦点应在可见且可点击的重试按钮上');
  if (keyboard) await key('Enter',13);
  else {
    await setRange('2026-12-01','2026-12-31');
    await click('tbody tr:nth-child(4) input');
    await click('#retry button');
  }
  await until(()=>evaluate(()=>!document.querySelector('tr[data-failed]') && document.querySelector('#retry').hidden),'只重试失败项');
  assert.deepEqual(await attempts(),[0,2,1,0,0]);
  assert.deepEqual(await checked(),[false,false,false,!keyboard,false]);
  if (keyboard) {
    assert.deepEqual(await filters(),before);
    await viewport(views.split);
  }
  await click('button[type=reset]');
  await until(()=>evaluate(()=>document.querySelectorAll('tbody tr:not([hidden])').length===5 &&
    !document.querySelector('thead input').disabled),'重置后恢复全部记录');
  await click('thead input');
  assert.deepEqual(await checked(),[false,false,false,true,true]);
  if (keyboard) {
    await click('#apply button');
    await until(()=>evaluate(()=>document.activeElement.id==='result'),'分屏提交回焦到结果');
    assert(await evaluate(visible,'#result'));
    assert.deepEqual(await attempts(),[0,2,1,1,1]);
    await click('button[type=reset]');
    await until(()=>evaluate(()=>!document.querySelector('#result').textContent),'返回筛选区后重置');
  }
}

async function proofread({viewport,evaluate,click,insert,key,until},name,{theme,keyboard}) {
  const trigger='[data-overlay-trigger]',save='[data-overlay-action]';
  const state=()=>evaluate(()=>{
    const view=document.querySelector('.pds-progress-viewport'),action=document.querySelector('[data-overlay-trigger]');
    return {scroll:view.scrollTop,percent:document.querySelector('#percent').textContent,
      name:action.textContent,top:action.getBoundingClientRect().top,outer:scrollY};
  });
  const open=async expected=>{
    await click(trigger);
    await until(()=>evaluate(()=>document.activeElement.id==='person' &&
      !document.querySelector('[role=dialog]').getAnimations().length),'校对输入框获得焦点');
    assert.equal(await evaluate(()=>document.querySelector('#person').value),expected);
  };
  const restored=async()=>{
    await until(()=>evaluate(()=>document.querySelector('[data-overlay-layer]').hidden &&
      document.activeElement.hasAttribute('data-overlay-trigger')),'校对后焦点回到原句');
    assert(await evaluate(visible,trigger));
  };
  assert.equal((await state()).percent,'0%');
  await click('nav a[href="#proof"]');
  await until(()=>evaluate(()=>document.querySelector('nav a[aria-current]')?.hash==='#proof'),'正文跳转与目录同步');
  assert(await evaluate(visible,trigger),'目录跳转后校对入口可见可点');
  const before=await state();
  assert(before.scroll>0 && parseInt(before.percent)>0 && before.outer===0);
  await open('叶青');
  await insert('未保存的修改');
  assert(await evaluate(()=>{
    const input=document.querySelector('#person');
    return input.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,cancelable:true,bubbles:true})) &&
      !document.querySelector('[role=dialog]').hasAttribute('aria-busy');
  }),'输入法的选字回车应留给输入框');
  await key('Escape',27);
  await restored();
  assert.deepEqual(await state(),before);
  await open('叶青');
  await insert('   ');
  await click(save);
  await until(()=>evaluate(()=>!document.querySelector('[data-overlay-status]').hidden &&
    document.activeElement.id==='person'),'空白姓名留在对话框');
  await insert('叶晴');
  await key('Enter',13);
  await restored();
  assert.deepEqual(await state(),{...before,name:'叶晴'});
  const other=theme==='clay'?'dark':'clay';
  await click('[data-pds-theme-picker] button[data-value="'+other+'"]');
  assert.equal(await evaluate(()=>document.body.dataset.pdsTheme),other);
  assert.deepEqual(await state(),{...before,name:'叶晴'});
  await open('叶晴');
  await insert('沈苇');
  await click(save);
  await restored();
  assert.deepEqual(await state(),{...before,name:'沈苇'});
  if (keyboard) await viewport(views.split);
  await click('nav a[href="#sort"]');
  await until(()=>evaluate(()=>document.querySelector('nav [aria-current]')?.hash==='#sort'),'返回第一节');
  if (keyboard) {
    await click('nav a[href="#proof"]');
    await until(()=>evaluate(visible,trigger),'分屏从目录定位到原句');
    await open('沈苇');
    await key('Escape',27);
    await restored();
  }
}

async function reorder(driver,name,{keyboard}) {
  const {viewport,evaluate,click,key,until,mouse}=driver;
  const next='#queue [data-value=next]',copy='#copy button';
  const copyPosition=()=>evaluate(()=>{
    const {x,y}=document.querySelector('#copy button').getBoundingClientRect();
    return [Math.round(x),Math.round(y)];
  });
  const order=()=>evaluate(()=>[...document.querySelector('#queue').children].map(row=>row.dataset.value));
  const settled=()=>evaluate(async()=>{
    const queue=document.querySelector('#queue');
    await Promise.allSettled(queue.getAnimations({subtree:true}).map(a=>a.finished));
    return document.activeElement.dataset.value;
  });
  const initial=await order();
  await evaluate(()=>{
    // The page exercises its normal copy handler without touching the system clipboard.
    window.writes=[];
    Object.defineProperty(navigator,'clipboard',{configurable:true,value:{async writeText(text) {
      if (window.writes.push(text)===1) throw new Error('模拟剪贴板拒绝');
    }}});
  });
  await click(next);
  for (let i=0;i<3;i++) await key('ArrowUp',38,1);
  assert.equal(await settled(),'next');
  assert(await evaluate(visible,next));
  const moved=['next','news','street','books'];
  assert.deepEqual(await order(),moved);
  const text='下期预告、清晨简讯、街角来信、书店一刻';
  assert.deepEqual(await evaluate(()=>[...document.querySelectorAll('#queue .start time,#total,#end,#preview')].map(e=>e.textContent)),
    ['08:00:00','08:00:58','08:02:43','08:07:48','11:30','08:11:30',text]);
  await reach(driver,copy);
  const position=await copyPosition();
  await click(copy);
  await until(()=>evaluate(()=>!document.querySelector('#copy [data-feedback-status]').hidden),'复制失败可重试');
  assert.deepEqual(await order(),moved);
  assert.deepEqual(await copyPosition(),position,'复制失败后重试按钮不移动');
  for (const selector of [copy,'#preview','#copy [data-feedback-status]'])
    assert(await evaluate(visible,selector),'复制失败后操作、提示和预览可见');
  await click(copy);
  await until(()=>evaluate(()=>!!document.querySelector('#copy .done')),'重试复制');
  assert.deepEqual(await evaluate(()=>window.writes),[text,text]);
  for (let i=1;i<=3;i++) {
    await click('#undo');
    assert.equal(await settled(),'next');
    assert(await evaluate(visible,next));
    assert.equal((await order()).indexOf('next'),i);
  }
  assert.deepEqual(await order(),initial);
  assert(await evaluate(()=>document.querySelector('#undo').disabled && !document.querySelector('#copy .done') &&
    document.querySelector('#preview').textContent===document.querySelector('#copy').dataset.copyText));
  if (keyboard) {
    await viewport(views.split);
    await click('#queue [data-value=news]');
    for (let i=0;i<3;i++) await key('ArrowDown',40,1);
    assert.equal(await settled(),'news');
    assert(await evaluate(visible,'#queue [data-value=news]'));
    await click('#undo');
    assert.equal(await settled(),'news');
    assert(await evaluate(visible,'#queue [data-value=news]'),'撤销后滚动到原节目');
  } else {
    const [first,last]=await evaluate(()=>['news','next'].map(id=>{
      const r=document.querySelector('#queue [data-value='+id+']').getBoundingClientRect();
      return {x:r.x+r.width/2,y:r.y+r.height/2-5};
    }));
    await mouse('mousePressed',last);
    await mouse('mouseMoved',first);
    await mouse('mouseReleased',first);
    assert.equal(await settled(),'next');
    assert.deepEqual(await order(),moved);
    await click('#undo');
    assert.equal(await settled(),'next');
    assert.deepEqual(await order(),initial);
  }
}

// Keep the viewport fixed. Scroll the document first, then the same list inside an editor panel.
async function longReorder(driver) {
  const {evaluate,click,key}=driver;
  for (const nested of [false,true]) {
    const {value,index,steps}=await evaluate(nested=>{
      const list=document.querySelector('#queue');
      if (nested) {
        document.documentElement.dataset.motion='reduced';
        list.style.cssText='max-height:40vh;overflow:auto;scroll-padding-block:12px';
        window.scrollTo(0,0);
      }
      const rows=[...list.children], index=6;
      const pitch=rows[1].offsetTop-rows[0].offsetTop;
      const height=nested?list.clientHeight:innerHeight;
      if (list.scrollHeight<=height) throw Error('节目单未触发滚动');
      if (nested) list.scrollTop=rows[index-2].offsetTop-rows[0].offsetTop;
      else rows[index-2].scrollIntoView({block:'start',behavior:'instant'});
      return {value:rows[index].dataset.value,index,steps:Math.ceil(height/pitch)+1};
    },nested);
    const target='#queue [data-value="'+value+'"]';
    const position=()=>evaluate(nested=>nested?document.querySelector('#queue').scrollTop:scrollY,nested);
    const check=async expected=>{
      const state=await evaluate(async()=>{
        const list=document.querySelector('#queue');
        await Promise.allSettled(list.getAnimations({subtree:true}).map(a=>a.finished));
        const row=document.activeElement, r=row.getBoundingClientRect();
        const hit=y=>row.contains(document.elementFromPoint(r.x+r.width/2,y));
        return [row.dataset.value,[...list.children].indexOf(row),hit(r.top+1),hit(r.bottom-1)];
      });
      assert.deepEqual(state,[value,expected,true,true],nested?'U46 列表内排序回焦':'U46 整页排序回焦');
    };
    await click(target);
    const start=await position(), outer=await evaluate(()=>scrollY);
    await key('ArrowUp',38,1);
    await check(index-1);
    assert.equal(await position(),start,'U46 可见时不滚动');
    for (let i=0;i<2;i++) await key('ArrowUp',38,1);
    await check(index-3);
    assert(await position()<start,'U46 向上跨过滚动区边缘');

    await evaluate(nested=>{
      const list=document.querySelector('#queue');
      if (nested) list.scrollTop=list.scrollHeight;
      else list.lastElementChild.scrollIntoView({block:'end',behavior:'instant'});
    },nested);
    await reach(driver,'#undo');
    assert(!await evaluate(visible,target),'撤销前节目应已滚出视野');
    await click('#undo');
    assert(await evaluate(visible,target),'撤销跨屏后立即显示原节目');
    await check(index-2);
    const restored=await position();
    for (let i=0;i<steps;i++) await key('ArrowDown',40,1);
    await check(index-2+steps);
    assert(await position()>restored,'U46 向下跨过滚动区边缘');
    if (nested) assert.equal(await evaluate(()=>scrollY),outer,'U46 内部排序不挪动外层');
  }
}

async function longApproval(driver) {
  const {evaluate,click,until,key}=driver;
  const expected=await evaluate(()=>[...document.querySelectorAll('tbody tr')].map(row=>
    row.hasAttribute('data-complete')?0:row.hasAttribute('data-fail-once')?2:1));
  await click('thead input');
  const last='tbody tr:last-child input';
  await reach(driver,last);
  assert(await evaluate(s=>document.querySelector(s).checked,last),'核对全选是否包含末条合同');
  await click('#apply button');
  await until(()=>evaluate(()=>document.activeElement===document.querySelector('#retry button')),'列表末尾重试');
  assert(await evaluate(visible,'#retry button'));
  await key('Enter',13);
  await until(()=>evaluate(()=>document.activeElement.id==='result'),'重试后聚焦结果');
  assert(await evaluate(visible,'#result'));
  assert.deepEqual(await evaluate(()=>[...document.querySelectorAll('tbody tr[data-complete]')].map(row=>
    Number(row.dataset.attempts))),expected,'仅失败的合同提交两次');
  await click('button[type=reset]');
  await until(()=>evaluate(()=>!document.querySelector('#result').textContent),'滚回筛选区重置');
}
