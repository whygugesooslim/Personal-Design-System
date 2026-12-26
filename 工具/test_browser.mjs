// Run against 工具/preview.py. Only Node and an installed Chromium browser are needed.
import assert from 'node:assert/strict';
import { spawn, execFileSync } from 'node:child_process';
import { once } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';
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
const selected = process.argv.slice(2);
if (selected.includes('all')) selected.splice(0, selected.length, ...Object.keys(pages));
assert(
  selected.length && selected.every(k => Object.hasOwn(pages, k)),
  '需要指定预览页：' + Object.keys(pages).join(' ') + ' 或 all'
);
const preview = JSON.parse(execFileSync('python3', ['-B', '工具/preview.py', 'status'], { encoding: 'utf8' }));
assert(preview.running, '请先开启本库的本机预览');
const url = preview.origin;
// A changed page always needs its layout and button labels checked, even if static cases were reused.
const cases =
  process.env.PDS_CASES === undefined
    ? null
    : [...new Set(['U24', 'U30', 'U43', ...process.env.PDS_CASES.split(/\s+/).filter(Boolean)])];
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
  assert.equal(field.theme, 'neutral');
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
        document.activeElement.id === 'lab-search' && document.documentElement.dataset.pdsFocus === 'keyboard'
    ),
    true
  );
  for (const query of [
    '不要数字滚动',
    '搜索结果数量变化',
    '统计口径',
    'tabs and drawer',
    'export data without toast'
  ]) {
    const cli = JSON.parse(
      execFileSync(
        'python3',
        [
          '-B',
          '.agents/skills/personal-frontend/scripts/pds.py',
          'search',
          query,
          '--compact',
          '--limit',
          '20'
        ],
        { encoding: 'utf8' }
      )
    );
    const ids = cli.results.map(r => r.id).filter(id => id.startsWith('effect-'));
    const actual = await evaluate(q => {
      const input = document.querySelector('#lab-search');
      input.value = q;
      input.dispatchEvent(new Event('input', { bubbles: true }));
      return [...document.querySelectorAll('#cards > :not([hidden])')].map(n => n.id);
    }, query);
    assert.deepEqual(actual, ids, query);
  }
  await evaluate(() => {
    const input = document.querySelector('#lab-search');
    input.value = '';
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });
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

  // A closed lightbox cannot expose a clipped layer or a missing navigation control.
  if (cases && !cases.some(id => ['U19', 'U29'].includes(id))) return;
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
  await send('Emulation.setDeviceMetricsOverride', {
    width: 1512,
    height: 982,
    deviceScaleFactor: 1,
    mobile: false
  });
  for (const name of selected) {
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
    for (const theme of ['clay', 'neutral']) {
      const active = await evaluate(async value => {
        await document.fonts.ready;
        const picker = document.querySelector('[data-pds-theme-picker]'),
          api = PersonalDesign.get(picker, 'theme');
        api.setTheme(value);
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        return picker.closest('[data-pds-project]').dataset.pdsTheme;
      }, theme);
      assert.equal(active, theme);
      let report;
      await until(
        async () => {
          report = await evaluate(ids => PersonalDesign.checkGeometry(document, ids), cases);
          return !report.pending.length && !report.issues.length;
        },
        name + ' ' + theme
      ).catch(e => {
        console.error(report);
        throw e;
      });
      assert(
        await evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
        name + ' 整页横向溢出'
      );
    }
    if (name === 'gallery') await interactions();
    assert.deepEqual(errors, [], name);
    console.log(name, 'clay / neutral OK');
  }
} finally {
  const exited = once(chrome, 'exit').catch(() => {});
  if (chrome.pid && chrome.exitCode === null) {
    await send('Browser.close', {}, null).catch(() => chrome.kill());
    await Promise.race([exited, delay(2000, null, { ref: false })]);
    if (chrome.exitCode === null) chrome.kill();
  }
  for (const stream of chrome.stdio) stream?.destroy();
  fs.rmSync(profile, { recursive: true, force: true, maxRetries: 3 });
}
