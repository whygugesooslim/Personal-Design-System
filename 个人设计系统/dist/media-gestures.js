import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('like', '[data-pds-like]', (root, ctx) => {
    const target = root.querySelector('.pds-like-target'),
      heart = root.querySelector('.pds-like-heart');
    let liked = target.getAttribute('aria-pressed') === 'true',
      animation = null,
      tap = null,
      touch = null;
    const disabled = () =>
      target.getAttribute('aria-disabled') === 'true' || Boolean(root.closest('[inert],[hidden]'));
    function stop() {
      animation?.cancel();
      animation = null;
    }
    function setLiked(value, { animate = false, reason = 'api' } = {}) {
      if (!ctx.alive || disabled()) return false;
      const previous = liked;
      liked = Boolean(value);
      target.setAttribute('aria-pressed', String(liked));
      root.dataset.liked = String(liked);
      stop();
      if (liked && animate && !PersonalDesign.reduced())
        animation = heart.animate(
          [
            { opacity: 0, transform: 'scale(.4)' },
            { opacity: 1, transform: 'scale(1.18)', offset: 0.18 },
            { transform: 'scale(.96)', offset: 0.32 },
            { transform: 'scale(1)', offset: 0.45 },
            { opacity: 1, offset: 0.72 },
            { opacity: 0, transform: 'scale(1.04)' }
          ].map(frame => ({ ...frame, easing: 'cubic-bezier(.22,1,.36,1)' })),
          { duration: 800, easing: 'linear' }
        );
      if (previous !== liked)
        root.dispatchEvent(
          new CustomEvent('pds:like', {
            bubbles: true,
            detail: { value: root.dataset.value, liked, previous, reason }
          })
        );
      return true;
    }
    ctx.on(target, 'dblclick', e => {
      e.preventDefault();
      if (tap?.handled && performance.now() - tap.time < 500) return;
      setLiked(true, { animate: true, reason: 'double-click' });
    });
    ctx.on(target, 'pointerdown', e => {
      if (e.pointerType === 'touch') touch = { x: e.clientX, y: e.clientY, moved: false };
    });
    ctx.on(target, 'pointermove', e => {
      if (touch && Math.hypot(e.clientX - touch.x, e.clientY - touch.y) > 10) touch.moved = true;
    });
    ctx.on(target, 'pointerup', e => {
      if (e.pointerType !== 'touch' || disabled()) return;
      if (!touch || touch.moved) {
        touch = null;
        tap = null;
        return;
      }
      touch = null;
      const now = performance.now();
      if (tap && now - tap.time < 320 && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 24) {
        setLiked(true, { animate: true, reason: 'double-tap' });
        tap = { time: now, handled: true };
      } else tap = { time: now, x: e.clientX, y: e.clientY };
    });
    ctx.on(target, 'pointercancel', () => {
      tap = null;
      touch = null;
    });
    ctx.on(target, 'keydown', e => {
      if (['Enter', ' '].includes(e.key)) {
        e.preventDefault();
        setLiked(true, { animate: true, reason: 'keyboard' });
      }
    });
    ctx.on(root.closest('form') || root, 'reset', e =>
      ctx.timeout(() => {
        if (!e.defaultPrevented) setLiked(target.getAttribute('data-default-liked') === 'true');
      }, 0)
    );
    target.dataset.defaultLiked ??= String(liked);
    root.dataset.liked = String(liked);
    const settle = () => {
      if (PersonalDesign.reduced()) stop();
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', settle);
    ctx.observe(new MutationObserver(settle), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.cleanup(() => {
      stop();
      tap = null;
    });
    return { getLiked: () => liked, setLiked };
  });
  PersonalDesign.register('compare', '[data-pds-compare]', (root, ctx) => {
    const input = root.querySelector('input[type=range]');
    function paint(reason) {
      root.style.setProperty('--pds-compare-position', input.value + '%');
      if (reason)
        root.dispatchEvent(
          new CustomEvent('pds:compare', { bubbles: true, detail: { value: Number(input.value), reason } })
        );
    }
    function setValue(value) {
      if (!ctx.alive || input.disabled) return false;
      if (!Number.isFinite(Number(value))) throw new Error('对比位置须是数字');
      input.value = String(Math.max(0, Math.min(100, Number(value))));
      paint('api');
      return true;
    }
    ctx.on(input, 'input', () => paint('input'));
    ctx.on(root.closest('form') || root, 'reset', () => ctx.timeout(() => paint('reset'), 0));
    paint();
    return { getValue: () => Number(input.value), setValue };
  });
})();
