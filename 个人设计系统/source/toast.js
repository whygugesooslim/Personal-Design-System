/* 09 shares viewport space across projects. Each instance owns its timers. */
(() => {
  const duration = node =>
    Math.max(
      0,
      ...getComputedStyle(node)
        .transitionDuration.split(',')
        .map(t => parseFloat(t) * (t.trim().endsWith('ms') ? 1 : 1000))
    );
  PersonalDesign.register('toast', '[data-pds-toast]', (root, ctx) => {
    const surface = root.querySelector('[data-toast-surface]'),
      message = root.querySelector('[data-toast-message]'),
      progress = root.querySelector('.pds-toast-progress');
    let timer = null,
      exit = null,
      animation = null,
      opened = false,
      shownDuration = 0;
    const originalBottom = surface.style.bottom;
    function arrange() {
      if (root.hasAttribute('data-toast-local')) return;
      const stack = root.ownerDocument.querySelectorAll(
        '[data-pds-toast][data-open=true]:not([data-toast-local]) > [data-toast-surface]'
      );
      let bottom = 16;
      for (let i = stack.length - 1; i >= 0; i--) {
        const height = stack[i].offsetHeight;
        if (!height) continue;
        stack[i].style.bottom = bottom + 'px';
        bottom += height + 8;
      }
    }
    function cancel() {
      ctx.cancelTimer(timer);
      timer = null;
      if (animation) {
        animation.cancel();
        animation = null;
      }
    }
    function finish() {
      ctx.cancelTimer(exit);
      exit = null;
      if (!opened) {
        surface.hidden = true;
        root.dataset.state = 'closed';
      }
    }
    function close(immediate = false) {
      if (!ctx.alive && !immediate) return false;
      cancel();
      ctx.cancelTimer(exit);
      exit = null;
      opened = false;
      root.dataset.open = 'false';
      root.dataset.state = 'closing';
      surface.setAttribute('aria-hidden', 'true');
      arrange();
      if (immediate || PersonalDesign.reduced()) finish();
      else exit = ctx.timeout(finish, duration(surface) + 40);
    }
    function show(text, { duration: ms = Number(root.dataset.duration) } = {}) {
      if (!ctx.alive) return false;
      if (!Number.isFinite(ms) || ms < 0 || ms > 600000) throw new Error('提示持续时间须在0至600000ms');
      cancel();
      ctx.cancelTimer(exit);
      exit = null;
      message.textContent = String(text);
      surface.hidden = false;
      surface.setAttribute('aria-hidden', 'false');
      if (!opened) {
        root.dataset.open = 'false';
        void surface.offsetWidth;
      }
      opened = true;
      shownDuration = ms;
      root.dataset.open = 'true';
      root.dataset.state = 'open';
      arrange();
      progress.hidden = ms === 0 || PersonalDesign.reduced();
      if (ms > 0) {
        if (!PersonalDesign.reduced())
          animation = progress.animate([{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], {
            duration: ms,
            easing: 'linear',
            fill: 'forwards'
          });
        timer = ctx.timeout(() => close(), ms);
      }
      root.dispatchEvent(
        new CustomEvent('pds:toast', { bubbles: true, detail: { message: String(text), duration: ms } })
      );
      return true;
    }
    root.dataset.open = 'false';
    root.dataset.state = 'closed';
    surface.hidden = true;
    root
      .querySelectorAll('[data-toast-trigger]')
      .forEach(b => ctx.on(b, 'click', () => show(message.textContent)));
    const settle = () => {
      if (PersonalDesign.reduced()) {
        if (animation) {
          animation.cancel();
          animation = null;
        }
        progress.hidden = true;
        if (!opened) finish();
      }
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', settle);
    ctx.observe(new MutationObserver(settle), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    const resize = () => { if (opened) arrange(); };
    if ('ResizeObserver' in window) ctx.observe(new ResizeObserver(resize), surface);
    else ctx.on(window, 'resize', resize);
    ctx.cleanup(() => {
      close(true);
      surface.style.bottom = originalBottom;
    });
    return { show, close: () => close(), getOpen: () => opened, getDuration: () => shownDuration };
  });
})();
