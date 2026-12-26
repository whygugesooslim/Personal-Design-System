import { PersonalDesign } from "./runtime.js";
(() => {
  const emit = (root, type, detail) =>
    root.dispatchEvent(new CustomEvent('pds:' + type, { bubbles: true, detail }));
  const bounds = view => {
    const max = Math.max(0, view.scrollHeight - view.clientHeight);
    return { max, y: Math.max(0, Math.min(max, view.scrollTop)) };
  };
  // Coalesce scroll work; measurements are invalidated by actual content and viewport changes.
  function watch(view, content, ctx, paint) {
    let frame = null,
      reason = 'measure';
    const schedule = (why = 'measure') => {
      if (why === 'scroll') reason = why;
      if (frame !== null) return;
      frame = ctx.frame(() => {
        frame = null;
        const why = reason;
        reason = 'measure';
        paint(why);
      });
    };
    ctx.on(view, 'scroll', () => schedule('scroll'), { passive: true });
    ctx.on(window, 'resize', schedule);
    ctx.on(content, 'load', schedule, true);
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver(() => schedule());
      ctx.observe(ro, view);
      if (content !== view) ctx.observe(ro, content);
    }
    ctx.observe(new MutationObserver(() => schedule()), content, {
      childList: true,
      subtree: true,
      characterData: true
    });
    document.fonts?.ready.then(() => {
      if (ctx.alive) schedule();
    });
    ctx.cleanup(() => {
      frame = null;
    });
    ctx.frame(() => paint('measure'));
    return () => {
      if (ctx.alive) paint('measure');
    };
  }
  PersonalDesign.register('scroll-story', '[data-pds-scroll-story]', (root, ctx) => {
    const marker = root.querySelector('.pds-story-marker'),
      content = root.querySelector('.pds-story-steps');
    let value = null,
      index = 0;
    function paint() {
      if (!root.clientHeight) return;
      const rows = [...content.children],
        { y, max } = bounds(root),
        mid = y + root.clientHeight * 0.5,
        rect = root.getBoundingClientRect();
      index = 0;
      rows.forEach((n, i) => {
        const top = n.getBoundingClientRect().top - rect.top - root.clientTop + root.scrollTop;
        if (top <= mid) index = i;
      });
      if (max && y >= max - 1) index = rows.length - 1;
      const row = rows[index];
      if (!row) return;
      marker.textContent = row.dataset.marker;
      root.dataset.stepTone = row.dataset.tone;
      rows.forEach((n, i) => {
        if (i === index) n.setAttribute('aria-current', 'step');
        else n.removeAttribute('aria-current');
      });
      if (value !== row.dataset.value) {
        value = row.dataset.value;
        emit(root, 'story', { value, index });
      }
    }
    const measure = watch(root, content, ctx, paint);
    ctx.cleanup(() =>
      content.querySelectorAll('[aria-current]').forEach(n => n.removeAttribute('aria-current'))
    );
    paint();
    return { measure, getValue: () => value, getIndex: () => index };
  });
  PersonalDesign.register('scroll-header', '[data-pds-scroll-header]', (root, ctx) => {
    const content = root.querySelector('.pds-scroll-body'),
      hide = root.dataset.pdsScrollHeader === 'hide';
    let last = 0,
      hidden = false,
      shrink = false;
    function paint(reason) {
      if (!root.clientHeight) return;
      const { y, max } = bounds(root),
        oldHidden = hidden,
        oldShrink = shrink;
      if (hide) {
        if (y <= 24 || max === 0) hidden = false;
        else if (reason === 'scroll') {
          if (y - last > 1) hidden = true;
          else if (y - last < -1) hidden = false;
        }
        root.dataset.hidden = String(hidden);
      } else {
        shrink = y > 12 && max > 0;
        root.dataset.shrink = String(shrink);
      }
      last = y;
      if (hidden !== oldHidden || shrink !== oldShrink) emit(root, 'header', { hidden, shrink, y, max });
    }
    const measure = watch(root, content, ctx, paint);
    paint('measure');
    ctx.cleanup(() => {
      delete root.dataset.hidden;
      delete root.dataset.shrink;
    });
    return { measure, getState: () => ({ ...bounds(root), hidden, shrink }) };
  });
  PersonalDesign.register('scroll-progress', '[data-pds-scroll-progress]', (root, ctx) => {
    const view = root.querySelector('.pds-progress-viewport'),
      content = root.querySelector('.pds-progress-content'),
      bar = root.querySelector('[role=progressbar]'),
      fill = bar.firstElementChild;
    let value = 0;
    function paint() {
      if (!view.clientHeight) return;
      const { y, max } = bounds(view);
      value = max ? y / max : 0;
      fill.style.transform = 'scaleX(' + value + ')';
      bar.setAttribute('aria-valuenow', String(Math.round(value * 100)));
    }
    const measure = watch(view, content, ctx, paint);
    paint();
    ctx.cleanup(() => {
      fill.style.transform = '';
      bar.setAttribute('aria-valuenow', '0');
    });
    return { measure, getValue: () => value };
  });
  PersonalDesign.register('scroll-reveal', '[data-pds-scroll-reveal]', (root, ctx, options) => {
    const rows = [...root.querySelectorAll('.pds-scroll-reveal-item')];
    const native =
      !options.forceFallback &&
      root.dataset.forceFallback !== 'true' &&
      CSS.supports('animation-timeline', 'view()');
    let mode = native ? 'native' : 'fallback';
    root.dataset.mode = mode;
    if (!native) {
      if ('IntersectionObserver' in window) {
        const io = new IntersectionObserver(
          entries => entries.forEach(e => (e.target.dataset.in = String(e.isIntersecting))),
          { root, threshold: 0.5 }
        );
        rows.forEach(n => ctx.observe(io, n));
      } else {
        mode = 'static';
        root.dataset.mode = mode;
      }
    }
    ctx.cleanup(() => {
      root.dataset.mode = 'static';
      rows.forEach(n => delete n.dataset.in);
    });
    return { getMode: () => mode };
  });
  PersonalDesign.register('parallax', '[data-pds-parallax]', (root, ctx) => {
    const layers = root.querySelector('.pds-parallax-layers'),
      bg = root.querySelector('.pds-parallax-bg'),
      mid = root.querySelector('.pds-parallax-mid'),
      content = root.querySelector('.pds-parallax-content');
    let range = 0;
    function paint() {
      if (!root.clientHeight) return;
      range = Math.max(0, content.offsetTop + content.offsetHeight - root.clientHeight);
      const y = Math.max(0, Math.min(range, root.scrollTop)),
        reduced = PersonalDesign.reduced();
      root.style.setProperty('--pds-parallax-extent', root.clientHeight + range + 'px');
      bg.style.height = Math.ceil(root.clientHeight + range * (reduced ? 1 : 0.55) + 1) + 'px';
      bg.style.transform = reduced ? '' : `translateY(${y * 0.45}px)`;
      mid.style.transform = reduced ? '' : `translateY(${y * 0.75}px)`;
    }
    const measure = watch(root, content, ctx, paint);
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', paint);
    ctx.observe(new MutationObserver(paint), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    paint();
    ctx.cleanup(() => {
      root.style.removeProperty('--pds-parallax-extent');
      bg.style.height = '';
      bg.style.transform = '';
      mid.style.transform = '';
    });
    return { measure, getRange: () => range };
  });
  PersonalDesign.register('sticky-actions', '[data-pds-sticky]', (root, ctx, options) => {
    const footer = root.querySelector('.pds-sticky-actions'),
      buttons = [...root.querySelectorAll('[data-sticky-action]')],
      status = root.querySelector('[data-sticky-status]'),
      disabled = new Map(buttons.map(b => [b, b.disabled]));
    let pending = null;
    function measure() {
      if (!ctx.alive || !root.clientHeight) return false;
      root.style.setProperty('--pds-sticky-action-height', footer.offsetHeight + 'px');
      return true;
    }
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver(measure);
      ctx.observe(ro, footer);
      ctx.observe(ro, root);
    }
    ctx.on(window, 'resize', measure);
    document.fonts?.ready.then(() => {
      if (ctx.alive) measure();
    });
    measure();
    function clear() {
      pending = null;
      root.removeAttribute('aria-busy');
      buttons.forEach(b => (b.disabled = disabled.get(b)));
      measure();
    }
    async function run(action) {
      if (!ctx.alive || pending) return false;
      const button = buttons.find(b => b.dataset.stickyAction === String(action));
      if (!button || button.disabled) return false;
      const controller = new AbortController();
      pending = controller;
      root.setAttribute('aria-busy', 'true');
      buttons.forEach(b => (b.disabled = true));
      status.hidden = true;
      let handled = false,
        response;
      const detail = {
        action: String(action),
        signal: controller.signal,
        respondWith(value) {
          if (handled) throw new Error('同一动作只能响应一次');
          handled = true;
          response = value;
        }
      };
      try {
        if (options.onAction) {
          handled = true;
          response = options.onAction(String(action), { root, signal: controller.signal });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!handled) {
          clear();
          return false;
        }
        const result = await Promise.race([
          Promise.resolve(response),
          new Promise(resolve =>
            controller.signal.addEventListener('abort', () => resolve(false), { once: true })
          )
        ]);
        if (!ctx.alive || pending !== controller || controller.signal.aborted) return false;
        clear();
        if (result !== false) emit(root, 'sticky-action', { action: String(action), result });
        return result !== false;
      } catch (error) {
        if (!ctx.alive || pending !== controller || controller.signal.aborted) return false;
        clear();
        status.textContent = error?.message || PersonalDesign.message(root, 'action-error', '操作未完成，请重试。');
        status.hidden = false;
        measure();
        return false;
      }
    }
    ctx.on(root, 'click', e => {
      const b = e.target.closest('[data-sticky-action]');
      if (b && !b.disabled) run(b.dataset.stickyAction);
    });
    ctx.cleanup(() => {
      pending?.abort();
      clear();
      root.style.removeProperty('--pds-sticky-action-height');
    });
    return { run, measure, getBusy: () => Boolean(pending) };
  });
})();
