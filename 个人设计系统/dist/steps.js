import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('stepper', '[data-pds-feedback="stepper"]', (root, ctx, options) => {
    const view = root.querySelector('.d-step'),
      nodes = [...view.querySelectorAll('.st')],
      track = view.querySelector('.track'),
      fill = track.firstElementChild,
      field = root.querySelector('[data-step-value]'),
      next = root.querySelector('[data-step-next]'),
      previous = root.querySelector('[data-step-previous]'),
      status = root.querySelector('[data-feedback-status]'),
      initial = Number(root.dataset.index);
    let index = initial,
      pending = null;
    function measure() {
      if (!view.clientWidth) return false;
      const r = view.getBoundingClientRect(),
        a = nodes[0].querySelector('b').getBoundingClientRect(),
        b = nodes[nodes.length - 1].querySelector('b').getBoundingClientRect();
      track.style.margin = '0';
      track.style.position = 'relative';
      track.style.top = '0px';
      track.style.left =
        a.left + a.width / 2 - r.left - parseFloat(getComputedStyle(view).paddingLeft) + 'px';
      track.style.width = Math.max(0, b.left + b.width / 2 - a.left - a.width / 2) + 'px';
      const tr = track.getBoundingClientRect();
      track.style.top = a.top + a.height / 2 - tr.top - 1 + 'px';
      return true;
    }
    function paint() {
      nodes.forEach((n, i) => {
        n.classList.toggle('on', i <= index);
        if (i === index) n.setAttribute('aria-current', 'step');
        else n.removeAttribute('aria-current');
      });
      fill.style.width = (nodes.length === 1 ? 0 : (index / (nodes.length - 1)) * 100) + '%';
      field.value = nodes[index].dataset.value;
      root.dataset.index = String(index);
      if (previous) previous.disabled = Boolean(pending) || index === 0;
      if (next) next.disabled = Boolean(pending) || index === nodes.length - 1;
      measure();
    }
    function cancel() {
      if (!pending) return false;
      pending.abort();
      pending = null;
      root.removeAttribute('aria-busy');
      paint();
      return true;
    }
    function setIndex(value) {
      if (!ctx.alive || !Number.isInteger(value) || value < 0 || value >= nodes.length) return false;
      cancel();
      index = value;
      status.hidden = true;
      paint();
      field.dispatchEvent(new Event('change', { bubbles: true }));
      root.dispatchEvent(
        new CustomEvent('pds:step', { bubbles: true, detail: { index, value: field.value } })
      );
      return true;
    }
    async function request(value) {
      if (!ctx.alive || pending || value < 0 || value >= nodes.length) return false;
      const controller = new AbortController();
      pending = controller;
      let handled = false,
        response;
      const detail = {
        action: 'step',
        index: value,
        value: nodes[value].dataset.value,
        signal: controller.signal,
        respondWith(result) {
          if (handled) throw new Error('同一步骤只能响应一次');
          handled = true;
          response = result;
        }
      };
      try {
        if (options.onBeforeChange) {
          handled = true;
          response = options.onBeforeChange(value, { root, signal: controller.signal });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!handled) response = true;
        root.setAttribute('aria-busy', 'true');
        status.hidden = true;
        paint();
        const result = await Promise.race([
          Promise.resolve(response),
          new Promise(resolve =>
            controller.signal.addEventListener('abort', () => resolve(false), { once: true })
          )
        ]);
        if (!ctx.alive || pending !== controller || controller.signal.aborted) return false;
        pending = null;
        root.removeAttribute('aria-busy');
        if (result === false) {
          paint();
          return false;
        }
        return setIndex(value);
      } catch (error) {
        if (!ctx.alive || controller.signal.aborted) return false;
        pending = null;
        root.removeAttribute('aria-busy');
        paint();
        status.textContent = error?.message || PersonalDesign.message(root, 'step-error', '当前步骤未完成，请重试。');
        status.hidden = false;
        return false;
      }
    }
    if (next) ctx.on(next, 'click', () => request(index + 1));
    if (previous) ctx.on(previous, 'click', () => request(index - 1));
    const form = root.closest('form');
    if (form)
      ctx.on(form, 'reset', e =>
        ctx.frame(() => {
          if (!e.defaultPrevented) setIndex(initial);
        })
      );
    ctx.on(window, 'resize', measure);
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver(measure);
      ctx.observe(ro, view);
      nodes.forEach(n => ctx.observe(ro, n));
    }
    document.fonts?.ready.then(() => {
      if (ctx.alive) measure();
    });
    ctx.cleanup(cancel);
    paint();
    return {
      setIndex,
      getIndex: () => index,
      next: () => request(index + 1),
      previous: () => request(index - 1),
      cancel() {
        return ctx.alive ? cancel() : false;
      },
      measure() {
        return ctx.alive ? measure() : false;
      }
    };
  });
})();
