// Run against 工具/preview.py. Only Node and an installed Chromium browser are needed.
import assert from 'node:assert/strict';
import { reactFixture, exerciseHost } from './host-fixture.mjs';
import { gestureChecks } from './gesture-checks.mjs';
import { installMaterialChecks, feedbackChecks } from './material-checks.mjs';
import { controlChecks } from './control-checks.mjs';
import { surfaceChecks } from './surface-checks.mjs';
import { scrollChecks } from './scroll-checks.mjs';
import { views, desktops, hdSplit, reach, serveFiles, measureColumns, viewChecks, fitChecks, ticketExportChecks } from './browser-workflows.mjs';
import { spawn, execFileSync } from 'node:child_process';
import { once } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';
import { exampleChecks } from './example-checks.mjs';
import { setTimeout as delay } from 'node:timers/promises';

const lab = '动效演示台-v1';
const base = '个人设计系统';
const pages = {
  handbook: base + '/index.html',
  reference: base + '/design/reference.html',
  gallery: lab + '/index.html',
  catalog: lab + '/design/reference.html',
  comparison: lab + '/comparison.html'
};
const site = JSON.parse(fs.readFileSync(base + '/source/site-navigation.json', 'utf8'));
for (const { folder } of Object.values(site.samples)) {
  if (folder) pages[folder.slice(0, 2)] = '整页样板/' + folder + '/index.html';
}
const react = process.argv.slice(2).includes('react');
const selected = process.argv.slice(2).filter(name => name !== 'react');
if (selected.includes('all')) selected.splice(0, selected.length, ...Object.keys(pages));
assert(
  (react || selected.length) && selected.every(k => Object.hasOwn(pages, k)),
  '需要指定预览页：' + Object.keys(pages).join(' ') + ' 或 all'
);
const preview = JSON.parse(execFileSync('python3', ['-B', '工具/preview.py', 'status'], { encoding: 'utf8' }));
assert(preview.running, '请先开启本库的本机预览');
const url = preview.origin;
const executable =
  process.env.PDS_BROWSER ||
  (process.platform === 'darwin'
    ? '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'
    : 'google-chrome');
const work = path.resolve('tmp/work');
for (const dir of [path.dirname(work), work]) {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir);
  assert.equal(fs.realpathSync(dir), dir);
}
const profile = fs.mkdtempSync(path.join(work, 'smoke-'));
const chrome = spawn(
  executable,
  [
    '--headless=new',
    '--remote-debugging-pipe',
    '--disable-background-networking',
    '--disable-sync',
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-extensions',
    '--user-data-dir=' + profile,
    'about:blank'
  ],
  { stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe'] }
);
const errors = [];
const verified = new Set();
let sessionId,
  seq = 0,
  tail = '',
  log = '';
const pending = new Map();
chrome.stderr.setEncoding('utf8').on('data', s => {
  log = (log + s).slice(-500);
});
function fail(error) {
  for (const callback of pending.values()) callback({ error });
  pending.clear();
}
chrome.on('error', fail);
chrome.on('exit', () => fail(new Error('Browser closed. ' + log)));
chrome.stdio[3].on('error', fail);
chrome.stdio[4].setEncoding('utf8').on('data', chunk => {
  const packets = (tail + chunk).split('\0');
  tail = packets.pop();
  for (const line of packets) {
    if (!line) continue;
    const { id, method, params, ...reply } = JSON.parse(line);
    if (id) {
      pending.get(id)?.(reply);
      pending.delete(id);
    }
    if (method === 'Runtime.exceptionThrown')
      errors.push(params.exceptionDetails.exception?.description || params.exceptionDetails.text);
    if (method === 'Runtime.consoleAPICalled' && params.type === 'error')
      errors.push(params.args.map(a => a.description ?? a.value).join(' '));
    if (
      method === 'Log.entryAdded' &&
      params.entry.level === 'error' &&
      !params.entry.url?.endsWith('/favicon.ico')
    )
      errors.push(params.entry.text + ' ' + (params.entry.url || '').slice(0, 130));
  }
});
function send(method, params = {}, sid = sessionId, timeout = 12000) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(Error(method + ' timeout. ' + log));
    }, timeout);
    pending.set(id, ({ result, error }) => {
      clearTimeout(timer);
      if (error) reject(new Error(method + ': ' + error.message));
      else resolve(result);
    });
    chrome.stdio[3].write(JSON.stringify({ id, method, params, sessionId: sid ?? undefined }) + '\0');
  });
}
async function evaluate(fn, ...args) {
  const expression = '(' + fn.toString() + ')(...' + JSON.stringify(args) + ')';
  const { result, exceptionDetails } = await send('Runtime.evaluate', {
    expression,
    awaitPromise: true,
    returnByValue: true
  });
  if (exceptionDetails) throw Error(exceptionDetails.exception?.description || exceptionDetails.text);
  return result.value;
}
async function until(check, label) {
  const end = Date.now() + 8000;
  while (Date.now() < end) {
    if (await check()) return;
    assert.deepEqual(errors, []);
    await delay(90);
  }
  throw Error('等待超时 ' + label);
}

async function viewport({width,height,deviceScaleFactor}=views.desktop) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor, mobile: false });
  await evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true)))));
}

const mouse=(type,point)=>send('Input.dispatchMouseEvent',{type,...point,button:'left',
  buttons:type==='mouseReleased'?0:1,clickCount:1});

async function click(selector) {
  const point = await evaluate(s => {
    const el = document.querySelector(s), r = el.getBoundingClientRect();
    const x = r.x + r.width / 2, y = r.y + r.height / 2;
    return el.contains(document.elementFromPoint(x, y)) ? { x, y } : null;
  }, selector);
  assert(point, '无法点击 ' + selector);
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased'])
    await send('Input.dispatchMouseEvent', { type, ...point, button: 'left', clickCount: 1 });
}

async function key(code, windowsVirtualKeyCode, modifiers = 0) {
  for (const type of ['keyDown', 'keyUp'])
    await send('Input.dispatchKeyEvent', { type, key: code, code, windowsVirtualKeyCode, modifiers,
      ...(code==='Enter' && type==='keyDown' ? {text:'\r'} : {}) });
}

// Exercise the detectors on counterexamples. A real page warning never fails the smoke test.
async function layoutAdvice(ids) {
  const sample = only => evaluate(async wanted => {
    const host = document.createElement('div');
    host.style.cssText='position:fixed;top:20px;left:20px;background:white;width:940px';
    document.querySelector('.pds[data-pds-project]').append(host);
    const result = {};
    function probe(id, html) {
      host.innerHTML = html;
      const r = PersonalDesign.checkGeometry(host, [id]);
      if (r.issues.length || r.pending.length || r.warnings.some(w => w.id !== id))
        throw Error(id + ' 布局建议干扰其他检查');
      return r.warnings.length;
    }
    try {
      if (wanted.includes('U39')) {
        host.innerHTML = '<div class="pds-columns"><aside data-pds-sidebar style="width:var(--pds-rail-choice,min-content)">目录</aside><main>正文</main></div>';
        PersonalDesign.mount(host);
        try {
          const side = host.querySelector('aside');
          const issues = () => PersonalDesign.checkGeometry(host,['U39']).issues.length;
          result.rail = [issues()];
          side.querySelector('.pds-splitter').style.pointerEvents = 'none';
          result.rail.push(issues());
        } finally { PersonalDesign.destroy(host); }
      }
      if (wanted.includes('U41')) {
        const art = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 40"><path style="fill:orange" d="M0 40L40 0l40 40z"/></svg>';
        const check = () => PersonalDesign.checkGeometry(host,['U41']);
        host.innerHTML = '<figure style="width:120px">' + art + '<img alt="山景"></figure>';
        const photo = host.querySelector('img'), figure = photo.parentElement;
        photo.src = 'data:image/svg+xml,' + encodeURIComponent(art);
        await photo.decode();
        result.images = [check().warnings.length];
        photo.style.filter = 'grayscale(100%)';
        result.images.push(check().warnings.length);
        photo.style.filter = '';
        figure.style.filter = 'saturate(0%)';
        const filtered = check();
        result.images.push(filtered.warnings.length,filtered.issues.length);
        host.innerHTML = '<figure style="filter:grayscale(1)">' + art + '<figcaption>黑白作品</figcaption></figure>' +
          '<button disabled>' + art + '</button><svg fill="currentColor"><path d="M0 0h8v8z"/></svg>';
        const skipped = check();
        result.excluded = [skipped.checked,skipped.matched.length,skipped.warnings.length];
      }
      if (wanted.includes('U49')) {
        const wide = '<div style="width:800px">表格明细</div>';
        const panel = (body, css = '', display = 'grid', main = wide) => probe('U49',
          '<div style="display:'+display+';grid-template-columns:2fr 1fr"><section style="height:640px;min-width:0;overflow:auto">'+main+'</section>' +
          '<aside style="'+css+'">'+body+'</aside></div>');
        result.panel = [panel('详情'),panel('<canvas width="280" height="580"></canvas>'),
          panel('<section style="background:white">内容</section>'.repeat(2),'background:transparent'),
          panel('摘要','position:absolute'),panel('摘要','','block'),
          panel('<canvas width="200" height="280"></canvas>'),
          panel('摘要','','grid','三条记录均可见'),
          panel('摘要','','grid','<div class="pds-reading">'+wide+'</div>'),
          panel('摘要','','grid','<div data-pds-photo-grid>'+wide+'</div>'),
          panel('摘要','','grid','<div aria-busy="true">'+wide+'</div>'),
          panel('摘要','','grid','<div class="pds-title" style="width:60px">跨门店月度结算数据</div>'),
          panel('摘要','','grid','<ul>'+('<li style="height:120px">记录</li>').repeat(9)+'</ul>'),
          panel('摘要','','grid','<div class="pds-empty-state">暂无数据</div>'),
          panel('摘要','','grid','<div class="pds-reading">说明</div><div class="pds-table-wrap">'+wide+'</div>')];
        host.style.top = 'calc(100vh - 120px)';
        result.panel.push(panel('刚进入视口'));
        host.style.top = '20px';
      }
      if (wanted.includes('U50')) {
        const list = (css,count=3) => probe('U50','<ul>'+('<li style="'+css+'">记录</li>').repeat(count)+'</ul>');
        const detail = font => probe('U50','<div role="dialog" style="width:320px;height:220px"><dl>'+
          ('<dt>地点</dt><dd style="font-size:'+font+'px">放映厅</dd>').repeat(3)+'</dl></div>');
        const toolbar = gap => probe('U50','<div role="toolbar" style="display:grid;gap:'+gap+'px">'+
          '<div><button>一</button><button>二</button></div>'.repeat(2)+'</div>');
        const stage = (parent='', css='height:230px', kind='loading-button') => probe('U50',
          '<div class="'+parent+'"><div data-pds-feedback="'+kind+'"><div class="pds-feedback" '+
          'style="display:grid;place-items:center;background:var(--pds-stage);border:1px solid #ddd;'+css+'">'+
          '<button style="height:42px">导出</button></div></div></div>');
        result.stage=[stage(),stage('pds-demo'),stage('pds-material-reference'),stage('','height:42px'),
          stage('','height:230px;border:none'),stage('',undefined,'skeleton')];
        result.spacedLists = [list('height:160px'),list('height:160px',10)];
        result.density = [list('font-size:11px'),list('font-size:15px'),
          detail(11),detail(16),toolbar(2),toolbar(14)];
      }
      if (wanted.includes('U51')) {
        const nav = (style,cls='') => probe('U51',
          '<style>#probe-nav button{display:block;position:relative;width:200px;height:42px;border:0;background:white;transition:none}'+
          '#probe-nav .stripe::before{content:"";position:absolute;left:0;top:8px;width:3px;height:26px;background:#444}</style>'+
          '<nav id="probe-nav"><button aria-current="page" class="'+cls+'" style="'+style+'">当前</button><button>其他</button></nav>');
        const fill = 'background:#e5d3bf;';
        result.nav = [nav(fill,'stripe'),nav(fill),nav(fill+'box-shadow:inset 3px 0 #333'),nav('','stripe')];
        host.innerHTML = '<table class="pds-table"><tbody><tr aria-current="true"><td><input type="checkbox"></td></tr></tbody></table>';
        const mark = () => !['none','normal'].includes(getComputedStyle(host.querySelector('td'),'::before').content);
        result.single = mark();
        host.querySelector('input').checked = true;
        result.mixed = mark();
      }
      return result;
    } finally {
      host.remove();
    }
  }, only);
  const r = await sample(ids);
  if (ids.includes('U39')) assert.deepEqual(r.rail,[0,1],'U39 保留自定宽度，检查拖动边界');
  if (ids.includes('U41')) {
    assert.deepEqual(r.images,[0,1,2,0],'U41 内容图及上层容器完全去色只提醒');
    assert.deepEqual(r.excluded,[0,0,0],'U41 黑白作品、禁用态和图标不计入实测');
  }
  if (ids.includes('U49')) assert.deepEqual(r.panel,[1,0,0,0,0,1,0,0,0,0,1,0,0,1,0],'U49');
  if (ids.includes('U50')) {
    assert.deepEqual(r.stage,[1,0,0,0,0,0],'U50 演示区');
    assert.deepEqual(r.spacedLists,[0,0],'U50 列表增加到需要滚动时仍可保留原有间距');
    assert.deepEqual(r.density,[1,0,1,0,1,0],'U50 字号和筛选分组');
  }
  if (ids.includes('U51')) {
    assert.deepEqual(r.nav,[1,0,1,0],'U51');
    assert.deepEqual([r.single,r.mixed],[false,true],'U51 当前与批选');
    try {
      await send('Emulation.setEmulatedMedia', { features: [{name:'forced-colors',value:'active'}] });
      const high = await sample(['U51']);
      assert.deepEqual([high.nav,high.single],[[0,0,0,0],true],'U51 强制配色');
    } finally {
      await send('Emulation.setEmulatedMedia', { features: [] });
    }
  }
}

async function selectionProbes() {
  const results = await evaluate(() => {
    const form = document.createElement('form');
    form.style.cssText = 'position:fixed;top:120px;left:160px;z-index:9999;width:340px';
    form.innerHTML = '<div class="pds-tabs" data-pds-selection="tabs"><button type="button" aria-selected="true">发放</button>' +
      '<button type="button">素材</button><i data-indicator></i></div><table><tbody><tr><td></td></tr></tbody></table>';
    const cell = form.querySelector('td'), row = cell.parentElement;
    const wrap = document.createElement('span');
    wrap.className = 'pds-select-wrap';
    const field = document.createElement('select');
    field.name = 'progress';
    field.add(new Option('未发放', '0', true, true));
    field.add(new Option('不可选', '1'));
    field.add(new Option('已收回', '2'));
    field.options[1].disabled = true;
    cell.append(field);
    document.body.append(form);
    const issues = id => PersonalDesign.checkGeometry(form, [id]).issues.length;
    try {
      const native = issues('U28');
      field.className = 'pds-select';
      wrap.append(field, document.querySelector('#store + .pds-select-chevron').cloneNode(true));
      cell.append(wrap);
      PersonalDesign.mount(form);
      const line = form.querySelector('[data-indicator]');
      line.getAnimations().forEach(a => a.finish());
      const tabs = issues('U27');
      form.querySelector('button').dataset.pdsSweep = '';
      const sweep = issues('U27');
      line.remove();
      const missing = issues('U27');
      form.querySelector('.pds-tabs').append(line);
      delete form.querySelector('button').dataset.pdsSweep;
      const icon = wrap.querySelector('svg');
      icon.style.insetInlineEnd = '0px';
      const flush = issues('U28');
      icon.style.removeProperty('inset-inline-end');
      for (const node of [wrap, field])
        node.style.cssText = 'transition:none;border:0;box-shadow:none;background:#f8f5f1';
      row.style.background = '#f8f5f1';
      const merged = issues('U28');
      field.style.border = '1px solid #947b6b';
      const restored = issues('U28');
      icon.style.transition = 'none';
      const frozen = issues('U28');
      icon.style.removeProperty('transition');
      const events = [];
      for (const type of ['input', 'change']) field.addEventListener(type, () => events.push(type));
      const press = key => field.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
      press('Enter');
      // Settle each end explicitly. A working transition alone does not prove the arrow turns.
      const settle = () => {
        icon.getAnimations().forEach(a => a.finish());
        return issues('U28');
      };
      const up = settle();
      icon.style.transform = 'none';
      const wrong = settle();
      icon.style.removeProperty('transform');
      const recovered = settle();
      press('ArrowDown');
      press('Enter');
      const down = settle();
      if ([frozen, up, wrong, recovered, down].join() !== '1,0,1,0,0')
        throw Error('U28 下拉箭头正反例 ' + [frozen, up, wrong, recovered, down]);
      const value = new FormData(form).get('progress');
      form.reset();
      PersonalDesign.destroy(form);
      const clean = !wrap.querySelector('[data-anchor-panel]') && !field.hasAttribute('aria-expanded');
      PersonalDesign.mount(form);
      return [native, tabs, sweep, missing, flush, merged, restored, value, field.value, events, clean,
        wrap.querySelectorAll('[data-anchor-panel]').length];
    } finally {
      PersonalDesign.destroy(form);
      form.remove();
    }
  });
  assert.deepEqual(results, [1, 0, 1, 1, 1, 1, 0, '2', '0', ['input', 'change'], true, 1],
    'U27/U28 指示线、箭头、行背景、表单事件或卸载恢复');
}

async function selectChecks(name) {
  // Hidden controls must be exercised through their actual callers.
  const groups = {
    '02': [
      ['#create [data-overlay-trigger]', ['new-site', 'new-area', 'new-worker']],
      ['#filters [data-overlay-trigger]', ['owner-filter', 'area-filter', 'site-filter']],
      ['#reassign', ['who']]
    ],
    gallery: [['#compare-open', ['pair-0', 'pair-1']]],
    '05': [[null, ['store', 'month']]],
    '06': [[null, ['family', 'weight']]]
  };
  for (const [show, fields] of groups[name] || []) {
    if (show) {
      await click(show);
      await until(() => evaluate(id => {
        const field = document.getElementById(id);
        return field.offsetHeight && !field.closest('[inert]') &&
          !field.closest('[data-pds-overlay]')?.getAnimations({ subtree: true }).some(a => a.playState === 'running');
      }, fields[0]), '打开 ' + show);
    }
    for (const id of fields) {
      const initial = await evaluate(id => document.getElementById(id).value, id);
      await click('#' + id);
      await until(() => evaluate(id => {
        const field = document.getElementById(id), wrap = field.parentElement;
        const panel = document.getElementById(field.getAttribute('aria-controls'));
        const item = document.getElementById(field.getAttribute('aria-activedescendant'));
        if (!panel || panel.hidden || !item || panel.getAnimations().length) return false;
        const icon = wrap.querySelector('.pds-select-chevron');
        const a = field.getBoundingClientRect(), b = icon.getBoundingClientRect();
        const r = panel.getBoundingClientRect(), c = item.getBoundingClientRect();
        const report = PersonalDesign.checkGeometry(wrap, ['U02', 'U28']);
        return document.activeElement === field && field.getAttribute('aria-expanded') === 'true' &&
          item.textContent === field.selectedOptions[0].label && Math.abs(a.right - b.right - 12) < 1 &&
          new DOMMatrixReadOnly(getComputedStyle(icon).transform).a < -.999 &&
          r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight &&
          c.top >= r.top && c.bottom <= r.bottom && !report.pending.length && !report.issues.length;
      }, id), 'U28 展开与定位 ' + id);
      await key('End', 35);
      await key('Escape', 27);
      await until(() => evaluate((id, initial) => {
        const field = document.getElementById(id);
        const icon = field.parentElement.querySelector('.pds-select-chevron');
        return field.value === initial && field.getAttribute('aria-expanded') === 'false' &&
          !icon.getAnimations().length && getComputedStyle(icon).transform === 'none' &&
          document.activeElement === field && field.offsetHeight && !field.closest('[inert]');
      }, id, initial), 'U28 退出菜单误提交或关闭了所在页面 ' + id);
    }
    if (show) {
      if (name === 'gallery') await click('#compare-close');
      else await key('Escape', 27);
      await until(() => evaluate(id => !document.getElementById(id).offsetHeight, fields[0]), '关闭 ' + show);
    }
  }
}

async function foundationControls() {
  async function show(id) {
    await evaluate(hash => { location.hash = hash; }, id);
    await until(() => evaluate(hash => !!document.getElementById(hash)?.offsetHeight, id), id);
  }
  await show('foundation-group-controls');
  const fields = await evaluate(() => {
    const host = document.querySelector('.ref-fields');
    const input = host.querySelector('input.pds-input'), slider = host.querySelector('[type=range]');
    slider.focus();
    return [input.offsetHeight, host.querySelector('.pds-search').offsetHeight, slider.offsetHeight,
      !!input.labels[0], getComputedStyle(host.querySelector('textarea')).resize, slider.valueAsNumber];
  });
  assert.deepEqual(fields, [42,42,42,true,'vertical',40]);
  const sizes = await evaluate(() => {
    const button = document.createElement('button');
    button.className = 'pds-button';
    button.textContent = '复制';
    document.querySelector('.ref-fields').append(button);
    try {
      const measure = () => {
        const report = PersonalDesign.checkGeometry(button, ['U32','U12']);
        return [report.matched, report.issues.map(item => item.id)];
      };
      const normal = measure();
      button.style.blockSize = '80px';
      const changed = measure();
      button.style.display = 'none';
      return [normal, changed, measure()];
    } finally {
      button.remove();
    }
  });
  assert.deepEqual(sizes, [[['U32'],[]],[['U32'],['U32']],[[],[]]], 'U32 实际外高与未命中目标');
  await key('ArrowRight',39);
  assert.equal(await evaluate(() => document.querySelector('.ref-fields [type=range]').valueAsNumber),41);
  await show('ref-select');
  await evaluate(() => document.querySelector('.pds-radio :checked').focus());
  await key('ArrowRight',39);
  assert.equal(await evaluate(() => document.querySelector('.pds-radio :checked').value),'每日汇总');
  await key('ArrowRight',39);
  assert.equal(await evaluate(() => document.querySelector('.pds-radio :checked').value),'实时');
  await show('reference-directory');
  const states = await evaluate(() => {
    const root = document.querySelector('#reference-directory'), q = s => root.querySelector(s);
    const visible = () => root.querySelectorAll('[data-category]:not([hidden])').length;
    const search = q('input[type=search]');
    const results = [visible()];
    q('[data-list-page="1"] a').click();
    results.push(!q('[data-list-page="2"]').hidden, root.contains(document.activeElement));
    q('[data-value=controls]').click();
    search.value='radio';
    search.dispatchEvent(new Event('input',{bubbles:true}));
    results.push(visible(),q('[data-category]:not([hidden]) a')?.hash);
    search.value='查无此项';
    search.dispatchEvent(new Event('input',{bubbles:true}));
    results.push(visible(),!q('[data-no-results]').hidden);
    q('[data-no-results] a').click();
    results.push(visible(),search.value,document.activeElement===search,q('[aria-selected=true]').dataset.value);
    return results;
  });
  assert.deepEqual(states,[5,true,true,1,'#foundation-selection',0,true,5,'',true,'all'],'基础材料分页、查询和恢复');
}


async function columnExample(server,files) {
  const cli = '.agents/skills/personal-frontend/scripts/pds.py';
  const {example}=JSON.parse(execFileSync('python3',['-B',cli,'describe','page-layouts','--example']));
  const id='alpha';
  const target=new URL('/'+id+'.html',url);
  target.port=server.address().port;
  const href=target.href;
  files.set('/'+id+'.html',{type:'text/html',data:'<!doctype html><meta charset=utf-8><link rel=icon href="data:,">'+
    '<link rel=stylesheet href="/'+id+'/design/index.css"><body style="margin:0" class="pds" data-pds-project="'+id+'">'+example});
  await viewport();
  await send('Page.navigate',{url:href});
  await until(()=>evaluate(target=>location.href===target && document.readyState==='complete',href),'嵌入布局');
  const metrics=await evaluate(measureColumns,id);
  await viewChecks(evaluate,id);
  await fitChecks({evaluate,viewport,click,until},id);
  await resizeSide('aside[data-pds-side=right]',true,true);
  await viewport(views.split);
  await evaluate(()=>document.querySelector('.pds-columns').style.width='100%');
  await resizeSide('aside[data-pds-sidebar=articles]',false,true);
  await click('main .pds-button');
  assert(await evaluate(()=>location.hash==='#notes' && document.documentElement.scrollWidth<=innerWidth+1));
  console.log('U39',id,metrics);
}

async function toastChecks(server,files) {
  const markup=JSON.parse(execFileSync('python3',['-B','.agents/skills/personal-frontend/scripts/pds.py',
    'describe','09','--example'])).example;
  files.set('/toast.html',{type:'text/html',data:'<!doctype html><meta charset=utf-8><link rel=icon href="data:,">'+
    '<link rel=stylesheet href="/toast/design/index.css"><body class="pds" data-pds-project="toast">'+markup});
  const target=new URL('/toast.html',url);
  target.port=server.address().port;
  await send('Page.navigate',{url:target.href});
  await until(()=>evaluate(href=>location.href===href && document.readyState==='complete',target.href),'轻提示项目');
  const result=await evaluate(async()=>{
    const name='/toast/design/index.js';
    const {PersonalDesign:api,mount,destroy}=await import(name);
    const errors=[], check=(ok,label)=>{if(!ok)errors.push(label);};
    // These registration slots must still be free in a toast-only delivery.
    for (const kind of ['command','lightbox','fab']) {
      try { api.register(kind,'[data-unused]',()=>({})); } catch { errors.push(kind); }
    }
    const first=document.querySelector('[data-pds-toast]'), second=first.cloneNode(true);
    second.id='second';
    document.body.append(second);
    mount(document.body);
    const a=api.get(first,'toast'),b=api.get(second,'toast');
    const surface=root=>root.querySelector('[data-toast-surface]');
    const bar=root=>root.querySelector('.pds-toast-progress');
    const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
    a.show('第一份',{duration:0});
    b.show('第二份',{duration:1000});
    check(parseFloat(surface(first).style.bottom)>=surface(second).offsetHeight+24,'堆叠');
    check(bar(first).hidden && !bar(second).hidden && bar(second).getAnimations().length===1,'倒计时');
    b.show('取消旧倒计时',{duration:30});
    b.show('替换后的消息',{duration:0});
    await wait(80);
    check(b.getOpen() && bar(second).hidden && !bar(second).getAnimations().length,'取消旧任务');
    b.close();
    check(!b.getOpen() && surface(first).style.bottom==='16px','恢复位置');
    a.show('正在计时',{duration:3000});
    document.documentElement.dataset.motion='reduced';
    await wait(0);
    check(bar(first).hidden && !bar(first).getAnimations().length,'动态减少动效');
    b.show('短暂结果',{duration:50});
    await wait(100);
    check(!b.getOpen() && surface(second).hidden && a.getOpen(),'自动退出');
    destroy(first);
    check(!api.get(first,'toast') && !a.show('旧实例') && !surface(first).style.bottom,'销毁');
    delete document.documentElement.dataset.motion;
    destroy(document.body);
    return errors;
  });
  assert.deepEqual(result,[],'09 独立轻提示');
  verified.add(9);
  console.log('Toast only OK');
}

async function independentEntries() {
  const tmp = fs.mkdtempSync(path.join(work, 'entries-'));
  const files = new Map();
  const server = serveFiles(files);
  try {
    const html = execFileSync('python3', ['-B','-c',String.raw`
from pathlib import Path
import json, sys, subprocess
sys.path.insert(0,'个人设计系统')
import pds_markup as ui
def project(name, materials):
    root=Path(sys.argv[1])/name
    palette={'search-fill': {'dark':'#352e28'}, 'segment-fill': {'dark':'#49433f'},
             'series-a': {'clay':'#713725','dark':'#efad95'}}
    options=['--theme','dark','--palette',json.dumps(palette)] if name=='alpha' else []
    subprocess.run([sys.executable,'-B','.agents/skills/personal-frontend/scripts/pds.py','init',
                    str(root),'--id',name,'--materials',materials,*options],check=True,stdout=subprocess.PIPE)
    return root
for name in ('alpha','beta'):
    project(name,'page-layouts,button,field,switch,02,07,08,09,60,62,67'+(',specimen' if name=='alpha' else ''))
    words='data-pds-msg-width="{width}px" data-pds-msg-unread="{count} unread · {label}" data-pds-msg-clipboard="Copied"' if name=='beta' else ''
    print(f'<section class="pds" data-pds-project="{name}" {words}>')
    print(ui.search_field())
    print(ui.segment([dict(label='日',value='day'),dict(label='周',value='week')],label='周期'))
    print('<div style="display:flex"><aside data-pds-sidebar="rail" style="height:38px">目录</aside></div>')
    print(ui.dialog('局部确认',ui.select_control(['一','二'],label='选择'),local=True,trusted_html=True))
    print(ui.dialog('整页确认','内容'))
    print(ui.command_palette('命令',[dict(label='归档',value='archive')],local=True))
    print(ui.notification_badge(4,label='Mail'))
    print(ui.toast(),ui.toast(local=True))
    print('<div data-pds-copy-group><button data-pds-copy>Copy</button></div>')
    print('<div data-pds-theme-picker data-pds-msg-theme="Theme" data-pds-msg-theme-clay="Clay" data-pds-msg-theme-dark="Dark"></div>')
    print('<div class="pds-specimen"></div></section>')
project('toast','09')
page=project('gestures','11,55,56')
rows=[dict(value=v,label=v) for v in 'abcd']
rows[1]['content']='<button id="lock" type="button">锁定</button>'
(page/'index.html').write_text('<!doctype html><meta charset=utf-8><link rel=icon href="data:,">'+
    '<link rel=stylesheet href="design/index.css"><body class=pds data-pds-project=gestures>'+
    '<main style="width:460px;margin:90px auto;display:grid;gap:36px">'+
    ui.press_menu('长按查看',[dict(value='save', label='保存')])+ui.swipe_list(rows[:1])+
    ui.reorder_list(rows,trusted_html=True)+'</main>',encoding='utf-8')
`, tmp], {encoding:'utf8'});
    for (const file of fs.readdirSync(tmp, {recursive:true})) {
      if (!/\.(css|js)$/.test(file)) continue;
      files.set('/'+file.replaceAll('\\','/'), {type:file.endsWith('.css')?'text/css':'text/javascript',
        data:fs.readFileSync(path.join(tmp,file))});
    }
    server.listen(0,'127.0.0.1');
    await once(server,'listening');
    for (const order of [['alpha','beta'],['beta','alpha']]) {
      files.set('/',{type:'text/html',data:'<!doctype html><meta charset=utf-8><link rel=icon href="data:,">'+
        order.map(id=>'<link rel=stylesheet href="/'+id+'/design/index.css">').join('')+
        '<style>section.pds{display:inline-block;width:46%;vertical-align:top} [data-overlay-local]{height:260px;margin-bottom:70px}</style>'+
        '<div class=pds><button class=pds-button id=host>宿主</button><h2>宿主标题</h2><div class=pds-specimen></div></div>'+html});
      const target = new URL(url);
      target.port=server.address().port;
      target.searchParams.set('first',order[0]);
      await viewport();
      const href=target.href;
      await send('Page.navigate', {url:href});
      await until(()=>evaluate(target=>location.href===target && document.readyState==='complete',href),'双项目页面');
      const failed=await evaluate(async ids=>{
        const outside=document.querySelector('#host'), failures=[];
        const verify=(ok,label)=>{if (!ok) failures.push(label);};
        verify(getComputedStyle(outside).display!=='inline-flex' &&
          getComputedStyle(outside.nextElementSibling).whiteSpace==='normal' &&
          getComputedStyle(outside.parentElement.querySelector('.pds-specimen')).display==='block',
          '同名宿主未声明项目，保留原生样式');
        const {installGeometry}=await import('/inspector.js');
        const load=async id=>{
          const root=document.querySelector('[data-pds-project="'+id+'"]');
          const entry=await import('/'+id+'/design/index.js');
          const api=entry.PersonalDesign;
          verify(entry.project.id===id && entry.project.version===api.version &&
            typeof entry.assetURL==='function','原生模块入口');
          const display=getComputedStyle(root.querySelector('.pds-specimen')).display;
          verify(entry.project.materials.includes('specimen')===(id==='alpha') && display===(id==='alpha'?'grid':'block'),
            '仅 alpha 选用 specimen，'+id+' 实测 '+display);
          const scheme=()=>getComputedStyle(root.querySelector('input[type=search]')).colorScheme;
          verify(scheme()===(id==='alpha'?'dark':'light'),'未挂载切换器时原生控件沿用项目默认模式 '+id);
          verify(entry.mount(document)===document,'挂载返回原根节点');
          verify(!window.PersonalDesign && !api.checkGeometry,'业务入口应独立于全局变量和检查器');
          installGeometry(api);
          const field=root.querySelector('[data-pds-search]'), input=field.querySelector('input');
          const clear=()=>{ input.value='ABC';field.querySelector('button').click();return input.value; };
          return {root,api,entry,field,input,clear,scheme};
        };
        // A 2.x preference must still open in light mode, even on a project with a dark default.
        for (const id of ids) localStorage.setItem('pds:theme:'+id,'neutral');
        const a=await load(ids[0]), b=await load(ids[1]);
        verify(a.api!==b.api && a.api.checkGeometry!==b.api.checkGeometry,'注册表与几何检查');
        verify(!b.api.get(a.field,'search') && !a.api.get(b.field,'search'),'范围');
        const token=(root,name)=>getComputedStyle(root).getPropertyValue('--pds-'+name).trim().toLowerCase();
        const accent=root=>token(root,'accent');
        const clay=accent(b.root), picker=a.root.querySelector('[data-pds-theme-picker]');
        const themeKey='pds:theme:'+ids[0], saved=()=>localStorage.getItem(themeKey);
        const series=()=>token(a.root,'series-a');
        verify(a.root.dataset.pdsTheme==='clay' && a.scheme()==='light' && saved()==='neutral' && !picker.querySelector('[data-value=neutral]'),
          '旧偏好按浅色打开且不改写');
        verify(series()===(ids[0]==='alpha'?'#713725':''),'项目浅色业务变量');
        picker.querySelector('[data-value=dark]').click();
        verify(clay && a.root.dataset.pdsTheme==='dark' && a.scheme()==='dark' && accent(a.root)!==clay &&
          b.root.dataset.pdsTheme==='clay' && b.scheme()==='light' && accent(b.root)===clay,'切换主题只影响当前项目');
        verify(saved()==='dark' && series()===(ids[0]==='alpha'?'#efad95':''),'深色偏好和业务变量按项目隔离');
        a.entry.destroy(picker);
        a.root.dataset.pdsTheme='clay';
        a.entry.mount(picker);
        const theme=a.api.get(picker,'theme');
        verify(theme.getValue()==='dark' && a.root.dataset.pdsTheme==='dark','重挂恢复显式选择的深色');
        localStorage.setItem(themeKey,'neutral');
        window.dispatchEvent(new StorageEvent('storage',{key:themeKey,newValue:'neutral'}));
        verify(theme.getValue()==='clay' && saved()==='neutral' && !theme.setTheme('neutral'),
          '旧页面的偏好同步为浅色，当前接口不再提供中性灰');
        verify(theme.setTheme('clay') && saved()==='clay','默认保存主题');
        verify(theme.setTheme('dark',false) && a.root.dataset.pdsTheme==='dark' &&
          theme.getValue()==='dark' && saved()==='clay','临时切换不覆盖已保存的主题');
        // U34 / U35. Verify actual fills and exercise the detectors on isolated regressions.
        const segment=a.root.querySelector('[data-pds-selection="segment"]');
        const indicator=segment.querySelector('[data-indicator]');
        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
        await Promise.allSettled(segment.getAnimations({subtree:true}).map(animation=>animation.finished));
        if (ids[0]==='alpha') {
          verify(getComputedStyle(a.field).backgroundColor==='rgb(53, 46, 40)' &&
            getComputedStyle(indicator).backgroundColor==='rgb(73, 67, 63)','深色控件采用项目色板');
        }
        for (const [id,control,node] of [['U34',a.field,a.field],['U34',a.field,a.input],['U35',segment,indicator]]) {
          const measure=()=>a.api.checkGeometry(control,[id]);
          const before=measure();
          verify(before.matched.includes(id) && !before.issues.length && !before.pending.length,
            id+' 深色正常底色实测 '+JSON.stringify(before));
          node.style.backgroundColor='white';
          verify(measure().issues.some(issue=>issue.id===id),id+' 未发现深色误用白底 '+node.tagName);
          node.style.removeProperty('background-color');
        }
        picker.querySelector('[data-value=clay]').click();
        verify(accent(a.root)===clay && getComputedStyle(a.field).backgroundColor==='rgb(255, 255, 255)' &&
          getComputedStyle(indicator).backgroundColor==='rgb(255, 255, 255)','恢复陶土浅色');
        const original=Object.getOwnPropertyDescriptor(navigator,'clipboard');
        try {
          let denied=false;
          Object.defineProperty(navigator,'clipboard',{configurable:true,value:{
            writeText:async ()=>{ if (denied) throw new Error('Unavailable'); }
          }});
          for (const {root,api} of [a,b]) {
            const english=root.dataset.pdsProject==='beta';
            const themes=root.querySelector('[data-pds-theme-picker] [data-pds-selection]');
            verify(themes.ariaLabel==='Theme' && themes.querySelector('[data-value=clay]').title==='Clay' &&
              themes.querySelector('[data-value=dark]').title==='Dark','主题控件名称');
            const edge=root.querySelector('.pds-splitter'), width=edge.getAttribute('aria-valuenow');
            verify(width && edge.getAttribute('aria-valuetext')===width+(english?'px':' 像素'),'侧栏宽度读法');
            const badge=root.querySelector('[data-pds-feedback=notification-badge]');
            const count=api.get(badge,'notification-badge');
            count.setCount(105,{animate:false});
            verify(badge.querySelector('button').ariaLabel===(english?'105 unread · Mail':'Mail，105条未读'),'未读实际数量与词序');
            badge.dataset.pdsMsgUnread='Local {label} <{count}>';
            count.setCount(0);
            verify(badge.querySelector('button').ariaLabel==='Local Mail <0>','控件覆盖项目词句');
            const button=root.querySelector('[data-pds-copy]'), status=button.parentElement.querySelector('[role=status]');
            denied=false;
            verify(await api.copy('test',button) && status.textContent===(english?'Copied':'已复制到剪贴板'),'复制成功提示');
            denied=true;
            button.dataset.pdsMsgCopyError='Retry <b>once</b>';
            verify(!(await api.copy('test',button)) && status.textContent==='Retry <b>once</b>' && !status.children.length,'复制失败只写文本');
          }
        } finally {
          if (original) Object.defineProperty(navigator,'clipboard',original);
          else delete navigator.clipboard;
        }
        const key=(target,key,ctrlKey=false)=>target.dispatchEvent(new KeyboardEvent('keydown',
          {key,ctrlKey,bubbles:true,cancelable:true}));
        key(a.input,'x');
        verify(a.root.dataset.pdsFocus==='keyboard' && !b.root.dataset.pdsFocus,'焦点状态');
        const localToast=a.root.querySelector('[data-toast-local]');
        a.api.get(localToast,'toast').show('局部',{duration:0});
        const [upper,lower]=[a,b].map(({api,root})=>{
          const toast=api.get(root.querySelector('[data-pds-toast]:not([data-toast-local])'),'toast');
          toast.show(root.dataset.pdsProject,{duration:0});
          const surface=root.querySelector('[data-pds-toast] > [data-toast-surface]');
          surface.getAnimations().forEach(animation=>animation.finish());
          return {toast,surface};
        }).map(t=>({...t,rect:t.surface.getBoundingClientRect()})).sort((x,y)=>x.rect.top-y.rect.top);
        verify(upper.rect.height && lower.rect.height && Math.abs(lower.rect.top-upper.rect.bottom-8)<1 &&
          innerHeight-lower.rect.bottom===16 && !localToast.querySelector('[data-toast-surface]').style.bottom,
          '跨项目全局轻提示间隔 8px，局部提示独立');
        lower.toast.close();
        verify(upper.surface.style.bottom==='16px','关闭下方提示后上方提示归位');
        lower.toast.show('再次显示',{duration:0});
        verify(parseFloat(upper.surface.style.bottom)>16,'再次显示时上方提示让位');
        lower.toast.destroy();
        verify(lower.surface.hidden && !lower.surface.style.bottom && upper.toast.getOpen() &&
          upper.surface.style.bottom==='16px','卸载下方提示后清理自身并重排相邻项目');
        upper.toast.close();
        a.entry.destroy(a.root);
        verify(!a.root.querySelector('.pds-splitter'),'移除侧栏拖边');
        verify(a.clear()==='ABC' && !a.api.get(a.field,'search') && !a.root.dataset.pdsFocus,'清理首个项目');
        verify(b.clear()==='' && b.api.get(b.field,'search'),'相邻搜索框');
        a.entry.mount(a.root);
        a.entry.mount(a.root);
        let changes=0;
        a.input.oninput=()=>changes++;
        verify(a.clear()==='' && changes===1 && a.root.querySelectorAll('[data-anchor-panel]').length===1,'重挂一次');
        // U35. Seek to deterministic times instead of sleeping through the transition.
        const group=a.root.querySelector('[data-pds-selection="segment"]');
        const thumb=group.querySelector('[data-indicator]'), [day,week]=group.querySelectorAll('button');
        const left=el=>el.getBoundingClientRect().left;
        const seek=part=>{
          const animation=thumb.getAnimations()[0];
          if (!animation) throw new Error('U35 分段控件缺少动画');
          animation.pause();
          animation.currentTime=part*animation.effect.getTiming().duration;
          return left(thumb);
        };
        week.click();
        const extra=seek(.66)-left(week);
        verify(extra>.1 && extra<=parseFloat(getComputedStyle(group).paddingLeft)/2+.1,'分段回弹留白');
        const midway=seek(.32);
        day.click();
        verify(Math.abs(seek(0)-midway)<.1 && seek(.66)<left(day),'反向从当前位置开始');
        document.documentElement.dataset.motion='reduced';
        await Promise.resolve();
        week.click();
        verify(!thumb.getAnimations().length && Math.abs(left(thumb)-left(week))<.1,'减少动效直接落位');
        delete document.documentElement.dataset.motion;
        const overlay=(el,selector)=>el.api.get(el.root.querySelector(selector),'overlay');
        const local=overlay(a,'[data-pds-overlay=dialog][data-overlay-local]');
        const other=overlay(b,'[data-pds-overlay=dialog][data-overlay-local]');
        const fullDialog='[data-pds-overlay=dialog]:not([data-overlay-local])';
        const modal=overlay(a,fullDialog);
        const command=overlay(a,'[data-pds-command]');
        const initial=document.documentElement.style;
        initial.overflow='auto';
        local.open();
        outside.focus();
        verify(key(outside,'Escape') && local.getOpen() && document.activeElement===outside,'外部 Esc');
        verify(key(outside,'k',true) && !command.getOpen(),'外部 Ctrl+K');
        verify(!outside.closest('[inert]') && !b.root.inert && initial.overflow==='auto','局部浮层不锁宿主');
        other.open();
        const select=a.root.querySelector('select');
        select.focus();
        key(select,'Enter');
        verify(select.getAttribute('aria-expanded')==='true','内层下拉开启');
        key(select,'Escape');
        verify(select.getAttribute('aria-expanded')==='false' && local.getOpen(),'内层优先');
        key(select,'Escape');
        verify(!local.getOpen() && other.getOpen(),'同页独立 Esc');
        outside.focus();
        other.close();
        verify(document.activeElement===outside,'程序关闭不抢焦点');
        a.input.focus();
        key(a.input,'k',true);
        verify(command.getOpen() && !overlay(b,'[data-pds-command]').getOpen(),'项目内快捷键');
        command.close();
        if (ids[0]==='beta') {
          const peer=overlay(b,fullDialog);
          b.input.focus();
          verify(peer.open() && a.root.inert && !modal.open() && !modal.getOpen() && peer.getOpen(),
            '全屏弹窗应阻止另一项目打开第二个弹窗');
          peer.close();
          verify(!a.root.inert && !outside.closest('[inert]') && initial.overflow==='auto' &&
            document.activeElement===b.input,'关闭跨项目弹窗后恢复宿主与焦点');
        }
        a.input.focus();
        b.root.inert=true;
        verify(modal.open() && outside.closest('[inert]') && initial.overflow==='hidden','整页隔离');
        let release, signal;
        a.root.addEventListener('pds:action',e=>{
          signal=e.detail.signal;
          e.detail.respondWith(new Promise(r=>{release=r;}));
        },{once:true});
        const pending=modal.run('save');
        a.entry.destroy(a.root);
        verify(signal?.aborted && !outside.closest('[inert]') && b.root.inert && initial.overflow==='auto' &&
          document.activeElement===a.input,'卸载还原状态');
        release(true);
        verify(!(await pending) && !modal.getBusy(),'忽略迟到的结果');
        b.root.inert=false;
        b.entry.destroy(b.root);
        key(outside,'x');
        outside.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
        verify(!document.documentElement.dataset.pdsFocus && !a.root.dataset.pdsFocus && !b.root.dataset.pdsFocus,'宿主输入');
        return failures;
      },order);
      assert.deepEqual(failed,[],order.join(' → '));
      // U39. Pointer capture requires a real press. Check both ways of cancelling a drag.
      const rail=await evaluate(async id=>{
        const root=document.querySelector('[data-pds-project="'+id+'"]');
        const app=await import('/'+id+'/design/index.js');
        app.mount(root);
        const side=root.querySelector('aside'), edge=side.querySelector('.pds-splitter');
        edge.onpointerdown=e=>edge.dataset.pointer=e.pointerId;
        const rect=edge.getBoundingClientRect();
        return {x:rect.left+rect.width/2,y:rect.top+8,width:side.offsetWidth};
      },order[0]);
      const width=()=>evaluate(()=>document.querySelector('[data-pointer]').parentElement.offsetWidth);
      for (const cancel of ['pointercancel','Escape']) {
        const point={x:rail.x,y:rail.y,button:'left'};
        await send('Input.dispatchMouseEvent',{type:'mousePressed',...point,buttons:1,clickCount:1});
        await send('Input.dispatchMouseEvent',{type:'mouseMoved',...point,buttons:1,x:point.x+32});
        assert((await width())>rail.width+24,'U39 侧栏拖动');
        if (cancel==='Escape') await key('Escape',27);
        else await evaluate(()=>{
          const edge=document.querySelector('[data-pointer]');
          edge.dispatchEvent(new PointerEvent('pointercancel',{pointerId:Number(edge.dataset.pointer)}));
        });
        await send('Input.dispatchMouseEvent',{type:'mouseReleased',...point,clickCount:1});
        assert.equal(await width(),rail.width,'U39 '+cancel+' 还原宽度');
      }
      assert.deepEqual(errors,[]);
    }
    verified.add(67); // Badge count and accessible labels in independent projects.
    await columnExample(server,files);
    await toastChecks(server,files);
    const target=new URL('/gestures/index.html',url);
    target.port=server.address().port;
    files.set(target.pathname,{type:'text/html',data:fs.readFileSync(path.join(tmp,'gestures/index.html'))});
    await viewport();
    await send('Page.navigate',{url:target.href});
    await until(()=>evaluate(href=>location.href===href && document.readyState==='complete',target.href),'手势项目');
    await gestureChecks({evaluate,until,click,key,mouse});
    assert.deepEqual(errors,[],'手势项目');
    for (const id of [11,55,56]) verified.add(id);
    console.log('U04 / U11 / U46 OK');
    console.log('Independent copies and input ownership OK');
  } finally {
    server.closeAllConnections();
    server.close();
    fs.rmSync(tmp,{recursive:true,force:true});
  }
}

// Optional integration fixture. Normal library checks require neither npm nor React.
async function reactHost() {
  await viewport();
  const tmp = fs.mkdtempSync(path.join(work, 'react-'));
  const files = new Map(), server = serveFiles(files);
  try {
    const build=reactFixture(tmp);
    server.listen(0,'127.0.0.1');
    await once(server,'listening');
    for (const dev of [true,false]) {
      build(files,dev);
      const target=new URL('/index.html',url);
      target.port=server.address().port;
      target.search='?dev='+dev;
      await send('Page.navigate',{url:target.href});
      await until(()=>evaluate(href=>location.href===href,target.href),'React 入口');
      await exerciseHost({evaluate,until,click,key,insert:text=>send('Input.insertText',{text})},dev);
      assert.deepEqual(errors,[]);
      console.log(dev?'React StrictMode OK':'React production OK');
    }
  } finally {
    server.closeAllConnections();
    server.close();
    fs.rmSync(tmp,{recursive:true,force:true});
  }
}

async function parameterChecks(system) {
  const result=await evaluate(()=>{
    const input=document.querySelector('#studio-search');
    const find=text=>{
      input.value=text;
      input.dispatchEvent(new Event('input',{bubbles:true}));
      return [...document.querySelectorAll('#studio-results a[href^="#token-"]')];
    };
    const common=find('常用参数').length, sizes=find('随控件高度计算');
    const target=sizes.find(a=>a.hash==='#token-switch-width');
    target?.click();
    return [common,sizes.length,Boolean(target)];
  });
  assert.deepEqual(result,[10,9,true],'参数检索');
  await until(()=>evaluate(()=>document.querySelector('#token-switch-width').getClientRects().length),'从参数检索进入手册');
  const rows=await evaluate(()=>[...document.querySelectorAll('#handbook-parameters tbody tr')].map(row=>row.id));
  assert.deepEqual(rows.sort(),Object.keys(system.tokens).map(name=>'token-'+name).sort(),'参数表与源码逐项对应');
}

async function referenceChecks() {
  // U45: use the generated entry, not just PersonalDesign.mount on a whole document.
  const state = await evaluate(async () => {
    const { mount, destroy } = await import(new URL('./index.js', location.href).href);
    const host = document.createElement('section');
    const field = document.querySelector('#studio-search').parentElement.cloneNode(true);
    const segment = document.querySelector('[data-pds-selection=segment]:has([data-value=week])').cloneNode(true);
    const picker = document.createElement('div'), nested = document.createElement('div');
    picker.dataset.pdsThemePicker = 'probe';
    nested.className = 'pds';
    nested.dataset.pdsProject = 'other';
    const input = field.querySelector('input'), other = field.cloneNode(true);
    input.removeAttribute('id');
    other.querySelector('input').removeAttribute('id');
    nested.append(other);
    host.append(field, segment, nested);
    document.body.append(host, picker);
    try {
      mount(host);
      const api = PersonalDesign.get(segment, 'selection');
      mount(host);
      mount(picker);
      input.value = '标题';
      field.querySelector('[data-search-clear]').click();
      segment.querySelector('[data-value=all]').click();
      const result = [input.value, api?.getValue(), !!api && api === PersonalDesign.get(segment, 'selection'),
        !!PersonalDesign.get(picker, 'theme'), !PersonalDesign.get(other, 'search')];
      const foreign = PersonalDesign.create('search', other);
      destroy(host);
      result.push(!PersonalDesign.get(segment, 'selection'), !PersonalDesign.get(field, 'search'),
        !!PersonalDesign.get(picker, 'theme'), foreign === PersonalDesign.get(other, 'search'));
      mount(field);
      result.push(!!PersonalDesign.get(field, 'search'));
      return result;
    } finally {
      PersonalDesign.destroy(host);
      destroy(picker);
      host.remove();
      picker.remove();
    }
  });
  assert.deepEqual(state, ['', 'all', ...Array(8).fill(true)], 'U45 局部挂载、重复调用或实例隔离');

  for (const [view, hash, selector] of [
    [hdSplit, 'reference-type', '#type-display-small .pds-reference-type-text'],
    [views.split, 'reference-sizes', '#size-radius-control h3']
  ]) {
    await viewport(view);
    await evaluate(id => { location.hash = id; }, hash);
    await until(() => evaluate(s => !!document.querySelector(s).offsetHeight, selector), hash);
    const result = await evaluate(s => {
      const el = document.querySelector(s);
      const type = el.matches('.pds-reference-type-text');
      const style = getComputedStyle(el);
      const ok = el.scrollWidth <= el.clientWidth + 1 && (type
        ? style.fontSize === '36px' && el.offsetHeight <= parseFloat(style.lineHeight) + 1
        : el.querySelector('code').textContent.endsWith('px') &&
          el.querySelector('code').getBoundingClientRect().right <= el.getBoundingClientRect().right + 1);
      const problems = () => PersonalDesign.checkGeometry(el, ['U30']).issues.length;
      const before = problems(), saved = el.style.cssText;
      el.style.cssText += ';width:76px;white-space:normal;overflow-wrap:anywhere';
      const caught = problems() > 0;
      el.style.cssText = saved;
      return [ok, before, caught];
    }, selector);
    assert.deepEqual(result, [true, 0, true], 'U30 ' + hash);
  }
}

// U39. Move the actual boundary. A resize cursor is not proof that a rail can move.
async function resizeSide(selector, right, cancel = false) {
  const read = () => evaluate(s => {
    const panel = document.querySelector(s);
    const handle = panel.querySelector(':scope > .pds-splitter');
    const box = handle.getBoundingClientRect(), x = box.x + box.width / 2, y = box.y + box.height / 2;
    const style = getComputedStyle(handle);
    return { x, y, width: panel.offsetWidth, hit: document.elementFromPoint(x, y) === handle,
      quiet: !handle.textContent && !handle.title && !handle.children.length &&
        style.cursor === 'col-resize' && style.backgroundColor === 'rgba(0, 0, 0, 0)' &&
        getComputedStyle(handle, '::after').content === 'none',
      value: Number(handle.getAttribute('aria-valuenow')) };
  }, selector);
  const before = await read();
  assert(before.hit && before.quiet, 'U39 透明边界应可拖动 ' + selector);
  const drag = async (delta, abort) => {
    const point = { x: before.x, y: before.y, button: 'left', clickCount: 1 };
    await send('Input.dispatchMouseEvent', { type:'mousePressed', ...point, buttons:1 });
    point.x += right ? -delta : delta;
    await send('Input.dispatchMouseEvent', { type:'mouseMoved', ...point, buttons:1 });
    assert(Math.abs((await read()).width - before.width - delta) <= 1, 'U39 拖动方向和距离 ' + selector);
    if (abort) await key('Escape',27);
    await send('Input.dispatchMouseEvent', { type:'mouseReleased', ...point });
    if (abort) assert.equal((await read()).width, before.width, 'U39 Esc 取消 ' + selector);
  };
  if (cancel) await drag(20, true);
  await drag(32, false);
  await evaluate(s => document.querySelector(s+' > .pds-splitter').focus({preventScroll:true}), selector);
  await key(right ? 'ArrowRight' : 'ArrowLeft',right ? 39 : 37);
  await until(async () => {
    const next = await read();
    return Math.abs(next.width - before.width - 24) <= 1 && next.value === next.width;
  }, 'U39 方向键改变宽度且同步读屏值 ' + selector);
  await key('Enter',13);
  assert.equal((await read()).width, before.width, 'U39 复位 ' + selector);
  await send('Input.dispatchMouseEvent', {type:'mouseMoved',x:0,y:0});
}

async function sidebarChecks(name) {
  if (name === 'gallery') await evaluate(() => document.querySelector('#cards [data-detail]').click());
  const rails = await evaluate(() => [...document.querySelectorAll('aside')].filter(n => n.offsetWidth && n.offsetHeight)
    .map(n => [n.dataset.pdsSidebar, n.dataset.pdsSide === 'right']));
  for (const [id,right] of rails) {
    assert(id, 'U39 并排侧栏应接入调宽 ' + name);
    await resizeSide('aside[data-pds-sidebar="'+id+'"]',right,name==='02' && right);
  }
  if (name==='gallery') await evaluate(() => document.querySelector('#close-detail').click());
  if (!['01','02','05','06'].includes(name)) return;
  await viewport(views.split);
  if (name==='01') await evaluate(() => document.querySelector('#focus').click());
  const drawers = await evaluate(() => [...document.querySelectorAll('[data-pds-overlay=drawer]')].map(n=>n.id));
  for (const id of drawers) {
    const selector = '#'+id+' .pds-overlay-surface';
    await evaluate(id => {
      if (id==='detail') document.querySelector('#records tbody .lk').click();
      else PersonalDesign.get(document.getElementById(id),'overlay').open();
    },id);
    await until(() => evaluate(s => {
      const el = document.querySelector(s);
      return el.offsetWidth && getComputedStyle(el).transform==='none';
    },selector), '抽屉展开 '+id);
    await resizeSide(selector,true,id==='filters');
    await key('Escape',27);
    await until(() => evaluate(id => document.getElementById(id).querySelector('[data-overlay-layer]').hidden,id), '抽屉退出 '+id);
  }
  if (name==='01') await evaluate(() => document.querySelector('#mode [data-value=split]').click());
  await viewport();
}

// Dense records already advertise the whole target with a hover fill.
async function rowHover(name) {
  const selector = (name==='02' ? '#states [role=tabpanel]:not([hidden]) table' : '#records') + ' tbody tr[data-id]:not([aria-current=true]) .lk';
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:0,y:0});
  const target = await evaluate(async s => {
    await document.fonts.ready;
    const el = document.querySelector(s), cell = el.closest('td');
    el.scrollIntoView({block:'center',behavior:'instant'});
    await Promise.allSettled(cell.getAnimations().map(anim => anim.finished));
    const r = el.getBoundingClientRect();
    return {x:r.x+r.width/2,y:r.y+r.height/2,base:getComputedStyle(cell).backgroundColor};
  },selector);
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:target.x,y:target.y});
  const row = await evaluate(async s => {
    const el = document.querySelector(s), cell = el.closest('td');
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    await Promise.allSettled(cell.getAnimations().map(anim => anim.finished));
    return {hovered:el.matches(':hover'),fill:getComputedStyle(cell).backgroundColor,
      line:getComputedStyle(el).textDecorationLine,after:getComputedStyle(el,'::after').content,
      hoverDevice:matchMedia('(any-hover:hover)').matches,coarse:matchMedia('(pointer:coarse)').matches};
  },selector);
  console.log(name, 'U51', JSON.stringify(row));
  assert(row.hovered && row.fill!==target.base && !row.line.includes('underline') && row.after==='none',
    'U51 表格行悬停只用底色，不叠加下划线 '+name+' '+JSON.stringify({target,row}));
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:0,y:0});
  await evaluate(()=>window.scrollTo(0,0));
}

// Sample immediately after a filter change. Waiting for animations would mask stale KPIs.
async function reportTotals() {
  const q = s => document.querySelector(s);
  const month = q('#month'), store = q('#store'), before = [month.value,store.value];
  const change = (field,value) => {
    field.value = value;
    field.dispatchEvent(new Event('change',{bubbles:true}));
  };
  const read = text => Number(text.replaceAll(',',''));
  const click = HTMLAnchorElement.prototype.click, create = URL.createObjectURL;
  let file, count = 0;
  try {
    URL.createObjectURL = blob => { file = blob; return create.call(URL,blob); };
    HTMLAnchorElement.prototype.click = function () { if (!this.download) click.call(this); };
    for (const m of month.options) {
      change(month,m.value);
      for (const shop of store.options) {
        change(store,shop.value);
        const cards = [...document.querySelectorAll('#metrics [data-count-value]')];
        const [sales,orders,price,books] = cards.map(el=>read(el.textContent));
        const labels = cards.every(el=>el.closest('.measure').querySelector('.measure-pick')
          .getAttribute('aria-label').includes(' '+el.textContent+'，'));
        const scale = q('.ring-text span').textContent.includes('万元') ? 10000 : 1;
        const ring = read(q('.ring-text strong').textContent)*scale;
        const rows = [...q('#records tbody').rows];
        const total = i=>rows.reduce((n,row)=>n+read(row.cells[i].textContent),0);
        if (!labels || sales!==total(1) || orders!==total(3) || books!==total(5) ||
            Math.abs(price-sales/orders)>.005001 || Math.abs(ring-sales)>scale/200+.001)
          return {month:m.value,store:shop.textContent,sales,ring,labels,table:total(1)};
        file = null;
        q('#export').click();
        const csv = (await file.text()).trim().split('\r\n').slice(1).map(line=>line.split(','));
        const sum = i=>csv.reduce((n,row)=>n+Number(row[i]),0);
        if (sales!==sum(4) || orders!==sum(5) || books!==sum(6) ||
            csv.some(row=>Number(row[0].slice(5,7))!==Number(m.value) || (shop.value!=='all' && row[1]!==shop.textContent)))
          return {month:m.value,store:shop.textContent,csv:sum(4),sales};
        count++;
      }
    }
    return count;
  } finally {
    HTMLAnchorElement.prototype.click=click;
    URL.createObjectURL=create;
    change(store,before[1]); change(month,before[0]);
    PersonalDesign.get(q('#notice'),'toast').close();
  }
}

async function analyticsWorkflow() {
  assert.equal(await evaluate(reportTotals),66,'切换当帧的指标、读屏标签、环图、明细和 CSV');
  await evaluate(()=>document.querySelector('#records [data-sort=orders]').focus());
  await key('Enter',13);
  const state=()=>evaluate(()=>{
    const table=document.querySelector('#records');
    const rows=Array.from(table.tBodies[0].rows);
    return [table.querySelectorAll('[aria-sort]').length,table.querySelector('.plain:focus')?.dataset.sort,
      table.querySelector('th[aria-sort]').getAttribute('aria-sort'),
      rows.map(row=>[row.dataset.id,row.querySelector('.lk').textContent,Number(row.cells[3].textContent.replaceAll(',',''))])];
  });
  const desc=await state();
  assert.deepEqual(desc.slice(0,3),[1,'orders','descending'],'重画表头后保留键盘焦点');
  assert(desc[3].every((item,i,rows)=>!i||item[2]<=rows[i-1][2]));
  await key('Enter',13);
  const asc=await state();
  assert.deepEqual(asc.slice(0,3),[1,'orders','ascending']);
  assert.deepEqual(asc[3],[...desc[3]].sort((a,b)=>a[2]-b[2]),'切换方向保留行 ID 和并列顺序');
  const detail=await evaluate(()=>{
    const link=document.querySelector('#records tbody .lk');
    link.click();
    const pane=document.querySelector('#detail');
    const ok=pane.dataset.open==='true' && document.querySelector('#detail-title').textContent.startsWith(link.textContent);
    PersonalDesign.get(pane,'overlay').close();
    return ok;
  });
  assert(detail,'排序后打开对应行明细');
  const result=await evaluate(async ()=>{
    const q=s=>document.querySelector(s);
    const set=(field,value)=>{
      q(field).value=value;
      q(field).dispatchEvent(new Event('change',{bubbles:true}));
    };
    const month=q('#month').value,store=q('#store').value;
    const tab=value=>q('#breakdown [data-value="'+value+'"]').click();
    const rows=()=>Array.from(q('#records tbody').rows);
    const missing=()=>rows().filter(row=>row.cells[2].textContent==='—');
    const download=HTMLAnchorElement.prototype.click,create=URL.createObjectURL;
    let contents,filename;
    try {
      set('#month','3');
      tab('day');
      const checks=[];
      for (let n=0;n<2;n++) {
        q('#records [data-sort=diff]').click();
        const ids=missing().map(r=>r.dataset.id);
        checks.push(ids.length===3&&ids.join()===rows().slice(-3).map(r=>r.dataset.id).join());
      }
      set('#store','2');
      set('#month','2');
      URL.createObjectURL=blob=>{contents=blob.text();return create.call(URL,blob)};
      HTMLAnchorElement.prototype.click=function(){
        if(this.download)filename=this.download;
        else download.call(this);
      };
      q('#export').click();
      const records=(await contents).trim().split('\r\n').slice(1);
      checks.push(filename.includes("南山店") && rows().length===28 && records.length>0 &&
        records.every(line=>/^2026-02-\d\d,南山店,/.test(line)) &&
        new Set(records.map(line=>line.slice(0,10))).size===28);
      return checks;
    } finally {
      HTMLAnchorElement.prototype.click=download;
      URL.createObjectURL=create;
      set('#store',store);set('#month',month);tab('store');
      PersonalDesign.get(q('#notice'),'toast').close();
      scrollTo({top:0,behavior:'instant'});
    }
  });
  assert.deepEqual(result,[true,true,true],'环比缺口始终排在最后，导出明细匹配门店和日期');
}

async function lifecycleChecks() {
  await evaluate(() => {
    const api = window.PersonalDesign, root = document.createElement('div');
    root.innerHTML = '<i data-probe="old"></i><i data-probe="first"></i><i data-probe="last"></i>';
    const [old, first, last] = root.children;
    const failure = Error('factory'), cleanup = Error('cleanup'), events = [];
    const check = (ok, label) => { if (!ok) throw Error(label); };
    function expectError(run, expected) {
      try { run(); } catch (error) { if (error === expected) return; throw error; }
      throw Error('未报告 ' + expected.message);
    }
    let fail = true, clicks = 0, replacement;
    api.register('probe-child', '[data-probe-child]', (el, ctx) => {
      if (fail) ctx.cleanup(() => { replacement ??= api.create('probe-child', el); });
    });
    api.register('probe', '[data-probe]', (el, ctx) => {
      ctx.on(el, 'click', () => clicks++);
      ctx.cleanup(() => events.push(el.dataset.probe));
      if (el === last) {
        ctx.cleanup(() => { throw cleanup; });
        api.create('probe-child', last);
        if (fail) throw failure;
      }
    });
    const prior = api.create('probe', old);
    expectError(() => api.mount(root), failure);
    first.click(); last.click(); old.click();
    check(clicks === 1 && api.get(old, 'probe') === prior, '回滚误删已有实例或遗留监听器');
    check(events.join() === 'last,first' && !api.get(first, 'probe'), '回滚未清理前序控件');
    check(replacement && api.get(last, 'probe-child') === replacement, '回滚时嵌套控件未能独立重挂');
    fail = false;
    api.mount(root);
    const current = api.get(last, 'probe');
    api.mount(root);
    first.click(); last.click();
    check(current && api.get(last, 'probe') === current && clicks === 3, '重试或重复挂载失败');
    events.length = 0;
    expectError(() => api.destroy(root), cleanup);
    check(events.join() === 'last,first,old' && !api.get(last, 'probe') && !api.get(last, 'probe-child'),
      '清理异常中断了同一控件或其他实例的卸载');
    api.mount(last);
    current.destroy();
    check(api.get(last, 'probe') && api.get(last, 'probe') !== current, '清理异常后无法重挂');
    expectError(() => api.destroy(root), cleanup);
  });
}

async function tableContract() {
  const test=await evaluate(()=>{
    const host=document.createElement('div');
    host.style.cssText='position:absolute;left:-3000px;top:0';
    host.innerHTML='<table><tbody><tr><td>静态表格</td></tr></tbody></table>'+
      '<table data-pds-table><thead><tr><th><input type=checkbox data-select-all></th></tr></thead><tbody>'+
      ['a','b','c','d'].map(id=>'<tr data-id="'+id+'" '+(id==='c'?'hidden':'')+'><td>'+
        '<input type=checkbox data-row-select '+(id==='d'?'disabled':'')+'>同名项目</td></tr>').join('')+
      '</tbody></table>';
    document.querySelector('.pds').append(host);
    const [plain,table]=host.querySelectorAll('table'),all=table.querySelector('thead input'),reports=[];
    table.addEventListener('pds:selection',event=>reports.push(event.detail.selected.join()));
    const api=window.PersonalDesign;
    try {
      api.mount(host);api.mount(host);
      const sync=api.get(table,'table');
      sync.refresh({current:'b',selected:['a']});
      const first=[!api.get(plain,'table'),all.indeterminate,table.querySelector('[aria-current]').dataset.id];
      all.click();
      const both=sync.getState().selected;
      table.querySelector('[data-id=a]').hidden=true;
      const left=sync.refresh().selected;
      const row=table.querySelector('[data-id=b]');
      row.hidden=true;
      sync.refresh();
      const none=all.disabled && !all.indeterminate && !all.checked;
      row.hidden=false;sync.refresh();
      api.destroy(host);all.click();
      return [first,reports,both,left,none,!api.get(table,'table')];
    } finally {
      api.destroy(host);host.remove();
    }
  });
  assert.deepEqual(test,[[true,true,'b'],['a,b'],['a','b'],['b'],true,true],'表格同名行、隐藏和禁用、卸载');
}

// Read the downloadable data, not just the selection label or the table state.
async function orderWorkflow() {
  const th = '#states table button[data-sort=urgent]';
  await click(th);
  await key('Enter',13);
  const result=await evaluate(()=>{
    const q=s=>document.querySelector(s), table=q('#states table');
    const col=table.querySelector('[aria-sort]');
    const actual=Array.from(table.tBodies[0].rows,r=>r.dataset.id);
    const {levels,issues}=JSON.parse(q('#tickets').textContent);
    const expected=issues.sort((a,b)=>levels.indexOf(a.level)-levels.indexOf(b.level)||
      a.due.localeCompare(b.due)||Number(b.id)-Number(a.id)).map(i=>i.id);
    const eligible=Array.from(table.tBodies[0].rows).filter(r=>Number(r.dataset.status)<2);
    const current=table.querySelector('[aria-current=true]').dataset.id;
    eligible.slice(0,2).forEach(r=>r.querySelector('[data-row-select]').click());
    return [col.getAttribute('aria-sort'),table.querySelectorAll('[aria-sort]').length,
      document.activeElement.dataset.sort,actual.join()===expected.join(),
      table.querySelector('[data-select-all]').indeterminate,
      table.querySelector('[aria-current=true]').dataset.id===current];
  });
  assert.deepEqual(result,['ascending',1,'urgent',true,true,true],'优先级、并列、半选与当前行');
  await click('#states table button[data-sort=due]');
  await click('#bulk-assign');
  await until(()=>evaluate(()=>document.querySelector('#editor-subject').textContent.includes('2 项')),'批量分派对象');
  await key('Escape',27);
  await until(()=>evaluate(()=>document.querySelector('#editor').dataset.open==='false' &&
    document.querySelectorAll('#states table tbody input:checked').length===2),'取消保留勾选');
  const checks=await evaluate(async ()=>{
    const q=s=>document.querySelector(s),table=q('#states table'),csv=q('#csv'),button=csv.querySelector('button');
    const ids=()=>Array.from(table.tBodies[0].rows,r=>r.dataset.id);
    const selected=()=>PersonalDesign.get(table,'table').getState().selected;
    const search=value=>{
      q('#search').value=value;
      q('#search').dispatchEvent(new Event('input',{bubbles:true}));
    };
    const files=[],downloads=[],result=[];
    const verify=(ok,label)=>{if(!ok)result.push(label)};
    const original=URL.createObjectURL,click=HTMLAnchorElement.prototype.click,read=Response.prototype.blob;
    const job=PersonalDesign.get(csv,'loading-button');
    try {
      const {issues,levels}=JSON.parse(q('#tickets').textContent);
      const due=issues.sort((a,b)=>a.due.localeCompare(b.due)||levels.indexOf(b.level)-levels.indexOf(a.level)||
        Number(b.id)-Number(a.id)).map(r=>r.id);
      verify(ids().join()===due.join()&&table.querySelector('.due[aria-sort=ascending]'),'截止时间排序');
      URL.createObjectURL=blob=>{files.push(blob);return original.call(URL,blob)};
      HTMLAnchorElement.prototype.click=function(){
        if(this.download)downloads.push(this.download);
        else click.call(this);
      };
      const lines=async i=>{
        const bytes=new Uint8Array(await files[i].arrayBuffer());
        verify(bytes[0]===239&&bytes[1]===187&&bytes[2]===191&&files[i].type.includes('text/csv'),'中文编码');
        const csv=new TextDecoder().decode(bytes).trim().split('\r\n');
        verify(csv[0].includes('编号')&&csv[0].includes('负责人'),'列名');
        return csv.slice(1).map(line=>line.match(/^"GW-(\d+)"/)?.[1]);
      };
      let resume;
      Response.prototype.blob=function(){return new Promise(resolve=>{resume=()=>resolve(read.call(this))})};
      const chosen=selected();
      verify(chosen.length===2&&button.textContent==='导出所选 2 项','选定范围');
      const first=job.run();
      button.click();
      verify(job.getBusy()&&button.disabled&&!(await job.run())&&!files.length&&
        q('#notice').dataset.open!=='true','忙碌、去重与成功时机');
      search('GW-'+chosen[0]);
      verify(selected().join()===chosen[0]&&table.querySelector('[data-select-all]').checked,'隐藏行不参与勾选');
      resume();
      verify(await first,'首次生成');
      verify(downloads.length===1&&downloads[0].endsWith('2项.csv')&&files.length===1&&
        (await lines(0)).join()===chosen.join()&&q('#notice').dataset.open==='true','文件采用点击时的勾选和排序');
      table.querySelector('[data-select-all]').click();
      verify(!selected().length&&q('#export-range').textContent==='全部 1 项','导出单条筛选结果');
      Response.prototype.blob=async()=>{throw new Error('模拟失败')};
      verify(!(await job.run())&&!job.getBusy()&&!button.disabled&&downloads.length===1&&
        !csv.querySelector('[data-feedback-status]').hidden&&q('#notice').dataset.open!=='true','失败恢复');
      Response.prototype.blob=read;
      verify(await job.run()&&(await lines(1)).join()===chosen[0]&&csv.querySelector('[data-feedback-status]').hidden,'重试范围');
      search('不存在的编号');
      verify(button.matches(':disabled')&&!(await job.run())&&downloads.length===2,'空列表禁止导出');
      search('');
      verify(!selected().length&&ids().length===issues.length&&table.querySelector('.due[aria-sort=ascending]'),'清空筛选保留排序');
      verify(await job.run()&&(await lines(2)).join()===ids().join(),'满页导出顺序和数量');
      table.querySelector('tbody [data-row-select]').click();
      search('不存在的编号');
      search('');
      verify(!q('#use-results').hidden && !(await job.run()) && downloads.length===3,'勾选失效不得自动全量导出');
      q('#use-results').click();
      verify(document.activeElement===button && await job.run()&&(await lines(3)).join()===ids().join(),'主动切回当前结果');
      PersonalDesign.get(q('#notice'),'toast').close();
      const sorter=PersonalDesign.get(q('#sort'),'anchored');
      sorter.open();
      await sorter.run('new');
      verify(table.querySelector('.number[aria-sort=descending]'),'排序菜单和表头同步');
      table.querySelector('tbody .lk').click();
      return result;
    } finally {
      URL.createObjectURL=original;
      HTMLAnchorElement.prototype.click=click;
      Response.prototype.blob=read;
    }
  });
  assert.deepEqual(checks,[],'工单导出与批量处理');
}

async function ordersChecks() {
  // U38: compare in the same event turn, before a count-up could catch up.
  const counts = await evaluate(() => {
    const q = s => document.querySelector(s), search = q('#search');
    const panel = document.getElementById(q('#states [aria-selected=true]').getAttribute('aria-controls'));
    const totals = [q('#states tbody td.number').textContent.trim(), '无此工单', ''].map(text => {
      search.value = text;
      search.dispatchEvent(new Event('input', { bubbles: true }));
      return [panel.querySelectorAll('tbody tr').length, +q('#result-count [data-count-value]').textContent];
    });
    const boxes = panel.querySelectorAll('tbody input[type=checkbox]');
    const selected = [0, 1, 0, 1].map(i => {
      boxes[i].click();
      return q('#selection').hidden ? '' : q('#selection').textContent;
    });
    return { totals, selected };
  });
  const total = counts.totals[2][0];
  assert.deepEqual(counts.totals, [[1, 1], [0, 0], [total, total]], 'U38 筛选数应即时更新');
  assert.deepEqual(counts.selected, ['已选 1 项', '已选 2 项', '已选 1 项', ''], 'U38 连续勾选与取消');
  for (const density of ['roomy', 'compact']) {
    await evaluate(d => document.querySelector('#density [data-value=' + d + ']').click(), density);
    let chosen;
    const heights=new Map();
    for (const view of desktops) {
      await viewport(view);
      const row = await evaluate(() => {
        const row = document.querySelector('#states [role=tabpanel]:not([hidden]) tbody tr');
        return {
          density: document.body.dataset.density,
          size: getComputedStyle(row.querySelector('.row-title .lk')).fontSize,
          minimum: getComputedStyle(row).getPropertyValue('--row-h'),
          stacked: !!row.querySelector('.subline').offsetHeight,
          height: row.offsetHeight,
          issues: PersonalDesign.checkGeometry(document, ['U47']).issues
        };
      });
      assert.equal(row.density, density);
      assert.deepEqual(row.issues, [], 'U47 编号断行 ' + view.label);
      chosen ??= [row.size,row.minimum];
      assert.deepEqual([row.size,row.minimum],chosen,'U47 宽屏改变了用户选定的密度 ' + view.label);
      // A location under the title needs more room than a separate location column.
      if (!heights.has(row.stacked)) heights.set(row.stacked,row.height);
      assert.equal(row.height,heights.get(row.stacked),'U47 相同字段排布的实际行高 ' + view.label);
    }
  }
  await viewport();
}

async function assignTickets() {
  const status=await evaluate(async ()=>{
    const q=s=>document.querySelector(s),table=q('#states table'),rows=()=>Array.from(table.tBodies[0].rows);
    const name='巡检, "同名" 工单';
    const input=(selector,value)=>{
      const field=q(selector);field.value=value;field.dispatchEvent(new Event('input',{bubbles:true}));
    };
    const overlay=id=>PersonalDesign.get(q(id),'overlay');
    const report=[];
    for (const place of ['三楼南侧','四楼北侧']) {
      overlay('#create').open();
      input('#new-title',name);input('#new-place',place);input('#new-due','2026-12-23T12:00');
      q('#new-worker').value='';
      if (!(await overlay('#create').run('confirm'))) return ['新建工单失败'];
    }
    input('#search',name);
    const pair=rows().map(r=>r.dataset.id);
    if (new Set(pair).size!==2) return ['同名工单没有唯一 ID'];
    const all=table.querySelector('[data-select-all]');
    all.click();
    const download=HTMLAnchorElement.prototype.click,create=URL.createObjectURL;
    let file;
    try {
      URL.createObjectURL=blob=>{file=blob;return create.call(URL,blob)};
      HTMLAnchorElement.prototype.click=function(){if(!this.download)download.call(this)};
      await PersonalDesign.get(q('#csv'),'loading-button').run();
      const csv=await file.text();
      if (csv.split('"巡检, ""同名"" 工单"').length!==3 || !pair.every(id=>csv.includes('GW-'+id)))
        report.push('同名行 CSV 转义或编号');
    } finally {
      HTMLAnchorElement.prototype.click=download;URL.createObjectURL=create;
    }
    input('#search','GW-'+pair[1]);
    q('#bulk-assign').focus();
    q('#bulk-assign').click();
    const who=q('#who');
    who.value=[...who.options].find(opt=>opt.value&&!opt.disabled).value;
    if (!(await overlay('#editor').run('confirm'))) return ['分派提交失败'];
    if (!q('#selection').hidden || document.activeElement.closest('tr')?.dataset.id!==pair[1])
      report.push('提交后的焦点和选择');
    input('#search',name);
    const state=Object.fromEntries(rows().map(r=>[r.dataset.id,r.dataset.status]));
    if (state[pair[0]]!=='0' || state[pair[1]]!=='1') report.push('筛选后误处理了同名工单');
    return report;
  });
  assert.deepEqual(status,[],'批量分派实际提交');
}

async function layerChecks() {
  const row = '#layers > .pds-reorder-item';
  const value = await evaluate(s => {
    const rows = document.querySelectorAll(s);
    rows[0].focus();
    return rows[3].dataset.value;
  }, row);
  await key('Enter', 13);
  await click(row + ':nth-child(4)');
  for (const [arrow, code, index] of [['ArrowDown', 40, 4], ['ArrowUp', 38, 3]]) {
    await key(arrow, code, 1);
    const actual = await evaluate(i => {
      const target = document.getElementById('layers').children[i];
      return [target.dataset.value, target === document.activeElement, target.getAttribute('aria-current')];
    }, index);
    assert.deepEqual(actual, [value, true, 'true'], 'U46 选中对象、键盘焦点与图层顺序');
  }
  const selection = () => evaluate(() => {
    const list = document.getElementById('layers');
    return [
      [...list.children].map(el => el.dataset.value),
      list.querySelector('[aria-current=true]')?.dataset.value,
      document.activeElement.dataset.action || document.activeElement.tagName
    ];
  });
  await evaluate(() => document.querySelector('#layers [aria-current=true] [data-action=lock]').focus());
  const before = await selection();
  await key('ArrowDown', 40, 1);
  assert.deepEqual(await selection(), before, 'U46 行内按钮不响应排序快捷键');
  for (const outside of [false, true]) {
    if (outside) await evaluate(() => document.activeElement.blur());
    const original = await selection();
    const { x, y, end } = await evaluate(s => {
      const list = document.querySelectorAll(s), r = list[1].getBoundingClientRect();
      return { x: r.left + 30, y: r.top + r.height / 2, end: list[4].getBoundingClientRect().top };
    }, row);
    const mouse = (type, y, buttons) =>
      send('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons, clickCount: 1 });
    await mouse('mousePressed', y, 1);
    await mouse('mouseMoved', end, 1);
    assert(await evaluate(() => !!document.querySelector('#layers [data-dragging]')));
    await key('Escape', 27);
    await mouse('mouseReleased', end, 0);
    assert.deepEqual(await selection(), original, 'U46 取消拖动保留原顺序、选择和焦点');
  }
}

// Measure the real samples. Keep visual judgement out of the shared component inspector.
async function desktopLayout(name) {
  const panels={
    '01':['#rail','#prose'], '02':['#left','#desk','#right'], gallery:['.lab-side','#gallery'],
    '04':['.mat','.notes'], '05':['#metrics','#mix'], '06':['#left','#desk','#right']
  }[name];
  if (!panels) return;
  const report=[];
  let readingWidth;
  for (const view of desktops) {
    await viewport(view);
    const result=await evaluate(selectors=>{
      const boxes=selectors.map(s=>document.querySelector(s).getBoundingClientRect());
      const fits=boxes.every((r,i)=>r.width>0 && r.height>0 && r.left>=0 && r.right<=innerWidth+1 &&
        (!i || boxes[i-1].right<=r.left+1));
      const issues=PersonalDesign.checkGeometry(document,['U39']).issues;
      return {size:[innerWidth,innerHeight,devicePixelRatio],fits:fits && document.documentElement.scrollWidth<=innerWidth+1,
        widths:boxes.map(r=>Math.round(r.width)),issues};
    },panels);
    const label=name+' '+view.label;
    assert.deepEqual(result.size,[view.width,view.height,view.deviceScaleFactor],label);
    assert(result.fits,label+' 分栏重叠或越界');
    assert.deepEqual(result.issues,[],label+' 侧栏');
    const [left,center,right]=result.widths;
    if (name==='01' && view.width>=views.qhd.width) {
      readingWidth ??= center;
      assert.equal(center,readingWidth,label+' 正文达到行宽上限后仍随视口拉长');
    }
    if (right) assert(center>Math.max(left,right),label+' 辅助面板挤占主区');
    report.push(view.label+' '+result.widths.join('/'));
  }
  console.log(name,'分栏宽度',report.join(' · '));
  await viewport();
}

// Allow scrolling to an action and verify both routes in split view.
async function routeChecks(name) {
  const routes = {
    '01': ['#focus', '#split', '#focus[aria-checked=true]'],
    '02': ['#create [data-overlay-trigger]', '#create [data-overlay-dismiss=cancel]', '#create[data-open=true]'],
    gallery: ['#compare-open', '#compare-close', '#compare-close'],
    '04': ['#layout [data-value=grid]', '#layout [data-value=focus]', '#grid:not([hidden])'],
    '05': ['#rules [data-anchor-trigger]', '#rules [data-anchor-trigger]', '#rules[data-open=true]'],
    '06': ['#preview', '#leave', '#leave']
  };
  if (!routes[name]) return;
  const [open, back, shown] = routes[name];
  const check = selector => reach({evaluate,until},selector);
  const state = opened => until(()=>evaluate(({shown,opened})=>
    Boolean(document.querySelector(shown)?.getClientRects().length)===opened &&
    document.documentElement.scrollWidth<=innerWidth+1,{shown,opened}),name+' '+(opened?'打开':'返回'));
  await viewport(views.split);
  await state(false);
  if (name === '05' || name === '06') await check('#export');
  if (name==='02') {
    const all='#states table [data-select-all]';
    await check(all);
    await click(all);
    await check('#csv button');
    await check('#bulk-assign');
    await click('#bulk-assign');
    await until(()=>evaluate(()=>document.querySelector('#editor').dataset.open==='true'),'窄屏批量分派');
    await key('Escape',27);
    await until(()=>evaluate(()=>document.querySelector('#editor').dataset.open==='false'),'窄屏取消分派后返回');
    await check('#bulk-clear');
    await click('#bulk-clear');
  }
  await check(open);
  await click(open);
  await state(true);
  await check(back);
  await click(back);
  await state(false);
  await check(open);
}

async function sampleSizes() {
  const view='.studio-sample:not([hidden])';
  const frame=()=>evaluate(s=>{
    const win=document.querySelector(s+' iframe').contentWindow;
    return [win.innerWidth,win.innerHeight];
  },view);
  assert.deepEqual(await frame(),[views.desktop.width,views.desktop.height],'样板默认展示内屏网页内容区');
  for (const [mode,{width,height}] of Object.entries(views).reverse()) {
    await click(view+' [data-value="'+mode+'"]');
    assert.deepEqual(await frame(),[width,height],mode);
  }
  await viewport(views.split);
  for (const selector of ['[data-value="split"]','[data-value="desktop"]']) {
    await click(view+' '+selector);
    assert(await evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'分屏预览切换溢出');
  }
  await viewport();
}

// U36 只量演示台。按当前实际排的卡片分组，内嵌的长按、悬停目标无需移到操作行。
async function previewRows() {
  for (const view of desktops) {
    await viewport(view);
    const gaps = await evaluate(() => {
      const rows = new Map(), errors = [];
      for (const card of document.querySelectorAll('#cards > .lab-card:not([hidden])')) {
        const demo = card.querySelector('.pds-demo');
        const stage = demo.querySelector('.stage,.pds-feedback,.pds-material,.pds-overlay-viewport,.pds-toast-viewport,.pds-fab');
        const button = demo.querySelector('.pds-demo-controls button,.pds-button[data-overlay-trigger],.pds-button[data-toast-trigger]');
        const row = card.offsetTop;
        if (!stage || !stage.offsetHeight) {
          errors.push(card.id + ' 未找到预览区');
          continue;
        }
        const face = stage.getBoundingClientRect();
        const edges = { top:face.top, bottom:face.bottom, caption:card.querySelector('.lab-card-caption').getBoundingClientRect().top };
        if (button) {
          edges.action = button.getBoundingClientRect().top;
          if (edges.action < face.bottom) errors.push(card.id + ' 操作挤入预览');
        }
        if (!rows.has(row)) rows.set(row, {});
        const ref = rows.get(row);
        for (const [key, value] of Object.entries(edges)) {
          ref[key] ??= value;
          if (Math.abs(ref[key] - value) > 1) errors.push(card.id + ' ' + key + ' 偏差 ' + (value-ref[key]));
        }
      }
      return errors;
    });
    assert.deepEqual(gaps, [], 'U36 同排预览或操作错位 ' + view.label);
  }
  await viewport();
}

async function dropdownPreview() {
  const trigger = '#effect-08 [data-anchor-trigger]', field = '#effect-08 select';
  await send('Input.dispatchMouseEvent', { type:'mouseMoved', x:0, y:0 });
  await evaluate(() => document.getElementById('effect-08').scrollIntoView({ block:'center', behavior:'instant' }));
  const [button, select] = await evaluate((...selectors) => selectors.map(selector => {
    const el = document.querySelector(selector), text = getComputedStyle(el);
    const layers = el.matches('select') ? [text, getComputedStyle(el.parentElement)] : [text];
    const clear = 'rgba(0, 0, 0, 0)';
    const face = layers.find(s => s.backgroundColor !== clear || s.backgroundImage !== 'none');
    const border = layers.find(s => s.borderWidth === '1px' && s.borderStyle === 'solid' && s.borderColor !== clear)?.borderColor;
    return { font:text.fontSize, height:el.getBoundingClientRect().height, border,
      fill:face?.backgroundColor, image:face?.backgroundImage, radius:face?.borderRadius, shape:face?.cornerShape,
      shadows:layers.map(s => s.boxShadow).filter(shadow => shadow !== 'none') };
  }), trigger, field);
  assert.deepEqual(select, button, '08 单选与操作菜单触发器的可见表面应一致');
  assert(button.font === '14px' && button.height === 42 && button.border &&
    button.fill && button.image === 'none' && parseFloat(button.radius) > 0 && !button.shadows.length,
    '08 默认 14px、42px，表单细描边，常态无按钮式渐变和投影');
  await click(trigger);
  await until(() => evaluate(() => {
    const demo = document.getElementById('effect-08'), menu = demo.querySelector('[role=menu]');
    const icon = demo.querySelector('.pds-select-chevron');
    const { issues, pending } = PersonalDesign.checkGeometry(demo, ['U02','U28','U40']);
    return icon && !menu.hidden && menu.scrollHeight <= menu.clientHeight + 1 &&
      !issues.length && !pending.length && new DOMMatrixReadOnly(getComputedStyle(icon).transform).a < -.999;
  }), 'U28 菜单应能完整展开，箭头朝上');
  await key('Escape', 27);
  await until(() => evaluate(() => {
    const icon = document.querySelector('#effect-08 .pds-select-chevron');
    return !icon.getAnimations().length && getComputedStyle(icon).transform === 'none' &&
      document.activeElement === icon.parentElement;
  }), 'U28 关闭时箭头复位并归还焦点');
  await click(field);
  await until(() => evaluate(s => document.querySelector(s).getAttribute('aria-expanded') === 'true', field), '08 单选展开');
  await key('End', 35);
  await key('Enter', 13);
  assert(await evaluate(s => {
    const el = document.querySelector(s);
    return el.selectedIndex === el.options.length - 1 && document.activeElement === el;
  }, field), '08 单选保留原生值与焦点');
  await evaluate(() => document.getElementById('gallery').scrollTo({ top:0, behavior:'instant' }));
}

// Feed the CLI's actual groups and choices to the running gallery.
async function galleryChoices() {
  const list=group=>JSON.parse(execFileSync('python3',['-B','.agents/skills/personal-frontend/scripts/pds.py',
    'brief','--list',group],{encoding:'utf8'}));
  const scenes=()=>evaluate(()=>[...document.querySelectorAll('[data-scene]:not([hidden])')].map(b=>b.dataset.scene).sort());
  const visibleCards=()=>evaluate(()=>[...document.querySelectorAll('#cards > :not([hidden])')].map(el=>el.id).sort());
  const choose=async selector=>{
    await reach({evaluate,until},selector);
    await click(selector);
  };
  await choose('#all');
  assert.deepEqual(await scenes(),list('动效').groups.sort(),'使用场景与取材目录一致');
  await choose('#early');
  const groups=list('空间动效').groups.sort();
  assert.deepEqual(await scenes(),groups,'空间动效分组与取材目录一致');
  const ids=group=>list(group).options.map(row=>'effect-'+row.id).sort();
  assert.deepEqual(await visibleCards(),ids(groups.join(',')),'预先可见的动效');
  for (const group of groups) {
    const selector='[data-early][data-scene="'+group+'"]';
    await choose(selector);
    assert.deepEqual(await visibleCards(),ids(group),group+' 实际筛选');
    await choose(selector);
  }
  await choose('#all');
}

async function galleryChecks() {
  await viewport(views.qhd);
  const preview = await evaluate(() => {
    const input = document.querySelector('#lab-search');
    input.value = '62';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    const section = document.querySelector('#page-examples');
    const applied = document.querySelector('#only-applied');
    if (!section.hidden) return false;
    applied.click();
    const stage = document.querySelector('#effect-62 .stage').getBoundingClientRect();
    const examples = section.getBoundingClientRect();
    applied.click();
    return stage.width > 0 && stage.width <= 580 && examples.left > stage.right && examples.width > 0;
  });
  assert(preview, 'U25 搜索单个小控件时，勾选「有整页实例」后才并排展示预览和实例');
  await viewport(hdSplit);
  const trigger = '#effect-62 [data-detail]';
  const rail = await evaluate(() => document.querySelector('.lab-side').offsetWidth);
  await click(trigger);
  await key('Tab', 9);
  assert(await evaluate(() => {
    const el = document.activeElement, r = el.getBoundingClientRect();
    const info = document.querySelector('#inspector').getBoundingClientRect();
    const gallery = document.querySelector('#gallery');
    return el.closest('#effect-62') && el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) &&
      info.width > 0 && gallery.getBoundingClientRect().right <= info.left + 1 &&
      gallery.scrollWidth <= gallery.clientWidth + 1 &&
      document.querySelector('#compare-open').getBoundingClientRect().bottom <= info.top;
  }), 'U48 资料遮挡预览、工具或焦点');
  for (const value of [1, 2]) {
    const selector = '#effect-62 button[data-value="' + value + '"]';
    await click(selector);
    assert.equal(await evaluate(s => document.querySelector(s).getAttribute('aria-checked'), selector), 'true');
  }
  assert.equal(await evaluate(() => document.querySelector('.lab-side').offsetWidth), rail);
  await key('Escape', 27);
  await viewport(views.split);
  await click(trigger);
  assert(await evaluate(() => !document.querySelector('#gallery').offsetWidth &&
    document.activeElement.id === 'close-detail'), 'U48 狭窄窗口仍能聚焦隐藏内容');
  await key('Escape', 27);
  assert(await evaluate(s => document.activeElement === document.querySelector(s) &&
    document.querySelector('#effect-62 [aria-checked=true]').dataset.value === '2', trigger),
    'U48 退出资料未恢复焦点或丢失了选择');
  await viewport();
  await evaluate(s => {
    const input = document.querySelector('#lab-search');
    input.value = '';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    document.querySelector(s).click();
    document.querySelector('#effect-62 [aria-checked=true]').focus();
  }, trigger);
  await viewport(views.split);
  assert.equal(await evaluate(() => document.activeElement.id), 'close-detail', 'U48 收窄时焦点丢失');
  await viewport(hdSplit);
  assert(await evaluate(() => {
    const card = document.querySelector('#effect-62').getBoundingClientRect();
    const box = document.querySelector('#gallery').getBoundingClientRect();
    return card.height > 0 && card.top >= box.top - 1 && card.bottom <= box.bottom + 1;
  }), 'U48 重新分列后选中预览离开可视区');
  await key('Escape', 27);
  await viewport();
}

async function actionChecks() {
  const failures = await evaluate(async () => {
    const api = PersonalDesign, kind = 'loading-button';
    const root = document.querySelector('[data-pds-feedback="loading-button"]').cloneNode(true);
    root.removeAttribute('id');
    const button = root.querySelector('[data-feedback-run]');
    const errors = [], requests = [], results = [];
    const check = (ok, label) => { if (!ok) errors.push(label); };
    const state = (handle, busy) => handle.getBusy() === busy && button.disabled === busy &&
      button.classList.contains('loading') === busy &&
      [root, button].every(el => el.getAttribute('aria-busy') === (busy ? 'true' : null));
    const submit = ({signal}) => new Promise((resolve, reject) => requests.push({signal, resolve, reject}));
    const nextTurn = () => new Promise(done => setTimeout(done, 0));
    function respond(e) {
      const {detail} = e;
      detail.respondWith(submit(detail));
      let duplicate = false;
      try { detail.respondWith(true); } catch { duplicate = true; }
      check(duplicate, detail.action + ' 重复响应未被拒绝');
    }
    root.addEventListener('pds:action', e => {
      check(e.detail.action === 'submit' && e.detail.value === root.dataset.value, '提交动作或业务值改变');
      respond(e);
    });
    root.addEventListener('pds:result', e => results.push(e.detail.result));
    document.body.append(root);
    try {
      const old = api.create(kind, root, {
        onAction(action, context) {
          const response = submit(context);
          old.destroy();
          return response;
        }
      });
      const stopped = await Promise.race([old.run(), nextTurn()]);
      check(stopped === false && requests[0].signal.aborted && !api.get(root, kind), '同步销毁仍等待请求');
      check(state(old, false), '同步销毁后残留 disabled、loading 或 aria-busy');

      api.mount(root);
      const current = api.get(root, kind);
      old.destroy();
      check(current && current !== old && api.get(root, kind) === current, '旧句柄误删新实例');
      api.mount(root);
      check(api.get(root, kind) === current, '重复挂载未复用新实例');
      if (errors.length) return errors;

      const pending = current.run();
      check(state(current, true) && await current.run() === false && requests.length === 2, '等待中重复提交');
      check(current.cancel() && requests[1].signal.aborted && await pending === false && state(current, false),
        '取消请求未复原');
      const retry = current.run();
      requests[0].reject(new Error('已销毁的请求'));
      requests[1].resolve('已取消的请求');
      await nextTurn();
      check(state(current, true) && !results.length && root.querySelector('[data-feedback-status]').hidden,
        '迟到响应干扰新请求');
      requests[2].resolve('重试成功');
      check(await retry === true && state(current, false) && results.length === 1 && results[0] === '重试成功',
        '重挂后应只提交一次有效结果');
      // An abort listener may synchronously replace this control and submit again.
      const replaced = current.run();
      requests.at(-1).signal.addEventListener('abort', () => {
        current.destroy();
        api.mount(root);
        api.get(root, kind).run();
      }, {once:true});
      current.cancel();
      check(await replaced === false && state(api.get(root, kind), true), '旧请求取消时清掉了新按钮的忙态');
    } finally {
      api.destroy(root);
      root.remove();
    }

    const dialog = document.querySelector('#effect-02 [data-pds-overlay]').cloneNode(true);
    const trigger = dialog.querySelector('[data-overlay-trigger]'), panel = dialog.querySelector('[role=dialog]');
    const confirm = dialog.querySelector('[data-overlay-action]'), action = confirm.dataset.overlayAction;
    const clean = () => !panel.hasAttribute('aria-busy') && !confirm.hasAttribute('aria-disabled') &&
      !confirm.hasAttribute('aria-busy') && document.activeElement === trigger;
    document.body.append(dialog);
    try {
      let signal;
      const old = api.create('overlay', dialog, {onAction(name, context) {
        check(name === action && context.root === dialog, '确认动作或根节点改变');
        signal = context.signal;
        old.destroy();
        return Promise.reject(new Error('同步退出后失败'));
      }});
      trigger.click();
      check(await old.run(action) === false && signal.aborted && !api.get(dialog, 'overlay') && clean(),
        '同步销毁对话框未清理或归还焦点');

      api.mount(dialog);
      const current = api.get(dialog, 'overlay');
      dialog.addEventListener('pds:action', respond);
      trigger.click();
      confirm.focus();
      const pending = current.run(action);
      const request = requests.at(-1);
      check(current.getBusy() && confirm.ariaDisabled === 'true' && document.activeElement === confirm &&
        await current.run(action) === false, '对话框等待时失焦或重复提交');
      current.close();
      check(request.signal.aborted && clean() && !current.getBusy(), '对话框取消后仍在等待或未归还焦点');
      trigger.click();
      check(await Promise.race([pending, nextTurn()]) === false, '关闭后仍在等待旧请求');
      request.resolve(true);
      await nextTurn();
      check(current.getOpen() && panel.contains(document.activeElement), '旧响应关闭了重开的对话框');
      const retry = current.run(action);
      requests.at(-1).resolve(true);
      check(await retry === true && !current.getOpen() && clean(), '确认后未关闭对话框或未归还焦点');
      trigger.click();
      dialog.addEventListener('pds:action', e => {
        e.detail.signal.addEventListener('abort', () => current.open(), {once:true});
        current.close();
      }, {once:true});
      check(await current.run(action) === false && current.getOpen() && trigger.ariaExpanded === 'true' &&
        !panel.inert && panel.contains(document.activeElement), '取消时重开对话框后界面与焦点未恢复');
      return errors;
    } finally {
      api.destroy(dialog);
      dialog.remove();
    }
  });
  assert.deepEqual(failures, [], '02 对话框与 59 加载按钮的动作、销毁和取消');
}

// Exercise the public entry directly, without the page's automatic mount.
async function interactions() {
  const field = await evaluate(() => {
    const slot = document.querySelector('[data-pds-theme-picker]').cloneNode(true);
    document.body.append(slot);
    const theme = PersonalDesign.create('theme', slot).getValue();
    PersonalDesign.destroy(slot);
    slot.remove();
    const input = document.createElement('input');
    input.className = 'pds-input';
    input.id = 'smoke-field';
    input.style.cssText = 'position:fixed;top:120px;left:140px;width:240px;z-index:9999';
    document.body.append(input);
    return { theme, border: getComputedStyle(input).borderColor };
  });
  assert.equal(field.theme, 'dark');
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased'])
    await send('Input.dispatchMouseEvent', { type, x: 200, y: 140, button: 'left', clickCount: 1 });
  await until(
    () =>
      evaluate(before => {
        const el = document.activeElement,
          s = getComputedStyle(el);
        return el.id === 'smoke-field' && s.borderColor !== before && s.boxShadow !== 'none';
      }, field.border),
    '鼠标输入焦点'
  );
  await evaluate(() => document.getElementById('smoke-field').remove());
  for (const type of ['keyDown', 'keyUp'])
    await send('Input.dispatchKeyEvent', { type, key: '/', code: 'Slash', windowsVirtualKeyCode: 191 });
  assert.equal(
    await evaluate(
      () =>
        document.activeElement.id === 'lab-search' && document.activeElement.closest('.pds').dataset.pdsFocus === 'keyboard'
    ),
    true
  );
  const {results,tickets} = await evaluate(() => {
    const input = document.querySelector('#lab-search');
    const search = query => {
      input.value = query;
      input.dispatchEvent(new Event('input', { bubbles: true }));
      return [...document.querySelectorAll('#cards > :not([hidden])')].map(n => n.id);
    };
    return {tickets:search('工单列表与批量选择'),results:['effect-08','02','下拉筛选，drag and drop','查无此项'].map(search)};
  });
  assert(tickets.includes('effect-53') && !tickets.includes('effect-41'),'工单批量选择应命中复选框并排除数字滚动');
  assert.deepEqual(results, [['effect-08'], ['effect-02'], ['effect-08','effect-55'], []],
    '动效编号、中英文关键词和空结果');
  await galleryChoices();
  await galleryChecks();
  verified.add(62);
  await actionChecks();
  verified.add(2);
  verified.add(59);
  const result = await evaluate(async () => {
    const status = document.querySelector('#effect-55 [data-demo-status]'),
      card = status.closest('[data-case]'),
      height = card.offsetHeight;
    status.textContent = '已完成排序';
    const stable = card.offsetHeight === height;
    status.textContent = '';
    const fitted = [];
    const toolbar = document.createElement('div');
    toolbar.style.display = 'flex';
    document.body.append(toolbar);
    for (const kind of ['loading-button', 'copy-button']) {
      const box = document.querySelector('[data-pds-feedback="' + kind + '"]').cloneNode(true);
      box.removeAttribute('id');
      box.dataset.pdsInline = 'true';
      box.dataset.successLabel = 'Saved and synchronized';
      const b = box.querySelector('[data-feedback-run]');
      b.querySelector('span').textContent = '存';
      toolbar.append(box);
      const api = PersonalDesign.create(kind, box, { onCopy: () => true, onAction: () => true });
      const width = b.offsetWidth;
      await (kind === 'loading-button' ? api.run() : api.copy());
      const ok =
        b.offsetWidth > width &&
        b.scrollWidth <= b.clientWidth + 1 &&
        b.getAttribute('aria-label') === box.dataset.successLabel;
      api.cancel();
      fitted.push(ok && b.offsetWidth === width);
      PersonalDesign.destroy(box);
      box.remove();
    }
    toolbar.remove();
    return [stable, ...fitted];
  });
  assert.deepEqual(result, [true, true, true], '排序状态或长文案反馈影响布局');
  verified.add(60);

  // A closed lightbox cannot expose a clipped layer or a missing navigation control.
  const photo = await evaluate(async () => {
    const host = document.createElement('div');
    host.style.cssText = 'transform:translateZ(0);width:320px;height:100px;overflow:hidden';
    const box = document.querySelector('#effect-10 [data-pds-lightbox]').cloneNode(true);
    box.removeAttribute('data-overlay-local');
    host.append(box);
    document.body.append(host);
    PersonalDesign.mount(box);
    try {
      const viewer = PersonalDesign.get(box, 'lightbox');
      viewer.open(0);
      box.querySelector('[data-lightbox-next]').click();
      while (box.dataset.imageState === 'loading') await new Promise(requestAnimationFrame);
      await box.querySelector('[data-lightbox-image]').decode();
      const layer = box.querySelector('[data-overlay-layer]').getBoundingClientRect();
      const next = box.querySelector('[aria-expanded="true"]').dataset.lightboxIndex;
      box.querySelector('[role="dialog"]').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft' }));
      return [
        layer.height >= document.documentElement.clientHeight,
        next,
        box.querySelector('[aria-expanded="true"]').dataset.lightboxIndex
      ];
    } finally {
      PersonalDesign.destroy(box);
      host.remove();
    }
  });
  assert.deepEqual(photo, [true, '1', '0'], '变换容器中的灯箱被裁切或翻页失效');
  verified.add(10);
}

async function materialChecks() {
  await send('Input.dispatchMouseEvent', {type:'mouseMoved', x:2, y:2});
  await key('Tab', 9);
  await evaluate(installMaterialChecks);
  for (const group of [controlChecks, surfaceChecks, scrollChecks, feedbackChecks]) await evaluate(group);
  const passed = await evaluate(() => {
    const {passed} = window.materialChecks;
    delete window.materialChecks;
    return passed;
  });
  for (const id of passed) verified.add(id);
}

try {
  // Give a cold CI browser time to start, then reuse the blank tab opened by spawn.
  const { product } = await send('Browser.getVersion', {}, null, 45000);
  console.log(product, 'ready');
  let targetId;
  await until(async () => {
    const { targetInfos } = await send('Target.getTargets');
    targetId = targetInfos.find(t => t.type === 'page' && t.url === 'about:blank')?.targetId;
    return targetId;
  }, '浏览器初始页');
  sessionId = (await send('Target.attachToTarget', { targetId, flatten: true })).sessionId;
  for (const domain of ['Page', 'Runtime', 'Log']) await send(domain + '.enable');
  for (const name of selected) {
    await viewport();
    const href = url + encodeURI(pages[name]);
    await send('Page.navigate', { url: href });
    await until(
      () =>
        evaluate(
          target =>
            location.href === target &&
            document.readyState === 'complete' &&
            !!window.PersonalDesign?.get(document.querySelector('[data-pds-theme-picker]'), 'theme'),
          href
        ),
      name
    );
    await until(() => evaluate(async () => {
      return await window.PersonalDesign.checkReady === true && typeof window.PersonalDesign.checkGeometry === 'function';
    }), name + ' 本机几何检查器');
    await sidebarChecks(name);
    const handbook=name==='handbook' && JSON.parse(fs.readFileSync(base+'/source/system.json','utf8'));
    if (handbook) await parameterChecks(handbook);
    if (name==='comparison') await sampleSizes();
    for (const theme of ['clay','dark']) {
      await viewport();
      const active = await evaluate(async value => {
        await document.fonts.ready;
        const picker = document.querySelector('[data-pds-theme-picker]'),
          api = PersonalDesign.get(picker, 'theme');
        api.setTheme(value);
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        return picker.closest('[data-pds-project]').dataset.pdsTheme;
      }, theme);
      assert.equal(active, theme);
      if (handbook) {
        const roles=['canvas','ink','search-fill','segment-fill'];
        const shown=await evaluate(keys=>keys.map(key=>
          document.querySelector('#token-'+key+' [data-pds-token-value]').textContent.trim().toLowerCase()),roles);
        assert.deepEqual(shown,roles.map(key=>
          (handbook.themes[theme].tokens[key] ?? handbook.tokens[key].value).toLowerCase()),theme+' 参数表随模式更新');
      }
      let report;
      await until(
        async () => {
          report = await evaluate(() => PersonalDesign.checkGeometry());
          return !report.pending.length && !report.issues.length;
        },
        name + ' ' + theme
      ).catch(e => {
        console.error(report);
        throw e;
      });
      assert(report.checked > 0, name + ' ' + theme + ' 未实际测量控件');
      for (const w of report.warnings || []) console.warn(name, theme, w.id, w.control, w.reason);
      assert(
        await evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
        name + ' 整页横向溢出'
      );
      if (name==='02' || name==='05') await rowHover(name);
      if (name==='02') await orderWorkflow();
      if (name==='05') await analyticsWorkflow();
    }
    await desktopLayout(name);
    await routeChecks(name);
    await viewport();
    if (name === '05') await selectionProbes();
    await selectChecks(name);
    if (name === 'gallery') {
      await previewRows();
      await dropdownPreview();
      await interactions();
      await materialChecks();
    }
    if (name === 'reference') {
      await evaluate(() => { location.hash = 'reference-material-effect-60'; });
      await until(() => evaluate(() => {
        const root = document.getElementById('reference-copy-feedback');
        const report = PersonalDesign.checkGeometry(root, ['U12']);
        return report.matched.includes('U12') && !report.pending.length && !report.issues.length;
      }), 'U12 打开复制示例，测量默认文字位置');
      await foundationControls();
      await referenceChecks();
      await tableContract();
      await lifecycleChecks();
    }
    if (name === '02') {
      await layoutAdvice(['U39','U41','U49','U50','U51']);
      await ordersChecks();
      await assignTickets();
      await ticketExportChecks({viewport,evaluate,visit:async query=>{
        const href=url+encodeURI(pages['02'])+query;
        await send('Page.navigate',{url:href});
        await until(()=>evaluate(target=>location.href===target && !!document.querySelector('#states tbody tr'),href),'工单列表');
      }});
    }
    if (name === '06') await layerChecks();
    assert.deepEqual(errors, [], name);
    console.log(name, '浅深模式页面操作检查通过');
  }
  if (selected.includes('reference')) {
    await independentEntries();
    await exampleChecks({work,errors,viewport,click,evaluate,until,key,mouse,
      visit:url=>send('Page.navigate',{url}),insert:text=>send('Input.insertText',{text})});
  }
  if (react) await reactHost();
  if (selected.includes('gallery') || selected.includes('reference')) {
    const catalog = JSON.parse(fs.readFileSync(base + '/materials/catalog.json', 'utf8')).cases;
    const missed = catalog.filter(c => !verified.has(c.number)).map(c => c.id);
    console.log('材料行为验证通过 ' + (catalog.length - missed.length) + '/' + catalog.length,
      missed.length ? '未运行 ' + missed.join(' ') : '');
    if (selected.includes('gallery') && selected.includes('reference')) {
      assert.equal(new Set(catalog.map(c=>c.number)).size,73,'素材目录应有 73 个独立编号');
      assert.deepEqual(missed, [], '有材料未执行行为验证');
    }
  }
} finally {
  const running = () => chrome.pid && chrome.exitCode === null && chrome.signalCode === null;
  if (running()) {
    const exited = once(chrome, 'exit').catch(() => {});
    const waitForExit = () => Promise.race([exited, delay(2000, null, { ref: false })]);
    await send('Browser.close', {}, null).catch(() => {});
    await waitForExit();
    // A slow shutdown can write the profile back after removal. Wait even after signaling it.
    if (running() && chrome.kill()) await waitForExit();
    if (running() && chrome.kill('SIGKILL')) await exited;
  }
  for (const stream of chrome.stdio) stream?.destroy();
  fs.rmSync(profile, { recursive: true, force: true, maxRetries: 3 });
}
