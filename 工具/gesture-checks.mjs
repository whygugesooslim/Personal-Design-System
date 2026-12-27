// Operate a delivered page. Assertions concern visible state, emitted actions and keyboard ownership.
import assert from 'node:assert/strict';
import { setTimeout as delay } from 'node:timers/promises';

export async function gestureChecks({evaluate, until, click, key, mouse}) {
  const center=selector=>evaluate(s=>{
    const r=document.querySelector(s).getBoundingClientRect();
    return {x:r.x+r.width/2,y:r.y+r.height/2};
  },selector);
  await evaluate(async()=>{
    const entry=new URL('design/index.js',location.href);
    const {mount}=await import(entry);
    mount(document);
    const host=document.body;
    host.dataset.actions=host.dataset.escapes=0;
    host.addEventListener('pds:action',e=>{
      host.dataset.actions++;
      e.detail.respondWith(true);
    });
    host.addEventListener('keydown',e=>{
      if (e.key==='Escape' && !e.defaultPrevented) host.dataset.escapes++;
    });
  });

  const trigger='[data-anchor-trigger]', point=await center(trigger);
  const expanded=()=>evaluate(()=>document.querySelector('[data-anchor-trigger]').ariaExpanded==='true');
  const actions=()=>evaluate(()=>Number(document.body.dataset.actions));
  await mouse('mousePressed',point);
  await until(expanded,'U04 长按菜单');
  // Stay pressed beyond the interval that guards opening. Release must start its own interval.
  await delay(480);
  await mouse('mouseReleased',point);
  await click('[data-pds-action]');
  assert.equal(await actions(),0,'U04 松手后误触发动作');
  assert(await expanded(),'U04 保护期内菜单应保留');
  await delay(380);
  await click('[data-pds-action]');
  assert.equal(await actions(),1,'U04 保护期后应只执行一次');
  await until(async()=>!(await expanded()),'U04 执行后退出');
  await mouse('mousePressed',point);
  await evaluate(()=>document.querySelector('[data-anchor-trigger]').dispatchEvent(
    new PointerEvent('pointercancel',{bubbles:true,pointerId:1})));
  await delay(590);
  assert(!(await expanded()),'U04 取消后仍打开');
  await mouse('mouseReleased',point);

  const swipe=()=>evaluate(()=>[document.querySelector('.pds-swipe-content').ariaExpanded,
    Number(document.body.dataset.escapes)]);
  await evaluate(()=>document.querySelector('.pds-swipe-content').focus());
  await key('Escape',27);
  assert.deepEqual(await swipe(),['false',1],'U11 空闲 Esc 应交还宿主');
  await key('ArrowLeft',37);
  assert.deepEqual(await swipe(),['true',1],'U11 展开删除操作');
  await key('Escape',27);
  assert.deepEqual(await swipe(),['false',1],'U11 已展开时仅收起当前行');

  const row=value=>'.pds-reorder-item[data-value="'+value+'"]';
  const order=()=>evaluate(()=>[...document.querySelectorAll('.pds-reorder-item')].map(n=>n.dataset.value).join(''));
  const focused=selector=>evaluate(s=>document.activeElement===document.querySelector(s),selector);
  await click(row('a'));
  await click(row('d'));
  assert(await focused(row('d')),'U46 点击未聚焦第四行');
  await key('ArrowUp',38,1);
  assert.equal(await order(),'abdc','U46 键盘移动了错误的对象');
  assert(await focused(row('d')),'U46 键盘排序后焦点丢失');
  await click('#lock');
  await key('ArrowDown',40,1);
  assert.equal(await order(),'abdc','U46 行内按钮不参与排序');
  assert(await focused('#lock'),'U46 行内按钮失焦');
  await evaluate(async()=>{
    const list=document.querySelector('[data-pds-reorder]');
    await Promise.allSettled(list.getAnimations({subtree:true}).map(animation=>animation.finished));
  });
  const start=await center(row('c')), end=await center(row('a'));
  end.y-=8;
  for (const owner of ['#lock',trigger]) {
    await evaluate(s=>document.querySelector(s).focus(),owner);
    await mouse('mousePressed',start);
    await mouse('mouseMoved',end);
    assert(await evaluate(()=>!!document.querySelector('[data-dragging]')),'U46 指针拖动未开始');
    await key('Escape',27);
    await mouse('mouseReleased',end);
    assert.equal(await order(),'abdc','U46 取消后应保留原顺序');
    assert(await focused(owner),'U46 取消时应保留原焦点');
  }
  await mouse('mousePressed',start);
  await mouse('mouseMoved',end);
  await mouse('mouseReleased',end);
  assert.equal(await order(),'cabd','U46 指针排序未提交');
  assert(await focused(row('c')),'U46 拖动排序后焦点丢失');
}

// A focused row can be completely outside the viewport after an animated move.
export async function reorderVisibility({evaluate,viewport,click,key}) {
  await viewport(640,400);
  for (const nested of [false,true]) {
    const start=await evaluate(async nested=>{
      const list=document.querySelector('[data-pds-reorder]');
      await Promise.allSettled(list.getAnimations({subtree:true}).map(a=>a.finished));
      document.body.replaceChildren(list);
      document.body.style.cssText='margin:0;padding:420px 32px';
      for (const row of list.children) row.style.height='76px';
      if (nested) {
        document.documentElement.dataset.motion='reduced';
        list.style.cssText='height:200px;overflow:auto;padding:8px;scroll-padding-block:12px';
        list.scrollTop=list.scrollHeight;
      }
      const last=list.lastElementChild;
      window.scrollBy(0,last.getBoundingClientRect().top-166);
      return {value:last.dataset.value,scroll:scrollY};
    },nested);
    await click('[data-pds-reorder] > :last-child');
    const visible=async index=>{
      const state=await evaluate(async()=>{
        const list=document.querySelector('[data-pds-reorder]');
        await Promise.allSettled(list.getAnimations({subtree:true}).map(a=>a.finished));
        const row=document.activeElement, r=row.getBoundingClientRect();
        const hit=y=>row.contains(document.elementFromPoint(r.x+r.width/2,y));
        return [row.dataset.value,[...list.children].indexOf(row),hit(r.top+1),hit(r.bottom-1)];
      });
      assert.deepEqual(state,[start.value,index,true,true],nested?'U46 列表内滚动':'U46 整页滚动');
    };
    await key('ArrowUp',38,1);
    await visible(2);
    assert.equal(await evaluate(()=>scrollY),start.scroll,'U46 可见时不滚动页面');
    for (let i=0;i<2;i++) await key('ArrowUp',38,1);
    await visible(0);
    for (let i=0;i<3;i++) await key('ArrowDown',40,1);
    await visible(3);
    if (nested) assert.equal(await evaluate(()=>scrollY),start.scroll,'U46 内部排序不挪动外层');
  }
}
