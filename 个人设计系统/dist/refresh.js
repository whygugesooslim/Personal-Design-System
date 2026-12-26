import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('refresh', '[data-pds-refresh]', (root, ctx, options) => {
    const content = root.querySelector('.pds-refresh-content'),
      status = root.querySelector('[data-gesture-status]');
    let drag = null,
      pending = null;
    const disabled = () =>
      root.getAttribute('aria-disabled') === 'true' || Boolean(root.closest('[hidden],[inert]'));
    function cancel() {
      if (!drag) return;
      const d = drag;
      drag = null;
      delete root.dataset.pulling;
      if (d.node?.hasPointerCapture(d.id)) d.node.releasePointerCapture(d.id);
      if (!pending) content.style.transform = '';
    }
    async function refresh() {
      if (!ctx.alive || pending || disabled()) return false;
      cancel();
      const controller = new AbortController();
      pending = controller;
      let response,
        handled = false;
      const detail = {
        action: 'refresh',
        signal: controller.signal,
        respondWith(v) {
          if (handled) throw new Error('同一刷新只能响应一次');
          handled = true;
          response = v;
        }
      };
      try {
        if (options.onAction) {
          handled = true;
          response = options.onAction('refresh', { root, signal: controller.signal });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!handled) {
          pending = null;
          content.style.transform = '';
          return false;
        }
        root.setAttribute('aria-busy', 'true');
        root.scrollTop = 0;
        content.style.transform = 'translateY(54px)';
        status.hidden = true;
        status.textContent = '';
        const result = await response;
        if (!ctx.alive || controller.signal.aborted) return false;
        pending = null;
        root.setAttribute('aria-busy', 'false');
        content.style.transform = '';
        root.dispatchEvent(
          new CustomEvent('pds:refresh', { bubbles: true, detail: { result, ok: result !== false } })
        );
        return result !== false;
      } catch (error) {
        if (!ctx.alive || controller.signal.aborted) return false;
        pending = null;
        root.setAttribute('aria-busy', 'false');
        content.style.transform = '';
        status.textContent = error?.message || PersonalDesign.message(root, 'refresh-error', '刷新未完成，请重试。');
        status.hidden = false;
        return false;
      }
    }
    function begin(y, id, node) {
      if (pending || drag || disabled() || root.scrollTop > 0) return;
      drag = { y, id, node, travel: 0 };
    }
    function move(y) {
      if (!drag) return;
      const dy = y - drag.y;
      if (dy < 0) {
        cancel();
        return;
      }
      drag.travel = Math.min(90, dy);
      if (dy > 3) {
        root.dataset.pulling = '';
        content.style.transform = `translateY(${drag.travel * 0.6}px)`;
      }
    }
    function finish() {
      if (!drag) return;
      const enough = drag.travel > 60;
      cancel();
      if (enough) refresh();
    }
    ctx.on(root, 'pointerdown', e => {
      if (e.pointerType === 'touch' || e.button !== 0 || e.target.closest('button,input,a,select,textarea'))
        return;
      begin(e.clientY, e.pointerId, root);
      if (drag && e.isTrusted) root.setPointerCapture(e.pointerId);
    });
    ctx.on(root, 'pointermove', e => {
      if (drag?.id === e.pointerId) {
        move(e.clientY);
        if (drag?.travel > 3) e.preventDefault();
      }
    });
    ctx.on(root, 'pointerup', e => {
      if (drag?.id === e.pointerId) finish();
    });
    for (const type of ['pointercancel', 'lostpointercapture'])
      ctx.on(root, type, e => {
        if (drag?.id === e.pointerId) cancel();
      });
    ctx.on(
      root,
      'touchstart',
      e => {
        if (e.touches.length === 1 && !e.target.closest('button,input,a,select,textarea'))
          begin(e.touches[0].clientY, 'touch', null);
      },
      { passive: true }
    );
    ctx.on(
      root,
      'touchmove',
      e => {
        if (drag?.id !== 'touch') return;
        if (e.touches.length !== 1) {
          cancel();
          return;
        }
        move(e.touches[0].clientY);
        if (drag?.travel > 3) e.preventDefault();
      },
      { passive: false }
    );
    ctx.on(root, 'touchend', () => {
      if (drag?.id === 'touch') finish();
    });
    ctx.on(root, 'touchcancel', cancel);
    ctx.on(window, 'blur', cancel);
    ctx.on(root, 'keydown', e => {
      if (e.key === 'Escape' && drag) {
        e.preventDefault();
        e.stopPropagation();
        cancel();
      } else if (e.target === root && ['Enter', ' '].includes(e.key)) {
        e.preventDefault();
        refresh();
      }
    });
    ctx.on(root, 'scroll', () => {
      if (pending && root.scrollTop) root.scrollTop = 0;
      else if (drag && root.scrollTop > 0) cancel();
    });
    ctx.cleanup(() => {
      pending?.abort();
      pending = null;
      cancel();
      root.setAttribute('aria-busy', 'false');
      content.style.transform = '';
    });
    return { refresh, cancel, getBusy: () => Boolean(pending) };
  });
})();
