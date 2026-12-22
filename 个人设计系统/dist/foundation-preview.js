import './feedback-preview.js';
/* Only specimen business actions live here; controls use the common runtime. */
document.querySelectorAll('[data-reference-copy]').forEach(button=>{
  button.addEventListener('click',()=>PersonalDesign.copy('从同一份基准取用结构、外观、交互与运动。',button));
});
document.querySelectorAll('[data-reference-feedback]').forEach(button=>{
  button.addEventListener('click',()=>{
    const host=button.closest('.pds-disclosure-content,.pds-reference-preview');
    host.querySelector('[data-reference-result]').textContent='操作已完成，动作入口保留。';
  });
});
document.querySelectorAll('[data-reference-context]').forEach(host=>{
  const input=host.querySelector('input'), clear=host.querySelector('[data-reference-clear]');
  const status=host.querySelector('[data-reference-context-status]');
  const update=()=>{
    PersonalDesign.setVisible(clear,input.value.length>0);
    status.textContent=input.value.length?'现在有清空对象。':'空值时没有清空动作。';
  };
  input.addEventListener('input',update);
  clear.addEventListener('click',()=>{input.focus();input.value='';update();});
  update();
});
PersonalDesign.mount(document);

// Explicit, non-destructive business handler for the human-readable confirmation specimen.
document.querySelectorAll('#reference-dialog').forEach(root=>root.addEventListener('pds:action',event=>{if(event.detail.action==='reference-confirm')event.detail.respondWith(Promise.resolve(true));}));

// The specimen reports which action was chosen; it never pretends to save external data.
document.querySelectorAll('[id^=reference-]').forEach(root=>{if(!root.matches('[data-pds-anchor],[data-pds-command],[data-pds-fab]'))return;root.addEventListener('pds:action',event=>{if(event.target!==root)return;event.detail.respondWith(Promise.resolve(true));const out=root.closest('.pds-reference-preview')?.querySelector('[data-reference-action-result]');if(out)out.textContent='已选择：'+event.detail.action;});});
// Real local specimen outcomes, deliberately not a claim of an external save.
document.querySelectorAll('[data-pds-swipe]').forEach(root=>root.addEventListener('pds:action',e=>{if(e.target===root&&e.detail.action==='delete')e.detail.respondWith(true);}));
document.querySelectorAll('[data-pds-refresh]').forEach(root=>root.addEventListener('pds:action',e=>{if(e.target!==root||e.detail.action!=='refresh')return;e.detail.respondWith(new Promise(resolve=>setTimeout(()=>{if(!e.detail.signal.aborted){root.querySelector('.pds-refresh-content').textContent='当前样例资料已重新载入。';resolve(true);}else resolve(false);},600)));}));
// Local reference data for loading and sticky actions; business controllers do not invent rows.
document.querySelectorAll('[data-pds-infinite]').forEach(root=>root.addEventListener('pds:action',e=>{if(e.target!==root||e.detail.action!=='load-more')return;const start=Number(e.detail.cursor)||5;const labels=['记录采用版本','核对来源','补充图片说明','复查滚动边界'];e.detail.respondWith(new Promise(resolve=>{const id=setTimeout(()=>{const items=labels.slice(start-5,start-3).map((label,i)=>({value:String(start+i+1),label}));resolve({items,cursor:String(start+items.length),done:start+items.length>=9});},650);e.detail.signal.addEventListener('abort',()=>{clearTimeout(id);resolve(false);},{once:true});}));}));
document.querySelectorAll('[data-pds-sticky]').forEach(root=>root.addEventListener('pds:action',e=>{if(e.target!==root)return;e.detail.respondWith(true);const out=root.closest('.pds-reference-preview')?.querySelector('[data-reference-scroll-result]');if(out){out.hidden=false;out.textContent='已选择示例动作：'+e.detail.action+'；未执行外部交易。';}}));

// A material deep link opens its existing disclosure ancestors, without changing material behavior.
function revealPageAnchor(){
 let target;try{target=document.getElementById(decodeURIComponent(location.hash.slice(1)));}catch{return;}
 if(!target)return;
 const parents=[];for(let node=target;node;node=node.parentElement)if(node.matches?.('details.pds-disclosure'))parents.unshift(node);
 const restore=[];
 parents.forEach(node=>{const body=node.querySelector(':scope > .pds-reveal-body');if(body){restore.push([body,body.style.transition]);body.style.transition='none';}PersonalDesign.get(node,'disclosure')?.setOpen(true,true);if(body)void body.offsetHeight;});
 requestAnimationFrame(()=>{target.scrollIntoView({block:'start',behavior:'instant'});restore.forEach(([body,transition])=>body.style.transition=transition);});
}
addEventListener('hashchange',revealPageAnchor);if(location.hash)revealPageAnchor();
