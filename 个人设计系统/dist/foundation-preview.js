import './feedback-preview.js';
/* Only specimen business actions live here; controls use the common runtime. */
document.querySelectorAll('[data-reference-copy]').forEach(button => {
  button.addEventListener('click', () =>
    PersonalDesign.copy('从同一份基准取用结构、外观、交互与运动。', button)
  );
});
document.querySelectorAll('[data-reference-feedback]').forEach(button => {
  button.addEventListener('click', () => {
    const host = button.closest('.pds-disclosure-content,.pds-reference-preview');
    host.querySelector('[data-reference-result]').textContent = '操作已完成，动作入口保留。';
  });
});
document.querySelectorAll('[data-reference-context]').forEach(host => {
  const input = host.querySelector('input'),
    clear = host.querySelector('[data-reference-clear]');
  const status = host.querySelector('[data-reference-context-status]');
  const update = () => {
    PersonalDesign.setVisible(clear, input.value.length > 0);
    status.textContent = input.value.length ? '现在有清空对象。' : '空值时没有清空动作。';
  };
  input.addEventListener('input', update);
  clear.addEventListener('click', () => {
    input.focus();
    input.value = '';
    update();
  });
  update();
});

document.querySelectorAll('#reference-directory').forEach(root => {
  const search = root.querySelector('input[type=search]');
  const all = root.querySelector('[data-value=all]');
  const rows = [...root.querySelectorAll('li[data-category]')];
  const empty = root.querySelector('[data-no-results]');
  const pages = [...root.querySelectorAll('[data-list-page]')];
  const update = (requested = 1) => {
    const group = root.querySelector('[aria-selected=true]').dataset.value;
    const query = search.value.trim().toLowerCase();
    const results = rows.filter(row =>
      (group === 'all' || group === row.dataset.category) &&
      (row.textContent + ' ' + row.dataset.terms).toLowerCase().includes(query)
    );
    const count = Math.ceil(results.length / 5);
    const page = requested >= 1 && requested <= count ? requested : 1;
    const visible = results.slice((page - 1) * 5, page * 5);
    for (const row of rows) row.hidden = !visible.includes(row);
    empty.hidden = results.length > 0;
    for (const nav of pages) {
      nav.hidden = count < 2 || Number(nav.dataset.listPage) !== page;
      nav.querySelectorAll('li').forEach((item, i) => { item.hidden = i >= count; });
    }
  };
  search.addEventListener('input', () => update());
  root.addEventListener('pds:select', () => update());
  root.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    const link = event.target.closest('a');
    if (link?.closest('[data-list-page]')) {
      event.preventDefault();
      update(Number(new URL(link.href).searchParams.get('page')));
      const item = root.querySelector('.ref-directory-list li:not([hidden]) a');
      item?.focus({ preventScroll: true });
    } else if (link && empty.contains(link)) {
      event.preventDefault();
      search.value = '';
      all.click();
      search.dispatchEvent(new Event('input', { bubbles: true }));
      search.focus();
    }
  });
  update(Number(new URL(location.href).searchParams.get('page')));
});

// Explicit, non-destructive business handler for the human-readable confirmation specimen.
document.querySelectorAll('#reference-dialog').forEach(root =>
  root.addEventListener('pds:action', event => {
    if (event.detail.action === 'reference-confirm') event.detail.respondWith(Promise.resolve(true));
  })
);

// The specimen reports which action was chosen; it never pretends to save external data.
document.querySelectorAll('[id^=reference-]').forEach(root => {
  if (!root.matches('[data-pds-anchor],[data-pds-command],[data-pds-fab]')) return;
  root.addEventListener('pds:action', event => {
    if (event.target !== root) return;
    event.detail.respondWith(Promise.resolve(true));
    const out = root.closest('.pds-reference-preview')?.querySelector('[data-reference-action-result]');
    if (out) out.textContent = '已选择：' + event.detail.action;
  });
});
// Real local specimen outcomes, deliberately not a claim of an external save.
document.querySelectorAll('[data-pds-swipe]').forEach(root =>
  root.addEventListener('pds:action', e => {
    if (e.target === root && e.detail.action === 'delete') e.detail.respondWith(true);
  })
);
document.querySelectorAll('[data-pds-refresh]').forEach(root =>
  root.addEventListener('pds:action', e => {
    if (e.target !== root || e.detail.action !== 'refresh') return;
    e.detail.respondWith(
      new Promise(resolve =>
        setTimeout(() => {
          if (!e.detail.signal.aborted) {
            root.querySelector('.pds-refresh-content').textContent = '当前样例资料已重新载入。';
            resolve(true);
          } else resolve(false);
        }, 600)
      )
    );
  })
);
// Local reference data for loading and sticky actions; business controllers do not invent rows.
document.querySelectorAll('[data-pds-infinite]').forEach(root =>
  root.addEventListener('pds:action', e => {
    if (e.target !== root || e.detail.action !== 'load-more') return;
    const start = Number(e.detail.cursor) || 5;
    const labels = ['记录采用版本', '核对来源', '补充图片说明', '复查滚动边界'];
    e.detail.respondWith(
      new Promise(resolve => {
        const id = setTimeout(() => {
          const items = labels
            .slice(start - 5, start - 3)
            .map((label, i) => ({ value: String(start + i + 1), label }));
          resolve({ items, cursor: String(start + items.length), done: start + items.length >= 9 });
        }, 650);
        e.detail.signal.addEventListener(
          'abort',
          () => {
            clearTimeout(id);
            resolve(false);
          },
          { once: true }
        );
      })
    );
  })
);
document.querySelectorAll('[data-pds-sticky]').forEach(root =>
  root.addEventListener('pds:action', e => {
    if (e.target !== root) return;
    e.detail.respondWith(true);
    const out = root.closest('.pds-reference-preview')?.querySelector('[data-reference-scroll-result]');
    if (out) {
      out.hidden = false;
      out.textContent = '已选择示例动作：' + e.detail.action + '；未执行外部交易。';
    }
  })
);

// In-page locations are real anchors. A deep link reveals the appropriate view first.
const workspace = document.querySelector('.studio-main');
const views = [...document.querySelectorAll('[data-studio-view]')];
const links = [...document.querySelectorAll('[data-studio-link]')];
function revealPageAnchor() {
  if (!workspace) return;
  let target;
  try {
    target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
  } catch {}
  if (!target || !workspace.contains(target)) target = views[0];
  const view = target?.closest('[data-studio-view]') || views[0];
  if (!view) return;
  for (const panel of views) panel.hidden = panel !== view;
  for (const link of links) {
    if (link.hash === '#' + view.id) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
  const directory = document.getElementById('lesson-list');
  if (directory) {
    const reading = view.id === 'lessons';
    directory.hidden = !reading;
    directory.previousElementSibling.hidden = reading;
    const footer = directory.closest('aside').querySelector('footer');
    footer.querySelector('[href="#lessons"]').hidden = reading;
    footer.querySelector('[href="#overview"]').hidden = !reading;
    if (reading) {
      const current = target === view ? view.querySelector('article') : target.closest('article');
      for (const item of view.querySelectorAll('article')) item.hidden = item !== current;
      for (const link of directory.querySelectorAll('a')) {
        if (link.hash === '#' + current?.id) {
          link.setAttribute('aria-current', 'location');
          link.scrollIntoView({ block: 'nearest', behavior: 'instant' });
        } else link.removeAttribute('aria-current');
      }
      target = view;
    }
  }
  const parents = [];
  for (let node = target; node; node = node.parentElement)
    if (node.matches?.('details.pds-disclosure')) parents.unshift(node);
  const restore = [];
  for (const node of parents) {
    const body = node.querySelector(':scope > .pds-reveal-body');
    if (body) {
      restore.push([body, body.style.transition]);
      body.style.transition = 'none';
    }
    PersonalDesign.get(node, 'disclosure')?.setOpen(true, true);
    if (body) void body.offsetHeight;
  }
  workspace.scrollTop = 0;
  if (view !== target && target.offsetHeight) target.scrollIntoView({ block: 'start', behavior: 'instant' });
  const active = links.find(link => link.getAttribute('aria-current') === 'location');
  active?.scrollIntoView({ block: 'nearest', behavior: 'instant' });
  for (const [body, transition] of restore) body.style.transition = transition;
  workspace.dispatchEvent(new CustomEvent('studio:view', { detail: { view } }));
}
addEventListener('hashchange', revealPageAnchor);
addEventListener('resize', () => {
  document
    .querySelector('#lesson-list:not([hidden]) [aria-current]')
    ?.scrollIntoView({ block: 'nearest', behavior: 'instant' });
});
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (link && link.hash === location.hash && !event.defaultPrevented) revealPageAnchor();
});
export function mountPreview(mount) {
  // Project mount inserts the theme picker before registering its controls.
  mount(document);
  revealPageAnchor();
}

const finder = document.getElementById('studio-search');
if (finder) {
  const host = finder.closest('[data-pds-search]');
  const fullHint = finder.placeholder;
  const compact = matchMedia('(max-width:1179px)');
  const hint = () => {
    finder.placeholder =
      document.getElementById('lessons')?.hidden === false
        ? compact.matches
          ? '搜索案例'
          : '搜索案例、编号或相关材料'
        : compact.matches
          ? finder.getAttribute('aria-label') || '搜索'
          : fullHint;
  };
  compact.addEventListener('change', hint);
  workspace?.addEventListener('studio:view', hint);
  hint();
  const results = document.createElement('div');
  results.id = 'studio-results';
  results.className = 'studio-results pds-overlay-panel pds-scroll-region';
  results.hidden = true;
  results.setAttribute('role', 'listbox');
  results.setAttribute('aria-label', '搜索结果');
  host.after(results);
  finder.setAttribute('role', 'combobox');
  finder.setAttribute('aria-controls', results.id);
  finder.setAttribute('aria-autocomplete', 'list');
  finder.setAttribute('aria-expanded', 'false');
  const entries = [...links, ...document.querySelectorAll('[data-find]')].map(item => {
    const anchor = item.matches('a') ? item.getAttribute('href') : '#' + item.id;
    const name = item.dataset.find || (item.querySelector('.pds-title') || item).textContent.trim();
    const zone =
      item.dataset.group || item.closest('.studio-group')?.querySelector('h2')?.textContent || '目录';
    const content = item.matches('[data-studio-link]')
      ? document.getElementById(item.hash.slice(1))?.querySelector('.guide-text')
      : item;
    return { anchor, name, zone, content, component: item.matches('[data-foundation]') };
  });
  let cursor = -1;
  function highlight(index) {
    const options = results.querySelectorAll('a');
    cursor = options.length ? (index + options.length) % options.length : -1;
    options.forEach((row, i) => row.setAttribute('aria-selected', i === cursor));
    if (cursor < 0) {
      finder.removeAttribute('aria-activedescendant');
      return;
    }
    finder.setAttribute('aria-activedescendant', options[cursor].id);
    options[cursor].scrollIntoView({ block: 'nearest' });
  }
  function close() {
    results.hidden = true;
    finder.setAttribute('aria-expanded', 'false');
    finder.removeAttribute('aria-activedescendant');
  }
  function search() {
    const query = finder.value.trim().toLowerCase();
    if (!query) return close();
    const words = query.split(/\s+/);
    const cases = document.getElementById('lessons')?.hidden === false;
    const matches = entries
      .filter(entry => !cases || entry.zone === '经验与纠错')
      .map(entry => {
        const head = entry.name.toLowerCase();
        const text = [
          head,
          entry.zone,
          entry.anchor,
          entry.content?.dataset.keywords,
          entry.content?.textContent
        ]
          .join(' ')
          .toLowerCase();
        const score =
          head === query
            ? 0
            : entry.component && head.includes(query)
              ? 1
              : head.includes(query)
                ? 2
                : words.every(word => text.includes(word))
                  ? 3
                  : 4;
        return { ...entry, score };
      })
      .filter(item => item.score < 4)
      .sort((a, b) => a.score - b.score);
    results.replaceChildren();
    for (const [i, item] of matches.entries()) {
      const row = document.createElement('a'),
        label = document.createElement('span'),
        zone = document.createElement('small');
      row.id = 'studio-result-' + i;
      row.setAttribute('role', 'option');
      row.tabIndex = -1;
      row.href = item.anchor;
      label.textContent = item.name;
      zone.textContent = item.zone;
      row.append(label, zone);
      results.append(row);
    }
    if (!matches.length) {
      const empty = document.createElement('p');
      empty.textContent = '没有匹配的内容';
      results.append(empty);
    }
    results.hidden = false;
    finder.setAttribute('aria-expanded', 'true');
    results.scrollTop = 0;
    highlight(0);
  }
  finder.addEventListener('input', search);
  finder.addEventListener('focus', search);
  finder.addEventListener('click', () => {
    if (results.hidden) search();
  });
  finder.addEventListener('keydown', event => {
    if (event.isComposing || results.hidden) return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      highlight(cursor + (event.key === 'ArrowDown' ? 1 : -1));
    } else if (event.key === 'Enter' && cursor >= 0) {
      event.preventDefault();
      results.querySelector('a[aria-selected="true"]').click();
    } else if (event.key === 'Escape') close();
  });
  results.addEventListener('mousedown', event => event.preventDefault());
  results.addEventListener('click', event => {
    if (!event.target.closest('a')) return;
    finder.value = '';
    finder.dispatchEvent(new Event('input', { bubbles: true }));
    finder.blur();
    workspace.focus({ preventScroll: true });
  });
  document.addEventListener('pointerdown', e => {
    if (!host.contains(e.target) && !results.contains(e.target)) close();
  });
  document.addEventListener('focusin', e => {
    if (!host.contains(e.target) && !results.contains(e.target)) close();
  });
  document.addEventListener('keydown', event => {
    if (
      event.key === '/' &&
      !event.defaultPrevented &&
      !event.isComposing &&
      !event.altKey &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.target.closest('input,select,textarea,[contenteditable],[role=dialog]')
    ) {
      event.preventDefault();
      finder.focus();
      finder.select();
    }
  });
}

document.querySelectorAll('[data-studio-copy]').forEach(button => {
  button.addEventListener('click', () => {
    const source = document.getElementById(button.dataset.studioCopy);
    const values = source.querySelectorAll('[data-pds-token-value]');
    const text = values.length
      ? '.pds[data-pds-project] {\n' +
        Array.from(
          values,
          node => '  --pds-' + node.dataset.pdsTokenValue + ': ' + node.textContent + ';'
        ).join('\n') +
        '\n}'
      : source.textContent.trim();
    PersonalDesign.copy(text, button);
  });
});
const palette = document.getElementById('palette');
if (palette) {
  let clear,
    request = 0;
  palette.addEventListener('click', async event => {
    const swatch = event.target.closest('[data-color-token]');
    if (!swatch) return;
    const value = swatch.querySelector('code').textContent;
    const status = document.getElementById('color-status');
    const current = ++request;
    const success = await PersonalDesign.copy(value);
    if (current !== request) return;
    clearTimeout(clear);
    swatch.closest('.color-group').querySelector('header').append(status);
    status.textContent = success ? '已复制 ' + value : '复制失败，请重试';
    clear = setTimeout(() => {
      status.textContent = '';
    }, 2400);
  });
}
