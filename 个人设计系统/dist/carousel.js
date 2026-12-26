import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('carousel', '[data-pds-carousel]', (root, ctx) => {
    const track = root.querySelector('.pds-carousel-track'),
      prev = root.querySelector('[data-carousel-prev]'),
      next = root.querySelector('[data-carousel-next]'),
      count = root.querySelector('.pds-carousel-count');
    let index = 0,
      value = null,
      frame = null,
      goals = [],
      max = 0,
      requested = null;
    const slides = () => [...track.querySelectorAll(':scope > .pds-carousel-slide')];
    function paint() {
      if (!track.clientWidth) return;
      const rows = slides();
      max = Math.max(0, track.scrollWidth - track.clientWidth);
      const x = Math.max(0, Math.min(max, track.scrollLeft)),
        r = track.getBoundingClientRect();
      goals = rows.map(n =>
        Math.max(
          0,
          Math.min(
            max,
            n.getBoundingClientRect().left -
              r.left +
              track.scrollLeft -
              track.clientLeft +
              n.offsetWidth / 2 -
              track.clientWidth / 2
          )
        )
      );
      if (x <= 1) index = 0;
      else if (x >= max - 1) index = rows.length - 1;
      else index = goals.reduce((best, p, i) => (Math.abs(p - x) < Math.abs(goals[best] - x) ? i : best), 0);
      const row = rows[index];
      prev.disabled = x <= 1;
      next.disabled = x >= max - 1;
      const label = String(index + 1).padStart(2, '0') + ' / ' + String(rows.length).padStart(2, '0');
      if (count.textContent !== label) count.textContent = label;
      track.setAttribute('aria-label', root.getAttribute('aria-label'));
      if (row && row.dataset.value !== value) {
        value = row.dataset.value;
        root.dispatchEvent(
          new CustomEvent('pds:carousel', {
            bubbles: true,
            detail: { value, index, atStart: prev.disabled, atEnd: next.disabled }
          })
        );
      }
    }
    function measure() {
      if (!ctx.alive) return false;
      requested = null;
      paint();
      return true;
    }
    function moveTo(position) {
      if (!ctx.alive) return false;
      const target = Math.max(0, Math.min(max, position));
      if (Math.abs(target - track.scrollLeft) < 1) return false;
      requested = target;
      track.scrollTo({ left: target, behavior: PersonalDesign.reduced() ? 'instant' : 'smooth' });
      return true;
    }
    function step(direction) {
      if (!ctx.alive) return false;
      paint();
      const x = requested ?? track.scrollLeft;
      const target = direction < 0 ? [...goals].reverse().find(p => p < x - 1) : goals.find(p => p > x + 1);
      return target === undefined ? false : moveTo(target);
    }
    function schedule() {
      if (frame !== null) return;
      frame = ctx.frame(() => {
        frame = null;
        paint();
      });
    }
    ctx.on(track, 'scroll', schedule, { passive: true });
    ctx.on(track, 'scrollend', () => {
      requested = null;
      paint();
    });
    ctx.on(track, 'pointerdown', () => (requested = null));
    ctx.on(track, 'wheel', () => (requested = null), { passive: true });
    ctx.on(prev, 'click', () => step(-1));
    ctx.on(next, 'click', () => step(1));
    ctx.on(track, 'keydown', e => {
      if (e.target !== track || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
      e.preventDefault();
      if (e.key === 'Home') moveTo(0);
      else if (e.key === 'End') moveTo(max);
      else step(e.key === 'ArrowLeft' ? -1 : 1);
    });
    const settle = () => {
      if (PersonalDesign.reduced()) {
        track.scrollTo({ left: requested ?? track.scrollLeft, behavior: 'instant' });
        requested = null;
        paint();
      }
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', settle);
    ctx.observe(new MutationObserver(settle), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.on(window, 'resize', measure);
    ctx.on(track, 'load', measure, true);
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver(measure);
      ctx.observe(ro, track);
      slides().forEach(n => ctx.observe(ro, n));
    }
    ctx.observe(new MutationObserver(() => measure()), track, {
      childList: true,
      subtree: true,
      characterData: true
    });
    document.fonts?.ready.then(() => {
      if (ctx.alive) measure();
    });
    ctx.cleanup(() => {
      track.scrollTo({ left: track.scrollLeft, behavior: 'instant' });
      requested = null;
    });
    paint();
    return {
      measure,
      next: () => step(1),
      previous: () => step(-1),
      goTo(v) {
        if (!ctx.alive) return false;
        paint();
        const i = slides().findIndex(n => n.dataset.value === String(v));
        return i < 0 ? false : moveTo(goals[i]);
      },
      getValue: () => value,
      getIndex: () => index
    };
  });
})();
