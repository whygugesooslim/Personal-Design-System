import {mount} from '../design/index.js';

const cases=JSON.parse(document.getElementById('comparison-data').textContent);
const select=document.getElementById('case'),original=document.getElementById('original'),redesign=document.getElementById('redesign');
const grid=document.querySelector('.pds-compare-grid'),views=document.querySelector('[aria-label="对照视图"]');
const params=new URLSearchParams(location.search),positions=new Map(),narrow=matchMedia('(max-width:760px)');
let chosen=cases.some(c=>c.number===Number(params.get('case')))?String(Number(params.get('case'))).padStart(2,'0'):'01';
let currentReady=false;
let explicitView=['original','redesign','both'].includes(params.get('view')),view=explicitView?params.get('view'):(narrow.matches?'redesign':'both');
for(const item of cases){const option=document.createElement('option');option.value=String(item.number).padStart(2,'0');option.textContent=option.value+' '+item.name;select.append(option);}
function url(){const value=new URL(location.href);value.searchParams.set('case',chosen);if(explicitView)value.searchParams.set('view',view);else value.searchParams.delete('view');history.replaceState(null,'',value);}
function remember(){
 const current=positions.get(chosen)||{};
 for(const [key,frame] of [['original',original],['redesign',redesign]])if(frame.dataset.case===chosen&&!frame.closest('[hidden]')){
  const w=frame.contentWindow;if(key==='redesign'&&frame.dataset.loadedCase!==chosen)continue;if(w?.document.readyState==='complete')current[key]={x:w.scrollX,y:w.scrollY};
 }
 positions.set(chosen,current);
}
function locateOriginal(){
 const doc=original.contentDocument;if(!doc||original.closest('[hidden]'))return;
 const cell=[...doc.querySelectorAll('.cell')].find(el=>el.querySelector('.idx')?.textContent.trim()===chosen);if(!cell)return;
 cell.classList.remove('pre');const saved=positions.get(chosen)?.original;
 const top=cell.getBoundingClientRect().top+original.contentWindow.scrollY-80;
 original.contentWindow.scrollTo({left:saved?.x||0,top:saved?.y??Math.max(0,top),behavior:'instant'});original.dataset.case=chosen;
}
function restoreCurrent(){
 if(redesign.dataset.loadedCase!==chosen||redesign.closest('[hidden]'))return;
 const saved=positions.get(chosen)?.redesign;redesign.contentWindow.scrollTo({left:saved?.x||0,top:saved?.y||0,behavior:'instant'});
}
function size(){document.documentElement.style.setProperty('--pds-compare-top',Math.ceil(document.querySelector('.pds-comparison-header').getBoundingClientRect().bottom+48)+'px');}
function paintView(){
 for(const pane of document.querySelectorAll('[data-compare-pane]'))pane.hidden=view!=='both'&&pane.dataset.comparePane!==view;
 grid.toggleAttribute('data-single',view!=='both');document.body.dataset.view=view;
 locateOriginal();requestAnimationFrame(()=>{restoreCurrent();size();});url();
}
function requestCurrent(){if(currentReady)redesign.contentWindow.postMessage({type:'pds:compare-case',case:chosen},location.origin);}
function show(){select.value=chosen;url();locateOriginal();redesign.dataset.case=chosen;if(!redesign.hasAttribute('src'))redesign.src='index.html?embed=1&case='+chosen;else requestCurrent();}
for(const b of views.querySelectorAll('button'))b.setAttribute('aria-checked',String(b.dataset.value===view));
mount(document);
views.addEventListener('pds:select',e=>{remember();view=e.detail.value;explicitView=true;paintView();});
select.addEventListener('change',()=>{remember();chosen=select.value;show();});
original.addEventListener('load',locateOriginal);redesign.addEventListener('load',()=>{currentReady=true;requestCurrent();});
addEventListener('message',event=>{if(event.source===redesign.contentWindow&&event.origin===location.origin&&event.data?.type==='pds:compare-ready'&&event.data.case===chosen){redesign.dataset.loadedCase=chosen;restoreCurrent();}});
narrow.addEventListener('change',()=>{if(!explicitView){remember();view=narrow.matches?'redesign':'both';PersonalDesign.get(views,'selection').select(view,false,false);paintView();}size();});
const observer=new ResizeObserver(size);observer.observe(document.querySelector('.pds-comparison-header'));addEventListener('pagehide',()=>observer.disconnect(),{once:true});
addEventListener('pageshow',()=>{observer.observe(document.querySelector('.pds-comparison-header'));size();});
original.src='../demos.html';paintView();show();
