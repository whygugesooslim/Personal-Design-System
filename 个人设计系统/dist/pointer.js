import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register(
    'material-pointer',
    '[data-pds-material="spotlight"],[data-pds-material="tilt"],[data-pds-material="magnetic"]',
    (root, ctx) => {
      const kind = root.dataset.pdsMaterial,
        area = root.querySelector(kind === 'spotlight' ? '.c' : kind === 'tilt' ? '.d-tilt' : '.d-mag'),
        target = root.querySelector('[data-material-target]'),
        card = kind === 'tilt' ? root.querySelector('.c') : target;
      let frame = null,
        last = null;
      function reset() {
        if (frame !== null) ctx.cancelFrame(frame);
        frame = null;
        last = null;
        card.style.transform = '';
        card.style.removeProperty('--x');
        card.style.removeProperty('--y');
        root.dataset.tracking = 'false';
      }
      function paint() {
        frame = null;
        if (!last || !ctx.alive || PersonalDesign.reduced() || target.disabled) {
          reset();
          return;
        }
        const e = last,
          r = area.getBoundingClientRect();
        if (!r.width || !r.height) {
          reset();
          return;
        }
        const x = Math.max(0, Math.min(r.width, e.x - r.left)),
          y = Math.max(0, Math.min(r.height, e.y - r.top));
        root.dataset.tracking = 'true';
        if (kind === 'spotlight') {
          card.style.setProperty('--x', x + 'px');
          card.style.setProperty('--y', y + 'px');
        } else if (kind === 'tilt')
          card.style.transform = `rotateY(${(x / r.width - 0.5) * 14}deg) rotateX(${-(y / r.height - 0.5) * 14}deg)`;
        else {
          const b = card.getBoundingClientRect(),
            dx = e.x - (b.left + b.width / 2),
            dy = e.y - (b.top + b.height / 2);
          card.style.transform =
            Math.hypot(dx, dy) < 90
              ? `translate(${Math.max(-12, Math.min(12, dx * 0.22))}px,${Math.max(-12, Math.min(12, dy * 0.22))}px)`
              : '';
        }
      }
      function move(e) {
        if (e.pointerType === 'touch') return;
        last = { x: e.clientX, y: e.clientY };
        if (frame === null) frame = ctx.frame(paint);
      }
      ctx.on(area, 'pointermove', move);
      ctx.on(area, 'pointerleave', reset);
      ctx.on(area, 'pointercancel', reset);
      ctx.on(window, 'blur', reset);
      ctx.on(window, 'resize', reset);
      ctx.on(document, 'scroll', reset, true);
      ctx.on(document, 'visibilitychange', () => {
        if (document.hidden) reset();
      });
      ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', reset);
      ctx.observe(new MutationObserver(reset), document.documentElement, {
        attributes: true,
        attributeFilter: ['data-motion']
      });
      if (kind === 'magnetic')
        ctx.on(target, 'click', () => {
          if (!target.disabled)
            root.dispatchEvent(
              new CustomEvent('pds:activate', { bubbles: true, detail: { value: target.dataset.value } })
            );
        });
      ctx.cleanup(reset);
      return { reset, getTracking: () => root.dataset.tracking === 'true' };
    }
  );
})();
