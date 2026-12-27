import { PersonalDesign } from "./runtime.js";
/* One owner for each gesture, its result, keyboard path and lifetime. */
(() => {
  const order = root =>
    [...root.querySelectorAll(':scope > [data-value]')]
      .filter(n => !n.hasAttribute('data-removing'))
      .map(n => n.dataset.value);
  const emit = (root, type, detail) =>
    root.dispatchEvent(new CustomEvent('pds:' + type, { bubbles: true, detail }));
  const blocked = root =>
    root.getAttribute('aria-disabled') === 'true' || Boolean(root.closest('[inert],[hidden]'));
  const capture = (n, e) => {
    if (e.isTrusted) n.setPointerCapture(e.pointerId);
  };
  const release = (n, id) => {
    if (n.hasPointerCapture(id)) n.releasePointerCapture(id);
  };
  function motion(root, ctx, fn) {
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', fn);
    ctx.observe(new MutationObserver(fn), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
  }
  PersonalDesign.register('stack', '[data-pds-stack]', (root, ctx) => {
    let drag = null,
      exit = null,
      timer = null;
    const initial = [...root.children];
    const cards = () => [...root.querySelectorAll(':scope > .pds-stack-card')];
    function layout() {
      const rows = cards();
      rows.forEach((n, i) => {
        const depth = rows.length - 1 - i;
        n.style.zIndex = i + 1;
        n.style.transform = `translateY(${depth * 9}px) scale(${1 - depth * 0.045})`;
        n.style.opacity = '';
        n.dataset.top = String(!depth);
        n.tabIndex = depth || blocked(root) ? -1 : 0;
        n.inert = Boolean(depth);
      });
    }
    function complete() {
      if (!exit) return;
      ctx.cancelTimer(timer);
      timer = null;
      const { node, reason, direction, focused } = exit;
      exit = null;
      node.style.transition = 'none';
      root.prepend(node);
      layout();
      void node.offsetWidth;
      node.style.transition = '';
      if (focused) cards().at(-1)?.focus({ preventScroll: true });
      emit(root, 'stack', { value: node.dataset.value, order: order(root), direction, reason });
    }
    function advance(direction = 1, reason = 'api') {
      if (!ctx.alive || exit || blocked(root) || cards().length < 2) return false;
      if (drag) cancel();
      const node = cards().at(-1);
      exit = {
        node,
        reason,
        direction: direction < 0 ? -1 : 1,
        focused: node.contains(document.activeElement)
      };
      node.style.transition = '';
      if (PersonalDesign.reduced()) {
        complete();
        return true;
      }
      const distance = Math.max(420, root.clientWidth / 2 + node.offsetWidth);
      node.style.transform = `translate(${exit.direction * distance}px,60px) rotate(${exit.direction * 18}deg)`;
      node.style.opacity = '0';
      timer = ctx.timeout(complete, 250);
      return true;
    }
    function cancel() {
      if (!drag) return;
      const d = drag;
      drag = null;
      release(d.node, d.id);
      d.node.style.transition = '';
      layout();
    }
    ctx.on(root, 'pointerdown', e => {
      if (e.button !== 0 || drag || exit || blocked(root)) return;
      const n = e.target.closest('.pds-stack-card');
      if (n !== cards().at(-1)) return;
      drag = { node: n, id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 };
      n.style.transition = 'none';
      capture(n, e);
      e.preventDefault();
    });
    ctx.on(root, 'pointermove', e => {
      if (!drag || drag.id !== e.pointerId) return;
      drag.dx = e.clientX - drag.x;
      drag.dy = e.clientY - drag.y;
      drag.node.style.transform = `translate(${drag.dx}px,${drag.dy}px) rotate(${drag.dx * 0.05}deg)`;
    });
    ctx.on(root, 'pointerup', e => {
      if (!drag || drag.id !== e.pointerId) return;
      const d = drag;
      drag = null;
      release(d.node, d.id);
      d.node.style.transition = '';
      if (Math.abs(d.dx) > 80) advance(d.dx, 'pointer');
      else layout();
    });
    for (const type of ['pointercancel', 'lostpointercapture'])
      ctx.on(root, type, e => {
        if (drag?.id === e.pointerId) cancel();
      });
    ctx.on(window, 'blur', cancel);
    ctx.on(root, 'keydown', e => {
      if (e.key === 'Escape' && drag) {
        e.preventDefault();
        e.stopPropagation();
        cancel();
      } else if (['Enter', ' ', 'ArrowLeft', 'ArrowRight'].includes(e.key) && e.target === cards().at(-1)) {
        e.preventDefault();
        advance(e.key === 'ArrowLeft' ? -1 : 1, 'keyboard');
      }
    });
    motion(root, ctx, () => {
      if (PersonalDesign.reduced()) {
        cancel();
        complete();
      }
    });
    ctx.cleanup(() => {
      cancel();
      exit = null;
      cards().forEach(n => {
        n.style.transition = '';
        n.style.transform = '';
        n.style.opacity = '';
        n.style.zIndex = '';
        n.inert = false;
        n.tabIndex = 0;
        delete n.dataset.top;
      });
    });
    layout();
    return {
      advance,
      getOrder: () => order(root),
      getBusy: () => Boolean(exit),
      reset() {
        if (!ctx.alive) return false;
        cancel();
        exit = null;
        ctx.cancelTimer(timer);
        initial.forEach(n => root.append(n));
        layout();
        return true;
      }
    };
  });
  PersonalDesign.register('reorder', '[data-pds-reorder]', (root, ctx) => {
    let drag = null;
    const initial = [...root.children],
      animations = new Map();
    const items = () => [...root.querySelectorAll(':scope > .pds-reorder-item')];
    function stop() {
      animations.forEach(a => a.cancel());
      animations.clear();
    }
    function flip(before) {
      if (PersonalDesign.reduced()) return;
      items().forEach(n => {
        const old = before.get(n);
        if (old === undefined) return;
        const delta = old - n.getBoundingClientRect().top;
        if (!delta) return;
        animations.get(n)?.cancel();
        const a = n.animate([{ transform: `translateY(${delta}px)` }, { transform: 'none' }], {
          duration: 300,
          easing: 'cubic-bezier(.22,1,.36,1)'
        });
        animations.set(n, a);
        a.onfinish = () => {
          if (animations.get(n) === a) animations.delete(n);
        };
      });
    }
    const positions = () =>
      new Map(
        items()
          .filter(n => n !== drag?.node)
          .map(n => [n, n.getBoundingClientRect().top])
      );
    function finish(cancel = false) {
      if (!drag) return;
      const d = drag;
      drag = null;
      release(d.node, d.id);
      // Preventing the drag's default press also suppressed native click focus.
      if (!d.placeholder) {
        if (!cancel) d.node.focus({ preventScroll: true });
        return;
      }
      const rect = d.node.getBoundingClientRect();
      delete d.node.dataset.dragging;
      d.node.style.cssText = d.style;
      if (cancel) {
        // Only the placeholder moved. Reattaching the rows loses keyboard focus.
        d.placeholder.remove();
        stop();
      } else {
        d.placeholder.replaceWith(d.node);
        if (!PersonalDesign.reduced()) {
          const dy = rect.top - d.node.getBoundingClientRect().top;
          const a = d.node.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }], {
            duration: 340,
            easing: 'cubic-bezier(.22,1,.36,1)'
          });
          animations.set(d.node, a);
          a.onfinish = () => animations.delete(d.node);
        }
        if (order(root).join('\0') !== d.order.join('\0'))
          emit(root, 'reorder', {
            order: order(root),
            previous: d.order,
            value: d.node.dataset.value,
            reason: 'pointer'
          });
        d.node.focus({ preventScroll: true });
      }
    }
    function setOrder(values, reason = 'api', value) {
      if (!ctx.alive || blocked(root)) return false;
      finish(true);
      const rows = items(),
        map = new Map(rows.map(n => [n.dataset.value, n]));
      values = values.map(String);
      if (values.length !== map.size || new Set(values).size !== map.size || values.some(v => !map.has(v)))
        throw new Error('顺序必须包含当前全部且唯一的value');
      const previous = order(root),
        before = positions(),
        target = value == null ? null : map.get(String(value));
      stop();
      values.forEach(v => root.append(map.get(v)));
      // A scroll already reveals the destination. Animating that same distance moves every
      // row and can cause the browser to anchor the focused item offscreen during undo.
      const contentTop = () => root.getBoundingClientRect().top - root.scrollTop;
      const top = contentTop();
      target?.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' });
      if (contentTop() === top) flip(before);
      if (values.join('\0') !== previous.join('\0'))
        emit(root, 'reorder', { order: order(root), previous, reason, value });
      target?.focus({ preventScroll: true });
      return true;
    }
    ctx.on(root, 'pointerdown', e => {
      if (e.button !== 0 || drag || blocked(root) || e.target.closest('button,input,a,select,textarea'))
        return;
      const node = e.target.closest('.pds-reorder-item');
      if (!node || node.parentElement !== root) return;
      stop();
      const r = node.getBoundingClientRect();
      drag = {
        node,
        id: e.pointerId,
        x: e.clientX,
        y: e.clientY,
        offset: e.clientY - r.top,
        rect: r,
        style: node.style.cssText,
        order: order(root)
      };
      capture(node, e);
      e.preventDefault();
    });
    ctx.on(root, 'pointermove', e => {
      const d = drag;
      if (!d || d.id !== e.pointerId) return;
      if (!d.placeholder && Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5) return;
      if (!d.placeholder) {
        const p = document.createElement('div');
        p.className = 'pds-reorder-placeholder';
        p.style.height = d.rect.height + 'px';
        p.setAttribute('aria-hidden', 'true');
        root.insertBefore(p, d.node);
        d.placeholder = p;
        d.node.dataset.dragging = '';
        Object.assign(d.node.style, {
          position: 'fixed',
          left: d.rect.left + 'px',
          top: d.rect.top + 'px',
          width: d.rect.width + 'px',
          height: d.rect.height + 'px',
          margin: '0'
        });
      }
      d.node.style.top = e.clientY - d.offset + 'px';
      const before = positions();
      stop();
      const neighbor = items().find(
        n => n !== d.node && e.clientY < n.getBoundingClientRect().top + n.offsetHeight / 2
      );
      if (neighbor) root.insertBefore(d.placeholder, neighbor);
      else root.append(d.placeholder);
      flip(before);
    });
    ctx.on(root, 'pointerup', e => {
      if (drag?.id === e.pointerId) finish();
    });
    for (const type of ['pointercancel', 'lostpointercapture'])
      ctx.on(root, type, e => {
        if (drag?.id === e.pointerId) finish(true);
      });
    // A pointer drag can begin with focus outside the list. Cancel it before
    // the editor handles Escape as a request to clear its selection.
    ctx.on(document, 'keydown', e => {
      if (!drag || e.key !== 'Escape') return;
      e.preventDefault();
      e.stopPropagation();
      finish(true);
    }, true);
    ctx.on(root, 'keydown', e => {
      const node = e.target.closest('.pds-reorder-item');
      if (node !== e.target || node.parentElement !== root || !e.altKey ||
          !['ArrowUp', 'ArrowDown'].includes(e.key) || blocked(root)) return;
      e.preventDefault();
      const values = order(root),
        i = values.indexOf(node.dataset.value),
        next = i + (e.key === 'ArrowUp' ? -1 : 1);
      if (next < 0 || next >= values.length) return;
      [values[i], values[next]] = [values[next], values[i]];
      setOrder(values, 'keyboard', node.dataset.value);
    });
    ctx.on(window, 'blur', () => finish(true));
    ctx.on(window, 'resize', () => finish(true));
    ctx.on(document, 'scroll', () => finish(true), true);
    motion(root, ctx, () => {
      if (PersonalDesign.reduced()) {
        finish(true);
        stop();
      }
    });
    ctx.cleanup(() => {
      finish(true);
      stop();
    });
    return {
      getOrder: () => order(root),
      setOrder,
      reset: () =>
        setOrder(
          initial.map(n => n.dataset.value),
          'reset'
        ),
      cancel: () => finish(true)
    };
  });
  PersonalDesign.register('swipe', '[data-pds-swipe]', (root, ctx, options) => {
    const empty = root.querySelector('[data-swipe-empty]'),
      status = root.querySelector('[data-gesture-status]'),
      removed = new Map(),
      original = [...root.querySelectorAll(':scope > .pds-swipe-row')],
      ranks = new Map(original.map((n, i) => [n.dataset.value, i]));
    let drag = null,
      pending = null,
      suppress = 0;
    const rows = () => [...root.querySelectorAll(':scope > .pds-swipe-row')],
      width = () => parseFloat(getComputedStyle(root).getPropertyValue('--pds-swipe-action-width')) || 92;
    function paint(row, x, open = false) {
      row.style.setProperty('--pds-swipe-reveal', Math.max(0, x) + 'px');
      row.dataset.open = String(open);
      const b = row.querySelector('.pds-swipe-delete'),
        content = row.querySelector('.pds-swipe-content');
      b.disabled = !open || Boolean(pending) || blocked(root);
      b.inert = !open;
      b.setAttribute('aria-hidden', String(!open));
      content.setAttribute('aria-expanded', String(open));
      content.setAttribute('aria-description', PersonalDesign.message(root, 'swipe-keys', '回车或向左键展开操作，Esc收起'));
    }
    function clearError() {
      status.hidden = true;
      status.textContent = '';
    }
    function close(row) {
      if (row.querySelector('.pds-swipe-delete') === document.activeElement)
        row.querySelector('.pds-swipe-content').focus({ preventScroll: true });
      paint(row, 0);
    }
    function cancel() {
      if (!drag) return;
      const d = drag;
      drag = null;
      release(d.node, d.id);
      delete d.row.dataset.dragging;
      paint(d.row, d.open ? width() : 0, d.open);
    }
    function open(value, on = true) {
      if (!ctx.alive || pending || blocked(root)) return false;
      cancel();
      const row = rows().find(n => n.dataset.value === String(value));
      if (!row || row.hasAttribute('data-removing')) return false;
      rows()
        .filter(n => n !== row)
        .forEach(close);
      if (on) paint(row, width(), true);
      else close(row);
      return true;
    }
    async function remove(value) {
      if (!ctx.alive || pending || blocked(root)) return false;
      const row = rows().find(n => n.dataset.value === String(value));
      if (!row || row.dataset.open !== 'true') return false;
      clearError();
      const controller = new AbortController();
      pending = { controller, row };
      root.setAttribute('aria-busy', 'true');
      rows().forEach(n => paint(n, n.dataset.open === 'true' ? width() : 0, n.dataset.open === 'true'));
      let response,
        handled = false;
      const detail = {
        action: 'delete',
        value: row.dataset.value,
        signal: controller.signal,
        respondWith(v) {
          if (handled) throw new Error('同一动作只能响应一次');
          handled = true;
          response = v;
        }
      };
      try {
        if (options.onAction) {
          handled = true;
          response = options.onAction('delete', {
            root,
            value: row.dataset.value,
            signal: controller.signal
          });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!handled) {
          pending = null;
          root.removeAttribute('aria-busy');
          paint(row, width(), true);
          return false;
        }
        const ok = await response;
        if (!ctx.alive || controller.signal.aborted) return false;
        if (ok === false) {
          pending = null;
          root.removeAttribute('aria-busy');
          paint(row, width(), true);
          return false;
        }
        const all = rows(),
          index = all.indexOf(row),
          next = all[index + 1] || all[index - 1];
        if (row.contains(document.activeElement))
          (next?.querySelector('.pds-swipe-content') || root).focus({ preventScroll: true });
        row.inert = true;
        row.setAttribute('aria-hidden', 'true');
        row.dataset.removing = '';
        removed.set(row.dataset.value, { row, index });
        if (!PersonalDesign.reduced())
          await new Promise(resolve => {
            pending.resolve = resolve;
            ctx.timeout(resolve, 380);
          });
        if (!ctx.alive || controller.signal.aborted) return false;
        row.remove();
        pending = null;
        root.removeAttribute('aria-busy');
        empty.hidden = rows().length > 0;
        rows().forEach(n => paint(n, 0));
        emit(root, 'remove', { value: row.dataset.value, order: order(root) });
        return true;
      } catch (error) {
        if (!ctx.alive || controller.signal.aborted) return false;
        pending = null;
        root.removeAttribute('aria-busy');
        paint(row, width(), true);
        status.textContent = error?.message || PersonalDesign.message(root, 'delete-error', '删除未完成，请重试。');
        status.hidden = false;
        return false;
      }
    }
    function restore(value) {
      if (!ctx.alive || pending) return false;
      const entry = removed.get(String(value));
      if (!entry) return false;
      const { row, index } = entry;
      delete row.dataset.removing;
      row.inert = false;
      row.removeAttribute('aria-hidden');
      root.insertBefore(
        row,
        rows().find(n => ranks.get(n.dataset.value) > ranks.get(row.dataset.value)) || empty
      );
      paint(row, 0);
      empty.hidden = true;
      removed.delete(String(value));
      clearError();
      emit(root, 'restore', { value: String(value), order: order(root) });
      return true;
    }
    function syncRemoved(values) {
      if (!ctx.alive || pending) return false;
      values = values.map(String);
      if (new Set(values).size !== values.length || values.some(v => !ranks.has(v)))
        throw new Error('移除值须对应当前列表且唯一');
      cancel();
      const gone = new Set(values);
      original.forEach((row, index) => {
        if (gone.has(row.dataset.value)) {
          row.remove();
          removed.set(row.dataset.value, { row, index });
        } else {
          delete row.dataset.removing;
          row.inert = false;
          row.removeAttribute('aria-hidden');
          root.insertBefore(row, empty);
          removed.delete(row.dataset.value);
          paint(row, 0);
        }
      });
      empty.hidden = rows().length > 0;
      clearError();
      return true;
    }
    ctx.on(root, 'pointerdown', e => {
      const node = e.target.closest('.pds-swipe-content');
      if (!node || e.button !== 0 || pending || drag || blocked(root)) return;
      const row = node.parentElement;
      rows()
        .filter(n => n !== row)
        .forEach(close);
      drag = {
        node,
        row,
        id: e.pointerId,
        x: e.clientX,
        y: e.clientY,
        dx: 0,
        moved: false,
        open: row.dataset.open === 'true'
      };
      capture(node, e);
    });
    ctx.on(root, 'pointermove', e => {
      const d = drag;
      if (!d || d.id !== e.pointerId) return;
      const dx = e.clientX - d.x,
        dy = e.clientY - d.y;
      if (!d.moved && Math.abs(dy) > Math.abs(dx) && Math.abs(dy) > 6) {
        cancel();
        return;
      }
      if (Math.abs(dx) > 6) d.moved = true;
      if (!d.moved) return;
      d.dx = dx;
      d.row.dataset.dragging = '';
      const limit = parseFloat(getComputedStyle(root).getPropertyValue('--pds-swipe-drag-limit')) || 132;
      paint(d.row, Math.max(0, Math.min(limit, (d.open ? width() : 0) - dx)), false);
      e.preventDefault();
    });
    ctx.on(root, 'pointerup', e => {
      const d = drag;
      if (!d || d.id !== e.pointerId) return;
      drag = null;
      release(d.node, d.id);
      delete d.row.dataset.dragging;
      if (d.moved) {
        suppress = performance.now() + 350;
        const on = (d.open ? width() : 0) - d.dx > width() / 2;
        paint(d.row, on ? width() : 0, on);
      } else paint(d.row, d.open ? width() : 0, d.open);
    });
    for (const type of ['pointercancel', 'lostpointercapture'])
      ctx.on(root, type, e => {
        if (drag?.id === e.pointerId) cancel();
      });
    ctx.on(window, 'blur', cancel);
    ctx.on(root, 'click', e => {
      if (performance.now() < suppress) {
        e.preventDefault();
        return;
      }
      const b = e.target.closest('.pds-swipe-delete'),
        c = e.target.closest('.pds-swipe-content');
      if (b && !b.disabled) remove(b.parentElement.dataset.value);
      else if (c) open(c.parentElement.dataset.value, c.getAttribute('aria-expanded') !== 'true');
    });
    ctx.on(root, 'keydown', e => {
      const c = e.target.closest('.pds-swipe-content,.pds-swipe-delete');
      if (!c) return;
      const row = c.parentElement;
      if (e.key === 'Escape') {
        if (drag || row.dataset.open === 'true') {
          e.preventDefault();
          e.stopPropagation();
          cancel();
          open(row.dataset.value, false);
        }
      } else if (
        c.classList.contains('pds-swipe-content') &&
        ['Enter', ' ', 'ArrowLeft', 'ArrowRight'].includes(e.key)
      ) {
        e.preventDefault();
        open(
          row.dataset.value,
          e.key === 'ArrowLeft' || (!['ArrowRight'].includes(e.key) && row.dataset.open !== 'true')
        );
      }
    });
    ctx.cleanup(() => {
      cancel();
      pending?.controller.abort();
      pending?.resolve?.();
      if (pending?.row.hasAttribute('data-removing')) {
        const n = pending.row;
        delete n.dataset.removing;
        n.inert = false;
        n.removeAttribute('aria-hidden');
        removed.delete(n.dataset.value);
      }
      pending = null;
      root.removeAttribute('aria-busy');
      rows().forEach(n => paint(n, 0));
    });
    rows().forEach(n => paint(n, 0));
    empty.hidden = rows().length > 0;
    return {
      open,
      close: () => {
        if (!ctx.alive || pending) return false;
        cancel();
        rows().forEach(close);
        return true;
      },
      remove,
      restore,
      syncRemoved,
      getOrder: () => order(root),
      getBusy: () => Boolean(pending),
      cancel
    };
  });
})();
