PersonalDesign.register('custom-cursor', '[data-node="d-cursor"]', (cur, ctx) => {
  const blob = cur.querySelector('.cur'),
    surface = cur.closest('.stage') || cur,
    native = matchMedia('(forced-colors: active), (prefers-reduced-motion: reduce)');
  const useNative = () => native.matches || PersonalDesign.reduced();
  let frame = null,
    x = 0,
    y = 0,
    capture = null;
  const paint = () => {
    frame = null;
    blob.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`;
  };
  const move = e => {
    if (useNative()) return leave();
    const r = cur.getBoundingClientRect();
    x = e.clientX - r.left;
    y = e.clientY - r.top;
    if (x < 0 || y < 0 || x > r.width || y > r.height) {
      leave();
      return;
    }
    if (!cur.classList.contains('pointer-inside')) {
      paint();
      cur.classList.add('pointer-inside');
    } else if (frame === null) frame = ctx.frame(paint);
  };
  const release = () => {
    if (capture !== null && surface.hasPointerCapture?.(capture)) surface.releasePointerCapture(capture);
    capture = null;
    cur.classList.remove('press');
  };
  const leave = () => {
    release();
    cur.classList.remove('pointer-inside');
    if (frame !== null) ctx.cancelFrame(frame);
    frame = null;
  };
  ctx.on(surface, 'pointerenter', move);
  ctx.on(surface, 'pointermove', move);
  ctx.on(surface, 'pointerdown', e => {
    if (e.button !== 0 || useNative()) return;
    move(e);
    if (!cur.classList.contains('pointer-inside')) return;
    e.preventDefault();
    cur.classList.add('press');
    if (e.isTrusted) {
      surface.setPointerCapture(e.pointerId);
      capture = e.pointerId;
    }
  });
  ctx.on(window, 'pointerup', release, true);
  ctx.on(surface, 'lostpointercapture', release);
  ctx.on(surface, 'dragstart', e => e.preventDefault());
  ctx.on(surface, 'selectstart', e => e.preventDefault());
  ctx.on(surface, 'pointercancel', leave);
  ctx.on(surface, 'pointerleave', leave);
  ctx.on(window, 'blur', leave);
  ctx.on(native, 'change', leave);
  ctx.observe(new MutationObserver(() => {
    if (useNative()) leave();
  }), document.documentElement, { attributes: true, attributeFilter: ['data-motion'] });
  ctx.cleanup(leave);
  return {};
});
