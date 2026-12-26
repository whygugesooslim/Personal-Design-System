import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('infinite', '[data-pds-infinite]', (root, ctx, options) => {
    const footer = root.querySelector('.pds-infinite-footer'),
      list = root.querySelector('.pds-infinite-items'),
      template = root.querySelector('[data-feed-template]'),
      loader = root.querySelector('.pds-infinite-loader'),
      button = root.querySelector('[data-feed-load]'),
      status = root.querySelector('[data-feed-status]');
    let cursor = root.dataset.cursor,
      done = root.dataset.done === 'true',
      pending = null,
      error = false,
      frame = null,
      footerMin = null;
    const values = () => [...list.children].map(n => n.dataset.value);
    function state() {
      if (!pending && footerMin !== null) {
        footer.style.minHeight = footerMin;
        footerMin = null;
      }
      root.setAttribute('aria-busy', String(Boolean(pending)));
      root.dataset.done = String(done);
      root.dataset.cursor = cursor;
      loader.hidden = !pending;
      button.disabled = Boolean(pending);
      button.hidden = done || Boolean(pending) || (!error && root.dataset.manual !== 'true');
      button.textContent = error
        ? PersonalDesign.message(root, 'retry', '重试加载')
        : PersonalDesign.message(root, 'load-more', '加载更多');
    }
    function records(items, existing = new Set(values())) {
      if (!Array.isArray(items)) throw new Error('加载结果须包含items数组');
      const fragment = document.createDocumentFragment();
      items.forEach((item, i) => {
        if (
          !item ||
          typeof item.value !== 'string' ||
          !item.value ||
          existing.has(item.value) ||
          typeof item.label !== 'string'
        )
          throw new Error('条目须有非空且唯一的value与label');
        const content = item.text ?? item.content ?? item.label;
        if (typeof content !== 'string' || (item.node !== undefined && !(item.node instanceof Node)))
          throw new Error('条目内容须为文本或已创建的节点');
        existing.add(item.value);
        const row = template.content.firstElementChild.cloneNode(true);
        row.dataset.value = item.value;
        row.setAttribute('role', 'listitem');
        row.querySelector('[data-feed-index]').textContent = String(list.children.length + i + 1).padStart(
          2,
          '0'
        );
        const text = row.querySelector('[data-feed-content]');
        if (item.node) text.replaceChildren(item.node.cloneNode(true));
        else text.textContent = content;
        fragment.append(row);
      });
      return fragment;
    }
    async function load() {
      if (!ctx.alive || pending || done || root.closest('[hidden],[inert]')) return false;
      footerMin = footer.style.minHeight;
      footer.style.minHeight = footer.offsetHeight + 'px';
      const controller = new AbortController(),
        start = cursor;
      pending = controller;
      error = false;
      status.hidden = true;
      state();
      let response,
        handled = false;
      const detail = {
        action: 'load-more',
        cursor,
        signal: controller.signal,
        respondWith(value) {
          if (handled) throw new Error('同一加载只能响应一次');
          handled = true;
          response = value;
        }
      };
      try {
        if (options.onAction) {
          handled = true;
          response = options.onAction('load-more', { root, cursor, signal: controller.signal });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!handled) {
          pending = null;
          state();
          return false;
        }
        const result = await Promise.race([
          Promise.resolve(response),
          new Promise(resolve =>
            controller.signal.addEventListener('abort', () => resolve(false), { once: true })
          )
        ]);
        if (!ctx.alive || pending !== controller || controller.signal.aborted) return false;
        if (result === false) {
          pending = null;
          state();
          return false;
        }
        if (
          !result ||
          !Array.isArray(result.items) ||
          typeof result.done !== 'boolean' ||
          typeof result.cursor !== 'string'
        )
          throw new Error('加载结果须为{items,cursor,done}');
        if (!result.done && (!result.items.length || result.cursor === start))
          throw new Error('尚未结束时须有新条目及推进的游标');
        const fragment = records(result.items);
        list.append(fragment);
        cursor = result.cursor;
        done = result.done;
        pending = null;
        state();
        status.textContent = done
          ? PersonalDesign.message(root, 'loaded', '已显示全部资料')
          : PersonalDesign.message(root, 'added', '新增 {count} 项', { count: result.items.length });
        status.hidden = false;
        root.dispatchEvent(
          new CustomEvent('pds:load', {
            bubbles: true,
            detail: { values: values(), cursor, done, added: result.items.map(i => i.value) }
          })
        );
        if (!done && root.scrollHeight <= root.clientHeight + 1) schedule(true);
        return true;
      } catch (e) {
        if (!ctx.alive || pending !== controller || controller.signal.aborted) return false;
        pending = null;
        error = true;
        status.textContent = e?.message || PersonalDesign.message(root, 'load-error', '加载未完成，请重试。');
        status.hidden = false;
        state();
        return false;
      }
    }
    function check(underfill = false) {
      if (!ctx.alive || pending || done || error || !root.clientHeight) return;
      if (underfill && root.scrollHeight > root.clientHeight + 1) return;
      if (root.scrollHeight - root.scrollTop - root.clientHeight <= 80) load();
    }
    function schedule(underfill = false) {
      if (frame !== null) return;
      frame = ctx.frame(() => {
        frame = null;
        check(underfill);
      });
    }
    function reset(items, { cursor: next = '', done: finished = false } = {}) {
      if (!ctx.alive) return false;
      if (typeof next !== 'string' || typeof finished !== 'boolean')
        throw new Error('游标须为字符串，done须为布尔值');
      const fragment = records(items, new Set());
      [...fragment.children].forEach(
        (n, i) => (n.querySelector('[data-feed-index]').textContent = String(i + 1).padStart(2, '0'))
      );
      pending?.abort();
      pending = null;
      list.replaceChildren(fragment);
      cursor = next;
      done = finished;
      error = false;
      root.scrollTop = 0;
      status.hidden = true;
      state();
      schedule(true);
      return true;
    }
    ctx.on(root, 'scroll', () => schedule(), { passive: true });
    ctx.on(button, 'click', load);
    ctx.on(root, 'keydown', e => {
      if (e.target === root && e.key === 'Enter') {
        e.preventDefault();
        load();
      }
    });
    ctx.on(window, 'resize', () => schedule(true));
    ctx.on(list, 'load', () => schedule(true), true);
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver(() => schedule(true));
      ctx.observe(ro, root);
      ctx.observe(ro, list);
    }
    document.fonts?.ready.then(() => {
      if (ctx.alive) schedule(true);
    });
    ctx.cleanup(() => {
      pending?.abort();
      pending = null;
      state();
    });
    list.querySelectorAll(':scope > .pds-infinite-item').forEach(n => n.setAttribute('role', 'listitem'));
    state();
    schedule(true);
    return {
      load,
      reset,
      getValues: values,
      getCursor: () => cursor,
      getDone: () => done,
      getBusy: () => Boolean(pending)
    };
  });
})();
