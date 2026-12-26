import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('shared-object', '[data-pds-sequence="shared-object"]', (root, ctx) => {
    const surface = root.querySelector('.d-share'),
      thumb = surface.querySelector('[data-share]'),
      detail = surface.querySelector('.detail'),
      close = surface.querySelector('.close-shared');
    let opened = root.dataset.open === 'true';
    // Cloned templates must not retain another instance's accessible relationship.
    thumb.setAttribute('aria-controls', PersonalDesign.uniqueId(detail, 'pds-shared-detail'));
    function paint() {
      root.dataset.open = String(opened);
      surface.classList.toggle('open', opened);
      thumb.setAttribute('aria-expanded', String(opened));
      detail.setAttribute('aria-hidden', String(!opened));
      detail.inert = !opened;
      close.inert = !opened;
    }
    function setOpen(next, { focus = true } = {}) {
      if (!ctx.alive || typeof next !== 'boolean') return false;
      const hadFocus = surface.contains(document.activeElement);
      opened = next;
      paint();
      if (focus) {
        if (opened) close.focus({ preventScroll: true });
        else if (hadFocus) thumb.focus({ preventScroll: true });
      }
      root.dispatchEvent(new CustomEvent('pds:shared', { bubbles: true, detail: { open: opened } }));
      return true;
    }
    ctx.on(thumb, 'click', () => setOpen(!opened));
    ctx.on(close, 'click', () => setOpen(false));
    ctx.on(surface, 'click', e => {
      if (e.target === surface && opened) setOpen(false);
    });
    ctx.on(root, 'keydown', e => {
      if (e.key === 'Escape' && opened) {
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
      }
    });
    ctx.cleanup(() => {
      opened = false;
      paint();
    });
    paint();
    return {
      setOpen,
      open: () => setOpen(true),
      close: () => setOpen(false),
      toggle: () => setOpen(!opened),
      getOpen: () => opened
    };
  });
})();
