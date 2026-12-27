// Both trials use the native form and the table's current eligible IDs. Only the transport is simulated.
const main = document.querySelector('main');
const form = main.querySelector('form'), table = main.querySelector('table');
const rows = new Map([...table.tBodies[0].rows].map(row => [row.dataset.id, row]));
const error = main.querySelector('#error'), result = main.querySelector('#result');
const { start, end } = form.elements;
const apply = main.querySelector('#apply'), retry = main.querySelector('#retry');
table.querySelector('thead input').dataset.selectAll = '';
for (const row of rows.values()) row.querySelector('input').dataset.rowSelect = '';
mount(document);
const control = PersonalDesign.get(table, 'table');
let valid = true, busy = false;

function targets(retrying) {
  return control.getState().selected.filter(id => {
    const row = rows.get(id);
    return !row.hidden && !row.hasAttribute('data-complete') && row.hasAttribute('data-failed') === retrying;
  });
}

function summary() {
  const visible = [...rows.values()].filter(row => !row.hidden);
  main.querySelector('#empty').hidden = !!visible.length;
  main.querySelector('#summary').textContent = valid
    ? visible.length + ' 条记录 · 已选 ' + control.getState().count + ' 条'
    : '保留上次有效结果';
  retry.hidden = !visible.some(row => row.hasAttribute('data-failed'));
  const primary = targets(true).length ? retry : apply;
  for (const action of [apply, retry]) {
    const button = action.querySelector('button');
    button.disabled = busy || !valid || !targets(action === retry).length;
    button.classList.toggle('pds-button--primary', action === primary);
  }
}

function filter() {
  if (busy) return;
  result.textContent = '';
  const field = !start.value ? start : !end.value || start.value > end.value ? end : null;
  valid = !field;
  for (const date of [start,end]) {
    date.setAttribute('aria-invalid', String(date === field));
    if (date === field) date.setAttribute('aria-describedby', 'error');
    else date.removeAttribute('aria-describedby');
  }
  error.textContent = !field ? '' : !field.value ? '请补全日期。' : '结束日期不能早于开始日期。';
  if (valid) {
    const groups = new Set(new FormData(form).getAll('group'));
    for (const row of rows.values()) {
      const date = row.querySelector('time').textContent;
      row.hidden = !groups.has(row.dataset.group) || date < start.value || date > end.value;
    }
    control.refresh();
  }
  summary();
}

async function submit(action, signal) {
  const ids = targets(action === retry);
  if (!valid || busy || !ids.length) return false;
  const untouched = control.getState().selected.filter(id => !ids.includes(id));
  busy = form.inert = table.inert = true;
  summary();
  result.textContent = '正在处理 ' + ids.length + ' 条记录…';
  await new Promise(resolve => {
    const timer = setTimeout(finish, 300);
    function finish() {
      clearTimeout(timer);
      signal.removeEventListener('abort', finish);
      resolve();
    }
    signal.addEventListener('abort', finish, {once:true});
  });
  busy = form.inert = table.inert = false;
  if (signal.aborted) {
    result.textContent = '本次操作已取消，保留原勾选。';
    summary();
    return false;
  }
  const failed = [];
  for (const id of ids) {
    const row = rows.get(id);
    const fail = row.hasAttribute('data-fail-once') && row.dataset.attempts === '0';
    row.dataset.attempts = String(Number(row.dataset.attempts) + 1);
    row.toggleAttribute('data-complete', !fail);
    row.toggleAttribute('data-failed', fail);
    row.querySelector('input').disabled = !fail;
    row.querySelector('[data-status]').textContent = fail ? main.dataset.failure : main.dataset.done;
    if (fail) failed.push(id);
  }
  control.refresh({selected:[...untouched,...failed]});
  result.textContent = '成功 ' + (ids.length - failed.length) + ' 条。' +
    (failed.length ? failed.join('、') + ' ' + main.dataset.failure + '，请重试。' : '');
  return {failed};
}

form.addEventListener('input', filter);
// A pointer-initiated reset can finish its default action after the event's microtasks.
form.addEventListener('reset', () => requestAnimationFrame(filter));
table.addEventListener('pds:selection', summary);
for (const action of [apply,retry]) {
  action.addEventListener('pds:action', event => {
    event.detail.respondWith(submit(action, event.detail.signal));
  });
  action.addEventListener('pds:result', event => {
    if (event.detail.result.failed.length) PersonalDesign.get(action, 'loading-button').cancel();
    summary();
    if (document.activeElement !== document.body && !action.contains(document.activeElement)) return;
    const button = retry.querySelector('button');
    (retry.hidden || button.disabled ? result : button).focus({preventScroll:true});
    main.querySelector('footer').scrollIntoView({block:'nearest'});
  });
}
filter();
