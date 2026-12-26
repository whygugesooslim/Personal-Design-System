import { PersonalDesign } from "./runtime.js";
/* Keep the native table. The application owns its records, comparison and rendering. */
PersonalDesign.register('table', 'table[data-pds-table]', (table, ctx, options) => {
  const buttons = () => [...table.querySelectorAll(':scope > thead > tr > th > button[data-sort]')];
  const header = () => table.querySelector(':scope > thead [data-select-all]');
  const emit = (type, detail) => table.dispatchEvent(new CustomEvent(type, { bubbles: true, detail }));
  let sort = null, current = null, selected = new Set();

  function records() {
    const seen = new Set();
    return [...table.querySelectorAll(':scope > tbody > tr[data-id]')].map(row => {
      const id = row.dataset.id;
      if (!id || seen.has(id)) throw new Error('表格需要唯一的行 ID：' + id);
      seen.add(id);
      const box = row.querySelector('input[data-row-select]');
      const eligible = box && !box.matches(':disabled') && !box.closest('[hidden],[inert]') &&
        row.getClientRects().length && getComputedStyle(row).visibility === 'visible';
      return { id, row, box, eligible };
    });
  }

  function state() {
    return { sort: sort && { ...sort }, current, selected: [...selected], count: selected.size };
  }

  function refresh(next = {}) {
    const rows = records();
    if ('sort' in next) sort = next.sort && { ...next.sort };
    if ('current' in next) current = next.current == null ? null : String(next.current);
    if ('selected' in next) selected = new Set([...next.selected].map(String));
    const eligible = rows.filter(item => item.eligible);
    selected = new Set(eligible.filter(item => selected.has(item.id)).map(item => item.id));
    for (const { id, row, box } of rows) {
      if (box) box.checked = selected.has(id);
      if (id === current) row.setAttribute('aria-current', 'true');
      else row.removeAttribute('aria-current');
    }
    const all = header();
    if (all) {
      all.checked = selected.size > 0 && selected.size === eligible.length;
      all.indeterminate = selected.size > 0 && !all.checked;
      all.disabled = !eligible.length;
    }
    for (const button of buttons()) {
      const active = button.dataset.sort === sort?.key;
      const cell = button.closest('th'), icon = button.querySelector('[data-sort-icon]');
      if (active) cell.setAttribute('aria-sort', sort.direction);
      else cell.removeAttribute('aria-sort');
      if (icon) icon.textContent = !active ? '↕' : sort.direction === 'ascending' ? '↑' : '↓';
    }
    return state();
  }

  ctx.on(table, 'change', e => {
    if (e.target.closest('table') !== table || e.target.matches(':disabled')) return;
    if (e.target === header()) {
      selected = new Set(e.target.checked ? records().filter(r => r.eligible).map(r => r.id) : []);
    } else if (e.target.matches('input[data-row-select]')) {
      const id = e.target.closest('tr').dataset.id;
      if (e.target.checked) selected.add(id);
      else selected.delete(id);
    } else return;
    emit('pds:selection', refresh());
  });
  ctx.on(table, 'click', e => {
    const button = e.target.closest('button[data-sort]');
    if (!button || !buttons().includes(button) || button.disabled) return;
    const key = button.dataset.sort;
    const direction = key === sort?.key
      ? (sort.direction === 'ascending' ? 'descending' : 'ascending')
      : (button.dataset.first === 'descending' ? 'descending' : 'ascending');
    const focused = document.activeElement === button;
    refresh({ sort: { key, direction } });
    emit('pds:sort', { key, direction });
    // A synchronous redraw can replace the entire thead. Keep the same keyboard target.
    if (focused && !button.isConnected && document.activeElement === document.body)
      buttons().find(b => b.dataset.sort === key)?.focus({ preventScroll: true });
  });
  const initial = records();
  const active = buttons().find(b => b.parentElement.hasAttribute('aria-sort'));
  refresh({
    sort: active && { key: active.dataset.sort, direction: active.parentElement.getAttribute('aria-sort') },
    current: initial.find(r => r.row.getAttribute('aria-current') === 'true')?.id,
    selected: initial.filter(r => r.box?.checked).map(r => r.id),
    ...options
  });
  return { refresh, getState: state };
});
