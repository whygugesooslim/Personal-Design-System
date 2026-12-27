import { PersonalDesign } from "./runtime.js";
(() => {
  const emit = (root, type, detail) =>
    root.dispatchEvent(new CustomEvent('pds:' + type, { bubbles: true, detail }));
  const finite = (v, min = -Number.MAX_SAFE_INTEGER, max = Number.MAX_SAFE_INTEGER) =>
    typeof v === 'number' && Number.isFinite(v) && v >= min && v <= max;
  function reducedWatch(ctx, fn) {
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', fn);
    ctx.observe(new MutationObserver(fn), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.on(document, 'visibilitychange', () => {
      if (document.hidden) fn(true);
    });
  }
  function task(root, ctx, options, button, spec) {
    let pending = null;
    const originalDisabled = button?.disabled || false,
      status = root.querySelector('[data-feedback-status]');
    function clear() {
      pending = null;
      root.removeAttribute('aria-busy');
      if (button) {
        button.disabled = originalDisabled;
        button.removeAttribute('aria-busy');
      }
    }
    function cancel() {
      if (!pending) return false;
      const old = pending;
      old.abort();
      clear();
      spec.cancel?.();
      return true;
    }
    async function run() {
      if (!ctx.alive || pending || button?.matches(':disabled')) return false;
      const controller = new AbortController();
      const active = () => ctx.alive && pending === controller && !controller.signal.aborted;
      pending = controller;
      let handled = false,
        response;
      const detail = {
        action: spec.action,
        value: root.dataset.value,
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
          response = options.onAction(spec.action, {
            root,
            value: root.dataset.value,
            signal: controller.signal
          });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!active()) {
          // A handler can cancel or destroy the task before we start listening for abort.
          Promise.resolve(response).catch(() => {});
          return false;
        }
        if (!handled) {
          clear();
          return false;
        }
        status.textContent = '';
        status.hidden = true;
        root.setAttribute('aria-busy', 'true');
        if (button) {
          button.disabled = true;
          button.setAttribute('aria-busy', 'true');
        }
        spec.start?.();
        const result = await Promise.race([
          Promise.resolve(response),
          new Promise(resolve =>
            controller.signal.addEventListener('abort', () => resolve(false), { once: true })
          )
        ]);
        if (!active()) return false;
        clear();
        if (result === false) {
          spec.cancel?.();
          return false;
        }
        spec.success?.(result);
        emit(root, 'result', { action: spec.action, result });
        return true;
      } catch (error) {
        if (!active()) return false;
        clear();
        spec.cancel?.();
        status.textContent = error?.message || root.dataset.errorLabel || PersonalDesign.message(root, 'action-error', '操作未完成，请重试。');
        status.hidden = false;
        return false;
      }
    }
    if (button) ctx.on(button, 'click', run);
    ctx.cleanup(() => {
      cancel();
      clear();
    });
    return { run, cancel, getBusy: () => Boolean(pending) };
  }
  PersonalDesign.register('count-up', '[data-pds-feedback="count-up"]', (root, ctx) => {
    const node = root.querySelector('[data-count-value]'),
      decimals = Number(root.dataset.decimals),
      from = Number(root.dataset.from);
    let target = Number(root.dataset.value),
      value = target,
      frame = null,
      played = false;
    const paint = n => {
      value = n;
      node.textContent = n.toLocaleString('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
      });
    };
    function cancel() {
      if (frame !== null) ctx.cancelFrame(frame);
      frame = null;
    }
    function setValue(next, { animate = true, start = value } = {}) {
      if (!ctx.alive || !finite(next)) return false;
      cancel();
      target = next;
      if (!animate || PersonalDesign.reduced() || document.hidden) {
        paint(next);
        return true;
      }
      const time = performance.now();
      paint(start);
      const tick = now => {
        frame = null;
        const p = Math.max(0, Math.min(1, (now - time) / 1400));
        paint(start + (target - start) * (1 - Math.pow(1 - p, 3)));
        if (p < 1) frame = ctx.frame(tick);
        else paint(target);
      };
      frame = ctx.frame(tick);
      return true;
    }
    const replay = () => {
      played = true;
      return setValue(target, { start: from });
    };
    paint(target);
    if (root.dataset.auto === 'true') {
      if (PersonalDesign.reduced()) paint(target);
      else if ('IntersectionObserver' in window) {
        const io = new IntersectionObserver(
          es => {
            if (es.some(e => e.isIntersecting) && !played) {
              replay();
              io.disconnect();
            }
          },
          { threshold: 0.4 }
        );
        ctx.observe(io, root);
      } else ctx.frame(replay);
    }
    reducedWatch(ctx, forced => {
      if (forced === true || PersonalDesign.reduced()) {
        cancel();
        paint(target);
      }
    });
    ctx.cleanup(cancel);
    return { setValue, replay, cancel, getValue: () => value, getTarget: () => target };
  });
  PersonalDesign.register('progress-ring', '[data-pds-feedback="progress-ring"]', (root, ctx) => {
    const view = root.querySelector('.d-ring'),
      fill = view.querySelector('.fg'),
      number = view.querySelector('b');
    let target = Number(root.dataset.value),
      value = root.dataset.auto === 'true' && !PersonalDesign.reduced() ? 0 : target,
      animation = null,
      frame = null;
    function paint(n) {
      value = Math.max(0, Math.min(100, n));
      number.textContent = Math.round(value) + '%';
      view.setAttribute('aria-valuenow', String(Math.round(value)));
    }
    function cancel() {
      if (frame !== null) ctx.cancelFrame(frame);
      frame = null;
      if (animation) {
        const offset = getComputedStyle(fill).strokeDashoffset;
        animation.cancel();
        animation = null;
        fill.style.strokeDashoffset = offset;
      }
    }
    function setValue(next, { animate = true, start = value } = {}) {
      if (!ctx.alive || !finite(next, 0, 100)) return false;
      cancel();
      target = next;
      const end = 264 * (1 - next / 100);
      if (!animate || PersonalDesign.reduced() || document.hidden) {
        fill.style.strokeDashoffset = String(end);
        paint(next);
        return true;
      }
      fill.style.strokeDashoffset = String(264 * (1 - start / 100));
      paint(start);
      const easing =
        getComputedStyle(root.querySelector('.pds-feedback')).getPropertyValue('--pds-ease').trim() ||
        'cubic-bezier(.22,1,.36,1)';
      animation = fill.animate([{ strokeDashoffset: 264 * (1 - start / 100) }, { strokeDashoffset: end }], {
        duration: 1300,
        easing,
        fill: 'forwards'
      });
      const current = animation;
      current.onfinish = () => {
        if (!ctx.alive || animation !== current) return;
        fill.style.strokeDashoffset = String(end);
        current.cancel();
        animation = null;
        paint(target);
        if (frame !== null) ctx.cancelFrame(frame);
        frame = null;
      };
      const tick = () => {
        frame = null;
        if (animation === current) {
          paint(100 * (1 - parseFloat(getComputedStyle(fill).strokeDashoffset) / 264));
          frame = ctx.frame(tick);
        }
      };
      frame = ctx.frame(tick);
      return true;
    }
    const replay = () => setValue(target, { start: 0 });
    fill.style.strokeDashoffset = String(264 * (1 - value / 100));
    paint(value);
    if (root.dataset.auto === 'true' && !PersonalDesign.reduced()) {
      if ('IntersectionObserver' in window) {
        const io = new IntersectionObserver(
          es => {
            if (es.some(e => e.isIntersecting)) {
              replay();
              io.disconnect();
            }
          },
          { threshold: 0.4 }
        );
        ctx.observe(io, root);
      } else ctx.frame(replay);
    }
    const button = root.querySelector('[data-feedback-replay]');
    if (button) ctx.on(button, 'click', replay);
    reducedWatch(ctx, forced => {
      if (forced === true || PersonalDesign.reduced()) setValue(target, { animate: false });
    });
    ctx.cleanup(cancel);
    return { setValue, replay, cancel, getValue: () => value, getTarget: () => target };
  });
  PersonalDesign.register('skeleton', '[data-pds-feedback="skeleton"]', (root, ctx, options) => {
    const surface = root.querySelector('.d-sk'),
      real = root.querySelector('[data-skeleton-content]'),
      copy = real.querySelector('.real-copy'),
      button = root.querySelector('[data-feedback-run]');
    let loaded = root.dataset.loaded === 'true',
      previous = loaded;
    function paint(next) {
      loaded = Boolean(next);
      surface.classList.toggle('done', loaded);
      root.dataset.loaded = String(loaded);
      real.inert = !loaded;
      real.setAttribute('aria-hidden', String(!loaded));
    }
    function render(value) {
      if (typeof value === 'string') copy.textContent = value;
      else if (value instanceof Node) copy.replaceChildren(value);
      else return false;
      paint(true);
      return true;
    }
    function setText(text) {
      if (!ctx.alive || typeof text !== 'string') return false;
      operation.cancel();
      return render(text);
    }
    function setNode(node) {
      if (!ctx.alive || !(node instanceof Node)) return false;
      operation.cancel();
      return render(node);
    }
    const operation = task(root, ctx, options, button, {
      action: 'load',
      start() {
        previous = loaded;
        if (real.contains(document.activeElement)) root.focus({ preventScroll: true });
        paint(false);
      },
      success(result) {
        const next = typeof result === 'string' ? result : (result?.node ?? result?.text ?? result?.content);
        if (next === undefined) paint(true);
        else if (!render(next)) paint(previous);
      },
      cancel() {
        paint(previous);
      }
    });
    paint(loaded);
    return {
      ...operation,
      load: operation.run,
      setText,
      setContent: setText,
      setNode,
      getLoaded: () => loaded
    };
  });
  function resultLabel(button) {
    const text = button.querySelector('span');
    const original = text.textContent;
    const accessible = button.getAttribute('aria-label');
    const minimum = button.style.minWidth;
    return {
      reserve() {
        button.style.minWidth = button.getBoundingClientRect().width + 'px';
      },
      show(label) {
        text.textContent = label;
        button.setAttribute('aria-label', label);
      },
      restore() {
        text.textContent = original;
        button.style.minWidth = minimum;
        if (accessible === null) button.removeAttribute('aria-label');
        else button.setAttribute('aria-label', accessible);
      }
    };
  }
  PersonalDesign.register('loading-button', '[data-pds-feedback="loading-button"]', (root, ctx, options) => {
    const button = root.querySelector('[data-feedback-run]');
    const label = resultLabel(button);
    let timer;
    function restore() {
      ctx.cancelTimer(timer);
      button.classList.remove('loading');
      label.restore();
    }
    const operation = task(root, ctx, options, button, {
      action: 'submit',
      start() {
        restore();
        label.reserve();
        button.classList.add('loading');
      },
      success() {
        button.classList.remove('loading');
        label.show(root.dataset.successLabel || PersonalDesign.message(root, 'complete', '已完成'));
        timer = ctx.timeout(restore, 1500);
      },
      cancel: restore
    });
    ctx.cleanup(restore);
    return {
      ...operation,
      cancel() {
        if (!ctx.alive) return false;
        const busy = operation.cancel();
        restore();
        return busy;
      }
    };
  });
  PersonalDesign.register('copy-button', '[data-pds-feedback="copy-button"]', (root, ctx, options) => {
    const wrap = root.querySelector('.d-copy'),
      button = root.querySelector('[data-feedback-run]'),
      status = root.querySelector('[data-feedback-status]'),
      label = resultLabel(button);
    let request = 0,
      busy = false,
      timer;
    function restore() {
      ctx.cancelTimer(timer);
      wrap.classList.remove('done');
      label.restore();
    }
    function cancel() {
      request++;
      busy = false;
      restore();
      return true;
    }
    async function copy() {
      if (!ctx.alive || busy || button.matches(':disabled')) return false;
      const current = ++request;
      busy = true;
      restore();
      status.hidden = true;
      label.reserve();
      let success = false;
      try {
        success = options.onCopy
          ? await options.onCopy(root.dataset.copyText)
          : await PersonalDesign.copy(root.dataset.copyText);
      } catch {}
      if (!ctx.alive || current !== request) return false;
      busy = false;
      if (success !== true) {
        restore();
        status.textContent = root.dataset.errorLabel || PersonalDesign.message(root, 'copy-error', '未能复制，请重试。');
        status.hidden = false;
        return false;
      }
      wrap.classList.add('done');
      label.show(root.dataset.successLabel || PersonalDesign.message(root, 'copied', '已复制'));
      emit(root, 'copied', { text: root.dataset.copyText });
      timer = ctx.timeout(restore, 1700);
      return true;
    }
    ctx.on(button, 'click', copy);
    ctx.cleanup(cancel);
    return {
      copy,
      cancel() {
        return ctx.alive ? cancel() : false;
      },
      setText(value) {
        if (!ctx.alive || typeof value !== 'string') return false;
        cancel();
        root.dataset.copyText = value;
        return true;
      }
    };
  });
  PersonalDesign.register('confetti', '[data-pds-feedback="confetti"]', (root, ctx, options) => {
    const view = root.querySelector('.d-conf'),
      button = root.querySelector('[data-feedback-run]'),
      particles = new Map();
    function clear() {
      particles.forEach((animation, node) => {
        animation.cancel();
        node.remove();
      });
      particles.clear();
    }
    function celebrate() {
      if (!ctx.alive) return false;
      clear();
      if (PersonalDesign.reduced()) return true;
      const colors = ['coral', 'gold', 'rose', 'blue', 'violet'],
        box = view.getBoundingClientRect(),
        anchor = button.getBoundingClientRect();
      for (let i = 0; i < 18; i++) {
        const node = document.createElement('i');
        node.setAttribute('aria-hidden', 'true');
        node.style.left = anchor.left + anchor.width / 2 - box.left + 'px';
        node.style.top = anchor.top + anchor.height / 2 - box.top + 'px';
        node.style.background = 'var(--pds-celebration-' + colors[i % colors.length] + ')';
        if (i % 3 === 0) node.style.borderRadius = '50%';
        view.append(node);
        const angle = (Math.PI * 2 * i) / 18 + Math.random() * 0.35,
          distance = 62 + Math.random() * 72,
          animation = node.animate(
            [
              { transform: 'translate(-50%,-50%) rotate(0deg)', opacity: 1 },
              {
                transform: `translate(${Math.cos(angle) * distance}px,${Math.sin(angle) * distance + 46}px) rotate(${Math.random() * 600 - 300}deg)`,
                opacity: 0
              }
            ],
            { duration: 820 + Math.random() * 420, easing: 'cubic-bezier(.2,.7,.3,1)' }
          );
        particles.set(node, animation);
        animation.onfinish = () => {
          particles.delete(node);
          node.remove();
        };
      }
      return true;
    }
    const operation = task(root, ctx, options, button, { action: 'submit', success: celebrate });
    reducedWatch(ctx, forced => {
      if (forced === true || PersonalDesign.reduced()) clear();
    });
    ctx.cleanup(clear);
    return {
      ...operation,
      celebrate,
      cancel() {
        if (!ctx.alive) return false;
        const busy = operation.cancel();
        clear();
        return busy;
      }
    };
  });
  PersonalDesign.register('notification-badge', '[data-pds-feedback="notification-badge"]', (root, ctx) => {
    const button = root.querySelector('[data-badge-action]'),
      badge = button.querySelector('.bd'),
      maximum = Number(root.dataset.maximum);
    let count = Number(root.dataset.count),
      timer;
    function setCount(next, { animate = true } = {}) {
      if (!ctx.alive || !finite(next, 0) || !Number.isInteger(next)) return false;
      count = next;
      root.dataset.count = String(count);
      badge.textContent = count > maximum ? maximum + '+' : String(count);
      badge.hidden = count === 0;
      button.setAttribute('aria-label', PersonalDesign.message(root, 'unread', '{label}，{count}条未读', {
        label: root.dataset.label, count
      }));
      ctx.cancelTimer(timer);
      badge.classList.remove('bump');
      if (animate && count && !PersonalDesign.reduced()) {
        void badge.offsetWidth;
        badge.classList.add('bump');
        timer = ctx.timeout(() => badge.classList.remove('bump'), 220);
      }
      emit(root, 'notification', { count });
      return true;
    }
    ctx.on(button, 'click', () => {
      if (!button.matches(':disabled')) emit(root, 'activate', { count });
    });
    ctx.cleanup(() => {
      ctx.cancelTimer(timer);
      badge.classList.remove('bump');
    });
    setCount(count, { animate: false });
    return { setCount, getCount: () => count };
  });
})();
