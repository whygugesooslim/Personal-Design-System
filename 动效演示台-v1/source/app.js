import { mount } from '../design/index.js';
import '../../个人设计系统/dist/feedback-preview.js';

const byId = id => document.getElementById(id);
const data = JSON.parse(byId('lab-data').textContent);
const params = new URLSearchParams(location.search);
const root = byId('lab-main'),
  cards = byId('cards'),
  gallery = byId('gallery'),
  inspector = byId('inspector');
const items = new Map(data.cases.map(c => [c.id, c]));
const infos = new Map([...inspector.querySelectorAll('[data-info]')].map(el => [el.dataset.info, el]));
const search = byId('lab-search'),
  motion = byId('reduce-motion'),
  applied = byId('only-applied');
const tabs = byId('adoption'),
  sample = byId('sample-picker').firstElementChild,
  order = byId('ordering').firstElementChild;
const pairFields = [byId('pair-0'), byId('pair-1')];
const filters = [...document.querySelectorAll('[data-filter]')];
const scenes = [...document.querySelectorAll('[data-scene]')];
const key = 'personal-motion-lab-v1';
const inGallery = window.frameElement?.matches('iframe[data-src]');
const num = c => String(c.number).padStart(2, '0');
const selection = el => PersonalDesign.get(el, 'selection');
const toast = text => PersonalDesign.get(byId('lab-notice'), 'toast').show(text);
const tag = (el, name, on) => el.setAttribute('aria-' + name, String(on));

let saved = {};
try {
  if (!inGallery) saved = JSON.parse(localStorage.getItem(key)) || {};
} catch {}
const stars = new Set(Array.isArray(saved.stars) ? saved.stars.filter(id => items.has(id)) : []);
const valid = (group, value, attr, otherwise) =>
  [...group].some(b => b.dataset[attr] === value) ? value : otherwise;
let scope = valid(filters, saved.chapter, 'filter', 'all');
let scene = valid(scenes, saved.scene, 'scene', '');
let category = valid(tabs.querySelectorAll('button'), saved.category, 'value', 'all');
let project = valid(sample.querySelectorAll('button'), saved.project, 'value', '全部样板');
let sorting = saved.sorting === 'number' ? 'number' : 'pages';
let shown = [],
  detail = null,
  returnTo = null,
  comparing = false,
  pair = [],
  previousView;
search.value = typeof saved.term === 'string' ? saved.term.slice(0, 128) : '';
applied.checked = saved.applied === true;
motion.checked = saved.motion === true;
document.documentElement.dataset.motion = motion.checked ? 'reduced' : 'system';

function save() {
  // Trying a filter or a star in an example must not change the real catalog.
  if (inGallery) return false;
  try {
    localStorage.setItem(
      key,
      JSON.stringify({
        chapter: scope,
        scene,
        category,
        project,
        sorting,
        term: search.value,
        applied: applied.checked,
        motion: motion.checked,
        stars: [...stars]
      })
    );
    return true;
  } catch {
    return false;
  }
}

// The builder supplies the same action patterns used by the offline CLI.
const exclusion = new RegExp(data.searchPolicy.exclusion, 'gi');
const countClause = new RegExp(data.searchPolicy.clause, 'i');
const instantCount = new RegExp(data.searchPolicy.instant, 'i');
const summaryCount = new RegExp(data.searchPolicy.summary, 'i');
const actionRules = data.searchPolicy.actions.map(([pattern, ids]) => [new RegExp(pattern, 'i'), ids]);
function impliedEffects(text) {
  const effects = new Set(actionRules.flatMap(([pattern, ids]) => (pattern.test(text) ? ids : [])));
  if (text.includes('消息气泡') && !effects.has('effect-05')) effects.add('effect-09');
  return effects;
}
function searchIntent(text) {
  const input = text.trim().toLowerCase();
  const omissions = text => [...text.matchAll(exclusion)]
    .map(m => m[1])
    .join(' ')
    .trim();
  const omitted = omissions(input);
  const query = input.replace(exclusion, ' ').trim();
  const clauses = query.split(countClause);
  const summary = clauses.some(s => !instantCount.test(s) && summaryCount.test(s));
  const counts = omitted && summary
    ? input.split(countClause).filter(s => !instantCount.test(s)).map(omissions).join(' ')
    : omitted;
  const implied = impliedEffects(query),
    blocked = impliedEffects(omitted);
  for (const id of implied) blocked.delete(id);
  if (omitted)
    for (const c of data.cases) {
      const scope = c.number === 41 ? counts : omitted;
      if ([c.id, c.name, c.english, ...c.intents].some(t => contains(scope, t.toLowerCase())))
        blocked.add(c.id);
    }
  if (!summary && clauses.some(s => instantCount.test(s))) blocked.add('effect-41');
  return { query, implied, blocked, excludedAll: !!input && !query };
}

function normalized(text) {
  return text.toLowerCase().replace(/[a-z]{3,}/g, w => {
    if (/(ches|shes|xes|sses)$/.test(w)) return w.slice(0, -2);
    if (w.endsWith('ies')) return w.slice(0, -3) + 'y';
    return w.endsWith('s') && !/(ss|us|is)$/.test(w) ? w.slice(0, -1) : w;
  });
}
function contains(text, phrase) {
  if (!phrase || /[^\x00-\x7f]/.test(phrase)) return !!phrase && text.includes(phrase);
  const term = normalized(phrase).replace(/[.*+?^$()|[\]{}\\]/g, '\\$&');
  return new RegExp('(?:^|[^a-z0-9])' + term + '(?![a-z0-9])').test(normalized(text));
}
function score(c, word, genres) {
  const code = word.match(/^(?:effect[-_ ]?|#)?(\d{1,2})$/);
  if (code) return c.number === Number(code[1]) ? 120 : 0;
  const titles = [c.id, c.name, c.english, ...c.names, ...c.names.map(s => s.replaceAll('_', '-'))].map(s => s.toLowerCase());
  const scopes = [...c.scenes, ...Object.keys(c.applications)];
  if (titles.includes(word)) return 110;
  if (word === c.intents[0]) return 100;
  if (c.intents.includes(word) || scopes.includes(word)) return 95;
  if (!/[^\x00-\x7f]/.test(word) && c.intents.some(t => normalized(t) === normalized(word))) return 94;
  if (titles.some(t => contains(t, word))) return 85;
  if (c.intents.some(t => contains(t, word))) return 80;
  if (contains([c.request, ...c.keywords].join(' '), word)) return 60;
  if (word.length < 4) return 0;
  return Math.max(
    0,
    ...[titles[1], ...c.intents]
      .filter(t => t.length >= 2 && contains(word, t))
      .map(t => (genres && !genres.has(t) ? Math.min(94, 75 + t.length) : 10 + t.length))
  );
}

// Read the curated order from the initial markup, keeping deep links and numbers stable.
const pageOrder = new Map([...cards.children].map((el, i) => [el.id, i]));
const profileTerms = new Set(
  Object.values(data.profiles || {}).flatMap(p => p.terms.map(t => t.toLowerCase()))
);
function browseOrder(c) {
  return sorting === 'number' ? c.number : pageOrder.get(c.id);
}

function matches() {
  const { query, implied, blocked, excludedAll } = searchIntent(search.value);
  const groups = query
    .split(/\s+(?:and|or|with)\s+|\s*[,，、&+]\s*/)
    .filter(Boolean)
    .map(part => (/^effect \d{1,2}$/.test(part) ? [part] : part.split(/\s+/)));
  const picks = new Map();
  if (query)
    for (const [name, { terms, priority }] of Object.entries(data.profiles || {})) {
      if (query !== name && !terms.some(t => t !== name && contains(query, t.toLowerCase()))) continue;
      for (const n of priority) if (!picks.has(n)) picks.set(n, 75 - picks.size);
    }
  const results = [];
  for (const c of data.cases) {
    if (excludedAll || blocked.has(c.id)) continue;
    if (scope === 'stars' && !stars.has(c.id)) continue;
    if (scope === 'samples' && project !== '全部样板' && !c.applications[project]) continue;
    if ((scope === 'samples' || applied.checked) && !Object.keys(c.applications).length) continue;
    if (scope.startsWith('c') && c.chapter !== scope) continue;
    if (scene && !c.scenes.includes(scene)) continue;
    const rank = Math.max(
      picks.get(c.number) || 0,
      implied.has(c.id) ? 99 : 0,
      ...groups.map(words => {
        const scores = words.map(w => score(c, w, picks.size ? profileTerms : null));
        return scores.includes(0) ? 0 : scores.reduce((a, b) => a + b, 0);
      })
    );
    if (groups.length && !rank) continue;
    results.push({ c, rank: groups.length ? rank : -browseOrder(c) });
  }
  results.sort((a, b) => b.rank - a.rank || a.c.number - b.c.number);
  for (const btn of tabs.querySelectorAll('button')) {
    const mode = btn.dataset.value;
    btn.querySelector('.lab-count').textContent =
      mode === 'all' ? results.length : results.filter(({ c }) => c.adoption === mode).length;
  }
  return results.filter(({ c }) => category === 'all' || c.adoption === category).map(({ c }) => c.id);
}

function showCards(ids, animate = true) {
  const set = new Set(ids);
  const entering = [];
  for (const c of data.cases) {
    const el = byId(c.id),
      visible = set.has(c.id);
    if (visible && el.hidden && animate && !PersonalDesign.reduced()) entering.push(el);
    if (!visible) el.classList.remove('is-entering');
    if (visible === !el.hidden) continue;
    el.hidden = !visible;
    if (!visible) {
      for (const layer of el.querySelectorAll('[data-pds-overlay][data-open=true]')) {
        PersonalDesign.get(layer, 'overlay')?.close('filter');
      }
    }
  }
  // Keep keyboard order the same as visual order. Never clone a live preview.
  // Hidden siblings keep their place, so clearing a narrow filter does not move every card.
  let cursor = cards.firstElementChild;
  for (const id of ids) {
    const el = byId(id);
    while (cursor?.hidden) cursor = cursor.nextElementSibling;
    if (el !== cursor) cards.insertBefore(el, cursor);
    cursor = el.nextElementSibling;
  }
  for (const el of entering) el.classList.add('is-entering');
}

function reset() {
  scope = 'all';
  scene = '';
  project = '全部样板';
  category = 'all';
  search.value = '';
  applied.checked = false;
}

function pageExamples(id) {
  const section = byId('page-examples');
  for (const a of section.querySelectorAll('[data-view]')) {
    const link = id && infos.get(id).querySelector('[data-project="' + a.dataset.view + '"] a');
    a.hidden = !link;
    if (link) a.href = link.href;
  }
  const count = section.querySelectorAll('[data-view]:not([hidden])').length;
  section.hidden = !count;
  cards.toggleAttribute('data-single', !!id);
}

let renderedTerm;
function paint({ scroll = true, animate = true, persist = true } = {}) {
  renderedTerm = search.value;
  selection(tabs).select(category, false, false);
  selection(sample).select(project, false, false);
  selection(order).select(sorting, false, false);
  const pages = scope === 'samples';
  byId('sample-picker').hidden = !pages;
  byId('with-samples').hidden = pages;
  if (pages) selection(sample).refresh();
  for (const btn of filters) tag(btn, 'pressed', btn.dataset.filter === scope);
  for (const btn of scenes) tag(btn, 'pressed', btn.dataset.scene === scene);
  byId('stars').querySelector('.lab-count').textContent = stars.size;
  const title = byId(scope).querySelector('span').textContent;
  byId('scope-title').textContent = search.value.trim() && scope === 'all' ? '搜索结果' : title;
  shown = matches();
  if (detail && !shown.includes(detail)) inspect(null);
  showCards(shown, animate);
  pageExamples(shown.length === 1 ? shown[0] : null);
  if (detail) updateArrows();
  byId('compare-open').disabled = !shown.length && !pair.length;
  byId('result-count').textContent = shown.length + ' 项';
  byId('result-count').hidden = !(
    search.value.trim() ||
    scene ||
    category !== 'all' ||
    applied.checked ||
    pages
  );
  const changed = scope !== 'all' || scene || category !== 'all' || search.value.trim() || applied.checked;
  PersonalDesign.setVisible(byId('reset-search'), Boolean(changed), { focus: search });
  const empty = byId('lab-empty');
  empty.hidden = shown.length > 0;
  if (!shown.length) {
    const unstarred = scope === 'stars' && !stars.size;
    empty.querySelector('h2').textContent = unstarred ? '还没有收藏' : '没有匹配的动效';
    empty.querySelector('p').textContent = unstarred
      ? '点卡片上的星标，把常用动效留在这里。'
      : '试试“下一篇”“批量选择”，或清空当前筛选。';
  }
  if (scroll) gallery.scrollTop = 0;
  if (persist) save();
}

function updateArrows() {
  const i = shown.indexOf(detail);
  byId('previous-case').disabled = i <= 0;
  byId('next-case').disabled = i < 0 || i >= shown.length - 1;
}
function keepInView(id) {
  const bounds = gallery.getBoundingClientRect(),
    box = byId(id).getBoundingClientRect();
  if (box.top < bounds.top || box.bottom > bounds.bottom) {
    gallery.scrollTop += box.top - bounds.top - 12;
  }
}

function inspect(id, { source = null, focus = false } = {}) {
  const old = detail;
  if (old) {
    const el = byId(old);
    delete el.dataset.selected;
    for (const button of el.querySelectorAll('[data-detail]')) tag(button, 'expanded', false);
    infos.get(old).hidden = true;
  }
  detail = id;
  inspector.hidden = !id;
  if (!id) {
    if (focus && returnTo && !returnTo.closest('[hidden]')) {
      returnTo.focus({ preventScroll: true });
      keepInView(old);
    }
    returnTo = null;
    return;
  }
  const el = byId(id);
  el.dataset.selected = 'true';
  for (const button of el.querySelectorAll('[data-detail]')) tag(button, 'expanded', true);
  returnTo = source || el.querySelector('[data-detail]');
  const panel = infos.get(id);
  panel.hidden = false;
  panel.querySelector('.lab-info-body').scrollTop = 0;
  byId('detail-code').textContent = 'NO. ' + num(items.get(id));
  updateArrows();
  if (focus || !gallery.offsetWidth) byId('close-detail').focus({ preventScroll: true });
  keepInView(id);
}

function mark(id, selector, on, label) {
  const button = byId(id).querySelector(selector);
  tag(button, 'pressed', on);
  button.title = label;
  button.setAttribute('aria-label', label + ' ' + items.get(id).name);
}
function updateStar(id) {
  mark(id, '[data-star]', stars.has(id), stars.has(id) ? '取消收藏' : '收藏');
}
function favorite(id) {
  const adding = !stars.has(id);
  if (adding) stars.add(id);
  else stars.delete(id);
  updateStar(id);
  const saved = save();
  byId('stars').querySelector('.lab-count').textContent = stars.size;
  if (scope === 'stars' && !comparing) {
    const next = shown[shown.indexOf(id) + 1] || shown[shown.indexOf(id) - 1];
    paint({ scroll: false, persist: false });
    (next ? byId(next).querySelector('[data-star]') : byId('empty-reset')).focus({ preventScroll: true });
  }
  toast(
    (adding ? '已收藏' : '已取消收藏') + '「' + items.get(id).name + '」' + (saved ? '' : '，仅本次有效')
  );
}

function renderPair() {
  for (const c of data.cases) {
    const chosen = pair.includes(c.id);
    mark(c.id, '[data-compare]', chosen, chosen ? '移出比较' : '加入比较');
  }
  const chips = byId('selected-items');
  chips.replaceChildren();
  for (const id of pair) {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.dataset.remove = id;
    chip.className = 'pds-button pds-button--compact';
    chip.textContent = num(items.get(id)) + ' ' + items.get(id).name;
    chip.setAttribute('aria-label', '移出比较 ' + items.get(id).name);
    chip.append(byId('close-detail').firstElementChild.cloneNode(true));
    chips.append(chip);
  }
  byId('selection-bar').hidden = comparing || !pair.length;
  byId('compare-open').disabled = !shown.length && !pair.length;
}
function togglePair(id) {
  if (pair.includes(id)) pair = pair.filter(key => key !== id);
  else if (pair.length < 2) pair.push(id);
  else {
    toast('已选两项，请先移出一项再比较。');
    return;
  }
  renderPair();
}
function drawComparison() {
  const focused = document.activeElement;
  pairFields.forEach((field, i) => {
    const header = byId(pair[i]).querySelector('.lab-card-head');
    if (field.parentElement.parentElement !== header) header.prepend(field.parentElement);
    field.value = pair[i];
    for (const opt of field.options) opt.disabled = opt.value === pair[1 - i];
  });
  for (const [id, panel] of infos) {
    const active = pair.includes(id);
    if (active) byId(id).append(panel);
    else if (panel.parentNode !== inspector) inspector.append(panel);
    panel.hidden = !active;
  }
  showCards(pair, false);
  gallery.scrollTop = 0;
  // Moving a native select between cards can drop keyboard focus.
  if (pairFields.includes(focused) && document.activeElement !== focused)
    focused.focus({ preventScroll: true });
}
// Prefer the same task when one side is still free, then the same usage context.
function related(id) {
  const c = items.get(id);
  const options = shown.some(key => key !== id) ? shown : [...items.keys()];
  function affinity(key) {
    const candidate = items.get(key);
    return (
      (candidate.intents.some(t => c.intents.includes(t)) ? 10 : 0) +
      candidate.scenes.filter(t => c.scenes.includes(t)).length * 2 +
      Number(candidate.chapter === c.chapter)
    );
  }
  return options.filter(key => key !== id).sort((a, b) => affinity(b) - affinity(a))[0];
}
function compare() {
  previousView = { scroll: gallery.scrollTop, detail, returnTo };
  if (!pair.length) pair = [detail || shown[0] || byId('cards').firstElementChild.id];
  if (pair.length === 1) pair.push(detail && detail !== pair[0] ? detail : related(pair[0]));
  const heading = byId('scope-title');
  heading.textContent = '并排比较';
  byId('pair-tools').querySelector('.lab-title').append(heading);
  if (detail) inspect(null);
  comparing = true;
  pageExamples(null);
  document.body.classList.add('is-comparing');
  byId('browse-tools').hidden = true;
  byId('pair-tools').hidden = false;
  byId('selection-bar').hidden = true;
  drawComparison();
  byId('compare-close').focus({ preventScroll: true });
}
function back() {
  comparing = false;
  for (const field of pairFields) byId('select-store').append(field.parentElement);
  document.body.classList.remove('is-comparing');
  for (const panel of infos.values()) {
    if (panel.parentNode !== inspector) inspector.append(panel);
    panel.hidden = true;
  }
  byId('browse-tools').querySelector('.lab-title').prepend(byId('scope-title'));
  byId('browse-tools').hidden = false;
  byId('pair-tools').hidden = true;
  renderPair();
  paint({ scroll: false, animate: false, persist: false });
  if (shown.includes(previousView.detail)) inspect(previousView.detail, { source: previousView.returnTo });
  gallery.scrollTop = previousView.scroll;
  byId('compare-open').focus({ preventScroll: true });
}

function markdown(entries = data.cases) {
  const heading = '# 个人设计系统 · 动效素材 ' + data.version + '\n\n按任务取用，专题效果只用于指定区域。';
  return [
    heading,
    ...entries.map(c =>
      [
        '## ' + num(c) + ' ' + c.name + ' / ' + c.english + '（' + c.id + '）',
        '- 使用场景　' + c.scenes.join('、') + ' · ' + c.intents[0],
        '- 触发与结果　' + c.request,
        '- 实现　' + c.implementation,
        '- 采用边界　' + c.boundary,
        '- 参数　' + c.keywords.join(' · '),
        '- 状态　' + c.states.join(' / '),
        '- 结构工厂　' + c.portable.factory,
        '- 行为契约　' + c.portable.contract,
        ...Object.entries(c.portable.variants || {}).map(([key, spec]) => '- ' + key + '（' + spec.factory + '）　' + spec.contract),
        ...Object.entries(c.applications).map(([name, action]) => '- 《' + name + '》' + action)
      ].join('\n')
    )
  ].join('\n\n');
}

function adoptionText(c) {
  const { files, variants } = data.adoption[c.id];
  const examples = Object.entries({ [c.names[0]]: data.adoptionFragments[c.id], ...variants });
  const links = examples.some(([, html]) => /(?:href|src)="(?:#|images\/)/.test(html))
    ? ' 请替换示例中的本地图像或跳转目标。'
    : '';
  const names = examples.length > 1 ? examples.map(([name]) => name) : [c.id];
  const commands = python => names
    .map(name => python + ' -B .agents/skills/personal-frontend/scripts/pds.py describe ' + name + ' --example')
    .join('\n');
  return [
    markdown([c]),
    '在基准库 ' + data.version + ' 根目录按平台核对参数。按需取用 ' + c.id + '，保留项目内的独立副本。',
    'macOS / Linux\n```sh\n' + commands('python3') + '\n```',
    'Windows\n```powershell\n' + commands('py -3') + '\n```',
    '依赖文件　' + files.join('、'),
    '选择合适的结构，替换示例内容、名称和值，接入实际业务。' + links,
    ...examples.map(([name, html]) => '`render ' + name + '`\n```html\n' + html + '\n```'),
    '从本项目的 design/index.js 导入 mount 和 destroy，调用 mount(root)，移除前调用 destroy(root)。'
  ].join('\n\n');
}

function releaseRoute() {
  if (!location.hash && !params.has('case')) return;
  const url = new URL(location.href);
  url.searchParams.delete('case');
  url.hash = '';
  history.replaceState(null, '', url);
}

function navigate() {
  const anchor = location.hash.slice(1);
  const requested = new URLSearchParams(location.search).get('case') || '';
  const id = anchor || (/^\d{1,2}$/.test(requested) ? 'effect-' + requested.padStart(2, '0') : requested);
  const chapter = data.chapters.some(ch => ch.id === id);
  if (!(chapter || items.has(id))) return false;
  if (comparing) back();
  reset();
  if (chapter) scope = id;
  if (detail) inspect(null);
  paint({ animate: false, persist: false });
  if (chapter) PersonalDesign.get(byId('categories'), 'disclosure').setOpen(true, true);
  else {
    inspect(id);
    requestAnimationFrame(() => {
      if (detail === id) keepInView(id);
    });
  }
  return true;
}

function copyCase(e) {
  const button = e.target.closest('[data-copy-case]');
  if (button) PersonalDesign.copy(adoptionText(items.get(button.dataset.copyCase)), button);
}

function listen() {
  root.addEventListener('pds:overlay', e => {
    if (e.detail.open && e.target.matches('[data-pds-command]'))
      keepInView(e.target.closest('[data-case]').id);
  });
  const regular = search.placeholder,
    compact = matchMedia('(max-width:1179px)'),
    tight = matchMedia('(max-width:935px)');
  const updateHint = () => {
    search.placeholder = tight.matches ? '搜索动效' : compact.matches ? '搜索名称、操作或编号' : regular;
  };
  for (const mq of [compact, tight]) mq.addEventListener('change', updateHint);
  updateHint();
  const refresh = () => {
    releaseRoute();
    if (detail) inspect(null);
    paint();
  };
  function clear() {
    reset();
    refresh();
    search.focus();
  }
  byId('reset-search').addEventListener('click', clear);
  byId('empty-reset').addEventListener('click', clear);
  for (const btn of filters)
    btn.addEventListener('click', () => {
      const next = btn.dataset.filter;
      scope = scope === next && next.startsWith('c') ? 'all' : next;
      if (next === 'all') reset();
      if (next === 'samples') applied.checked = false;
      refresh();
    });
  for (const btn of scenes)
    btn.addEventListener('click', () => {
      scene = scene === btn.dataset.scene ? '' : btn.dataset.scene;
      refresh();
    });
  tabs.addEventListener('pds:select', e => {
    category = e.detail.value;
    refresh();
  });
  sample.addEventListener('pds:select', e => {
    project = e.detail.value;
    refresh();
  });
  order.addEventListener('pds:select', e => {
    sorting = e.detail.value;
    refresh();
  });
  applied.addEventListener('change', refresh);
  motion.addEventListener('change', () => {
    document.documentElement.dataset.motion = motion.checked ? 'reduced' : 'system';
    save();
  });
  const updateTerm = e => {
    if (!e.isComposing && search.value !== renderedTerm) refresh();
  };
  search.addEventListener('input', updateTerm);
  search.addEventListener('compositionend', updateTerm);

  cards.addEventListener('click', e => {
    const el = e.target.closest('[data-detail],[data-star],[data-compare]');
    if (!el || el.closest('.pds-demo')) return;
    if (el.matches('a')) {
      if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || e.button !== 0) return;
      e.preventDefault();
    }
    const id = el.closest('[data-case]').id;
    if (el.hasAttribute('data-star')) favorite(id);
    else if (el.hasAttribute('data-compare')) togglePair(id);
    else if (!comparing) {
      releaseRoute();
      if (detail === id) inspect(null, { focus: true });
      else inspect(id, { source: el, focus: !e.detail });
    }
  });
  function move(step) {
    const id = shown[shown.indexOf(detail) + step];
    if (!id) return;
    releaseRoute();
    inspect(id);
    if (document.activeElement === document.body) byId('close-detail').focus({ preventScroll: true });
  }
  function close() {
    releaseRoute();
    inspect(null, { focus: true });
  }
  byId('previous-case').addEventListener('click', () => move(-1));
  byId('next-case').addEventListener('click', () => move(1));
  byId('close-detail').addEventListener('click', close);

  byId('compare-open').addEventListener('click', compare);
  byId('compare-close').addEventListener('click', back);
  byId('clear-pair').addEventListener('click', () => {
    pair = [];
    renderPair();
    byId('compare-open').focus();
  });
  byId('selected-items').addEventListener('click', e => {
    const btn = e.target.closest('[data-remove]');
    if (!btn) return;
    togglePair(btn.dataset.remove);
    (byId('selected-items').firstElementChild || byId('compare-open')).focus();
  });
  pairFields.forEach((field, i) =>
    field.addEventListener('change', () => {
      pair[i] = field.value;
      drawComparison();
    })
  );
  byId('swap-pair').addEventListener('click', () => {
    pair.reverse();
    drawComparison();
  });

  byId('copy-all').addEventListener('click', e => PersonalDesign.copy(markdown(), e.currentTarget));
  byId('download-all').addEventListener('click', event => {
    const notice = PersonalDesign.get(byId(event.currentTarget.dataset.pdsResult), 'toast');
    let url;
    try {
      const blob = new Blob([markdown()], { type: 'text/markdown;charset=utf-8' });
      url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = '个人设计系统-' + items.size + '个动效素材.md';
      a.click();
      notice.show('已生成 ' + items.size + ' 项动效的使用说明');
    } catch {
      notice.show('文档未能生成，请重试');
    } finally {
      if (url) setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  });
  addEventListener('hashchange', navigate);
  addEventListener('keydown', e => {
    if (e.defaultPrevented || e.isComposing || e.metaKey || e.ctrlKey || e.altKey) return;
    if (
      e.key === '/' &&
      !comparing &&
      !e.target.closest('input,select,textarea,[contenteditable],[role=dialog]')
    ) {
      e.preventDefault();
      search.focus();
      search.select();
    }
    if (e.key !== 'Escape' || e.target.closest('[data-pds-anchor][data-open=true],[role=dialog]')) return;
    if (comparing) back();
    else if (detail) close();
  });
}

// Preserve the original demo actions and outcomes, separate from catalog controls.
root.addEventListener('pds:action', event => {
  const demo = event.target.closest('[data-material="effect-02"]');
  if (demo && event.detail.action === 'demo-delete') {
    event.detail.respondWith(Promise.resolve(true));
    demo.querySelector('[data-demo-status]').textContent = '已确认演示操作，未删除数据。';
  }
});
root.addEventListener('pds:action', event => {
  const demo = event.target.closest('[data-material]');
  if (!demo || !['effect-07', 'effect-08', 'effect-11', 'effect-21'].includes(demo.dataset.material)) return;
  event.detail.respondWith(Promise.resolve(true));
  const source = event.target.querySelector(
    '[data-pds-action=\"' + event.detail.action + '\"],[data-command=\"' + event.detail.action + '\"]'
  );
  demo.querySelector('[data-demo-status]').textContent =
    '已选择：' + (source?.textContent.trim() || event.detail.action);
});
root.addEventListener('pds:action', event => {
  const demo = event.target.closest('[data-material]');
  if (!demo || !['effect-56', 'effect-70'].includes(demo.dataset.material)) return;
  if (event.detail.action === 'delete') event.detail.respondWith(true);
  else if (event.detail.action === 'refresh')
    event.detail.respondWith(
      new Promise(resolve => setTimeout(() => resolve(!event.detail.signal.aborted), 1600))
    );
});
for (const type of ['reorder', 'stack', 'like', 'compare', 'remove', 'refresh'])
  root.addEventListener('pds:' + type, event => {
    const demo = event.target.closest('[data-material]');
    if (demo)
      demo.querySelector('[data-demo-status]').textContent =
        type === 'reorder'
          ? '顺序已更新：' + event.detail.order.join('、')
          : type === 'stack'
            ? '当前卡片：' + event.detail.order.at(-1)
            : type === 'like'
              ? '已点赞'
              : type === 'compare'
                ? '对比位置：' + event.detail.value + '%'
                : type === 'remove'
                  ? '已删除该演示订单'
                  : '演示列表已刷新';
  });
root.addEventListener('pds:action', event => {
  const demo = event.target.closest('[data-material]');
  if (!demo) return;
  if (demo.dataset.material === 'effect-61' && event.detail.action === 'load-more') {
    const start = Number(event.detail.cursor) || 5;
    const labels = ['检查间距', '记录采用版本', '核对来源', '补充图片说明', '复查滚动边界', '收纳验证结果'];
    event.detail.respondWith(
      new Promise(resolve => {
        const id = setTimeout(() => {
          const items = labels
            .slice(start - 5, start - 3)
            .map((label, i) => ({ value: String(start + i + 1), label }));
          resolve({ items, cursor: String(start + items.length), done: start + items.length >= 11 });
        }, 650);
        event.detail.signal.addEventListener(
          'abort',
          () => {
            clearTimeout(id);
            resolve(false);
          },
          { once: true }
        );
      })
    );
  } else if (demo.dataset.material === 'effect-72') {
    event.detail.respondWith(true);
    demo.querySelector('[data-demo-status]').textContent =
      '已选择：' + (event.detail.action === 'save' ? '加入收藏' : '立即购买') + '；未执行外部操作。';
  }
});

// CSS loops inherit a pause independently of manual controls. Marquees use the same visibility signal.
PersonalDesign.register('catalog-visibility', '#gallery', (view, ctx) => {
  const entries = [...cards.children];
  // A different column count moves the selected preview even when scrollTop is unchanged.
  let width = view.clientWidth;
  ctx.observe(new ResizeObserver(() => {
    if (view.clientWidth === width) return;
    width = view.clientWidth;
    if (!detail) return;
    if (width) keepInView(detail);
    else if (document.activeElement === document.body || view.contains(document.activeElement))
      byId('close-detail').focus({ preventScroll: true });
  }), view);
  const setOffscreen = (card, hidden) => {
    card.toggleAttribute('data-offscreen', hidden);
    const loop = card.querySelector('[data-pds-continuous]');
    if (loop) PersonalDesign.get(loop, 'continuous')?.setOffscreen(hidden);
  };
  const visibility = () => cards.toggleAttribute('data-page-hidden', document.hidden);
  ctx.on(document, 'visibilitychange', visibility);
  visibility();
  const observer =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          changes => {
            if (ctx.alive) for (const change of changes) setOffscreen(change.target, !change.isIntersecting);
          },
          { root: view }
        )
      : null;
  for (const card of entries) observer?.observe(card);
  ctx.cleanup(() => {
    observer?.disconnect();
    cards.removeAttribute('data-page-hidden');
    for (const card of entries) setOffscreen(card, false);
  });
});

mount(document);
document.addEventListener('click', copyCase);
for (const id of items.keys()) updateStar(id);
listen();
if (!navigate()) paint({ animate: false, persist: false });
