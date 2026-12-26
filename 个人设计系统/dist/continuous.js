import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('continuous', '[data-pds-continuous]', (root, ctx) => {
    const rows = [...root.querySelectorAll('.pds-loop-row')].map(row => ({
      row,
      track: row.firstElementChild,
      original: row.querySelector('[data-loop-original]'),
      animation: null,
      base: row.querySelector('[data-loop-original]').textContent,
      distance: 0
    }));
    let manual = false,
      offscreen = false,
      override = false,
      hover = false,
      focus = false,
      frame = null;
    function pause() {
      const stopped =
        offscreen || manual || ((hover || focus) && !override) || document.hidden || PersonalDesign.reduced();
      rows.forEach(r => {
        if (r.animation) {
          if (stopped) r.animation.pause();
          else r.animation.play();
        }
      });
      root.dataset.paused = String(stopped);
    }
    function measure() {
      if (!ctx.alive || !root.clientWidth) return false;
      for (const r of rows) {
        const old = r.animation
          ? Math.abs(new DOMMatrixReadOnly(getComputedStyle(r.track).transform).m41)
          : 0;
        r.animation?.cancel();
        r.animation = null;
        r.track.querySelectorAll('[data-loop-copy]').forEach(n => n.remove());
        r.original.textContent = r.base;
        r.original.style.paddingRight = '32px';
        const tile = r.original.getBoundingClientRect().width;
        if (!tile) continue;
        const count = Math.max(1, Math.ceil(root.clientWidth / tile));
        r.original.textContent = '';
        for (let i = 0; i < count; i++) {
          const span = document.createElement('span');
          span.textContent = r.base;
          span.style.display = 'inline-block';
          span.style.paddingRight = '32px';
          if (i) {
            span.setAttribute('data-loop-copy', '');
            span.setAttribute('aria-hidden', 'true');
            span.inert = true;
          }
          r.original.append(span);
        }
        r.original.style.paddingRight = '0';
        const copy = r.original.cloneNode(true);
        copy.removeAttribute('data-loop-original');
        copy.setAttribute('data-loop-copy', '');
        copy.setAttribute('aria-hidden', 'true');
        copy.inert = true;
        r.track.append(copy);
        const distance = r.original.getBoundingClientRect().width;
        r.distance = distance;
        if (!PersonalDesign.reduced()) {
          const duration = Number(r.row.dataset.duration) * count * 1000,
            reverse = r.row.dataset.reverse === 'true';
          r.animation = r.track.animate(
            [{ transform: 'translateX(0)' }, { transform: `translateX(${-distance}px)` }],
            { duration, iterations: Infinity, direction: reverse ? 'reverse' : 'normal', easing: 'linear' }
          );
          r.animation.currentTime =
            (reverse ? 1 - (old % distance) / distance : (old % distance) / distance) * duration;
        }
      }
      pause();
      return true;
    }
    function schedule() {
      if (frame !== null) return;
      frame = ctx.frame(() => {
        frame = null;
        measure();
      });
    }
    ctx.on(root, 'pointerenter', () => {
      hover = true;
      override = false;
      pause();
    });
    ctx.on(root, 'pointerleave', () => {
      hover = false;
      pause();
    });
    ctx.on(root, 'focusin', () => {
      focus = true;
      override = false;
      pause();
    });
    ctx.on(root, 'focusout', e => {
      if (!root.contains(e.relatedTarget)) {
        focus = false;
        pause();
      }
    });
    ctx.on(root, 'keydown', e => {
      if (e.target === root && e.key === ' ') {
        e.preventDefault();
        if (root.dataset.paused === 'true') {
          manual = false;
          override = true;
        } else manual = true;
        pause();
      }
    });
    ctx.on(document, 'visibilitychange', pause);
    ctx.on(window, 'resize', schedule);
    if ('ResizeObserver' in window) ctx.observe(new ResizeObserver(schedule), root);
    document.fonts?.ready.then(() => {
      if (ctx.alive) schedule();
    });
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', schedule);
    ctx.observe(new MutationObserver(schedule), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.cleanup(() =>
      rows.forEach(r => {
        r.animation?.cancel();
        r.track.querySelectorAll('[data-loop-copy]').forEach(n => n.remove());
        r.original.textContent = r.base;
        r.original.style.paddingRight = '';
      })
    );
    measure();
    return {
      measure,
      setOffscreen(value) {
        if (ctx.alive) {
          offscreen = Boolean(value);
          pause();
        }
      },
      pause() {
        if (!ctx.alive) return false;
        manual = true;
        pause();
        return true;
      },
      resume() {
        if (!ctx.alive) return false;
        manual = false;
        override = true;
        pause();
        return true;
      },
      getPaused: () => root.dataset.paused === 'true',
      getDistances: () => rows.map(r => r.distance)
    };
  });
})();
