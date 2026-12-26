import { PersonalDesign } from "./runtime.js";
(() => {
  const emit = (root, type, detail) =>
    root.dispatchEvent(new CustomEvent('pds:' + type, { bubbles: true, detail }));
  function watch(root, ctx, settle) {
    const check = () => {
      if (PersonalDesign.reduced() || document.hidden || root.closest('[hidden],[inert]')) settle();
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', check);
    ctx.observe(new MutationObserver(check), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.observe(new MutationObserver(check), root.parentElement || root, {
      attributes: true,
      subtree: true,
      attributeFilter: ['hidden', 'inert']
    });
    ctx.on(document, 'visibilitychange', check);
  }
  for (const [kind, selector, cls] of [
    ['easing-compare', '.d-race', 'run'],
    ['spring-drop', '.d-spring', 'bounce'],
    ['stagger-reveal', '.d-stag', 'run']
  ])
    PersonalDesign.register(kind, '[data-pds-sequence="' + kind + '"]', (root, ctx) => {
      const surface = root.querySelector(selector);
      let token = 0,
        timer = null,
        state = 'idle';
      const measure = () => {
        if (!ctx.alive) return;
        for (const rail of surface.querySelectorAll('.rail')) {
          const ball = rail.querySelector('.ball');
          ball.style.setProperty(
            '--pds-race-distance',
            Math.max(0, rail.clientWidth - ball.offsetWidth) + 'px'
          );
        }
      };
      function finish() {
        ctx.cancelTimer(timer);
        surface.classList.remove(cls);
        surface.dataset.settled = 'true';
        if (kind === 'easing-compare')
          surface.querySelectorAll('.ball').forEach(b => (b.style.left = 'var(--pds-race-distance)'));
        state = 'settled';
        root.dataset.state = state;
      }
      function cancel() {
        if (!ctx.alive) return false;
        token++;
        finish();
        return true;
      }
      function replay() {
        if (!ctx.alive) return false;
        token++;
        ctx.cancelTimer(timer);
        measure();
        surface.classList.remove(cls);
        delete surface.dataset.settled;
        surface.querySelectorAll('.ball').forEach(b => b.style.removeProperty('left'));
        void surface.offsetWidth;
        if (PersonalDesign.reduced() || document.hidden || root.closest('[hidden],[inert]')) {
          finish();
          return true;
        }
        surface.classList.add(cls);
        state = 'playing';
        root.dataset.state = state;
        let duration =
          kind === 'easing-compare'
            ? 1500
            : kind === 'spring-drop'
              ? 1150
              : parseFloat(getComputedStyle(root).getPropertyValue('--pds-stagger')) +
                Math.min(
                  Math.max(0, surface.children.length - 1) *
                    parseFloat(getComputedStyle(root).getPropertyValue('--pds-stagger-gap')),
                  parseFloat(getComputedStyle(root).getPropertyValue('--pds-stagger-cap'))
                );
        const current = token;
        timer = ctx.timeout(() => {
          if (current === token) {
            finish();
            emit(root, 'sequence-end', { kind });
          }
        }, duration);
        return true;
      }
      ctx.on(root.querySelector('[data-sequence-replay]') || root, 'click', e => {
        if (e.target.closest('[data-sequence-replay]')) replay();
      });
      ctx.observe(new ResizeObserver(measure), surface);
      ctx.on(window, 'resize', measure);
      watch(root, ctx, () => {
        if (state === 'playing') cancel();
      });
      ctx.cleanup(() => {
        token++;
        ctx.cancelTimer(timer);
        surface.classList.remove(cls);
        surface.querySelectorAll('.ball').forEach(b => b.style.removeProperty('left'));
        delete surface.dataset.settled;
      });
      measure();
      if (root.dataset.auto === 'true') {
        const io = ctx.observe(
          new IntersectionObserver(
            es => {
              if (es.some(e => e.isIntersecting)) {
                replay();
                io.disconnect();
              }
            },
            { threshold: 0.4 }
          ),
          surface
        );
      }
      return { replay, cancel, getState: () => state };
    });
  PersonalDesign.register('ripple-button', '[data-pds-sequence="ripple-button"]', (root, ctx) => {
    const button = root.querySelector('.r'),
      particles = new Map();
    function clear() {
      for (const [node, timer] of particles) {
        ctx.cancelTimer(timer);
        node.remove();
      }
      particles.clear();
    }
    function pulse(x, y) {
      if (
        !ctx.alive ||
        button.matches(':disabled') ||
        PersonalDesign.reduced() ||
        [x, y].some(v => v !== undefined && (typeof v !== 'number' || !Number.isFinite(v)))
      )
        return false;
      const r = button.getBoundingClientRect();
      while (particles.size >= 12) {
        const [node, timer] = particles.entries().next().value;
        ctx.cancelTimer(timer);
        node.remove();
        particles.delete(node);
      }
      const span = document.createElement('span');
      span.className = 'rp';
      span.style.cssText =
        'width:90px;height:90px;left:' +
        (Math.min(r.width, Math.max(0, x ?? r.width / 2)) - 45) +
        'px;top:' +
        (Math.min(r.height, Math.max(0, y ?? r.height / 2)) - 45) +
        'px';
      button.append(span);
      const timer = ctx.timeout(() => {
        span.remove();
        particles.delete(span);
      }, 640);
      particles.set(span, timer);
      return true;
    }
    ctx.on(button, 'click', e => {
      if (button.matches(':disabled')) return;
      const r = button.getBoundingClientRect();
      pulse(e.detail === 0 ? undefined : e.clientX - r.left, e.detail === 0 ? undefined : e.clientY - r.top);
      emit(root, 'activate', { value: root.dataset.value });
    });
    watch(root, ctx, clear);
    ctx.cleanup(clear);
    return {
      pulse,
      cancel() {
        if (!ctx.alive) return false;
        clear();
        return true;
      }
    };
  });
})();
