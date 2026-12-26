import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register(
    'material-reveals',
    '[data-pds-material="clip-reveal"],[data-pds-material="flip"],[data-pds-material="hover-zoom"]',
    (root, ctx) => {
      const kind = root.dataset.pdsMaterial,
        target = root.querySelector('[data-material-target]'),
        area = root.querySelector(kind === 'flip' ? '.d-flip' : kind === 'clip-reveal' ? '.w' : '.ph'),
        faces = [...root.querySelectorAll('[data-material-face]')];
      let pinned = root.dataset.active === 'true',
        hover = false,
        focused = false,
        active = pinned,
        restoringFocus = false;
      function paint() {
        if (!ctx.alive) return false;
        active = pinned || hover || focused;
        target.classList.toggle('is-active', active);
        target.setAttribute('aria-expanded', String(active));
        root.dataset.active = String(active);
        faces.forEach(face => {
          const visible = (face.dataset.materialFace === 'after') === active;
          if (!visible && face.contains(document.activeElement)) {
            restoringFocus = true;
            target.focus({ preventScroll: true });
            restoringFocus = false;
          }
          face.inert = !visible;
          face.setAttribute('aria-hidden', String(!visible));
        });
        root.dispatchEvent(new CustomEvent('pds:material', { bubbles: true, detail: { kind, active } }));
        return true;
      }
      function setActive(value) {
        if (!ctx.alive) return false;
        pinned = Boolean(value);
        hover = false;
        focused = false;
        return paint();
      }
      ctx.on(area, 'pointerenter', e => {
        if (e.pointerType !== 'touch') {
          hover = true;
          paint();
        }
      });
      ctx.on(area, 'pointerleave', () => {
        hover = false;
        paint();
      });
      ctx.on(area, 'pointercancel', () => {
        hover = false;
        paint();
      });
      ctx.on(target, 'focus', () => {
        if (!restoringFocus) {
          focused = true;
          paint();
        }
      });
      ctx.on(target, 'blur', () => {
        focused = false;
        paint();
      });
      function activate(e) {
        if (e.target !== target && e.target.closest('a,button,input,select,textarea')) return;
        pinned = !pinned;
        focused = false;
        hover = false;
        paint();
      }
      ctx.on(target, 'click', activate);
      ctx.on(target, 'keydown', e => {
        if (e.key === 'Escape') {
          e.preventDefault();
          e.stopPropagation();
          pinned = false;
          focused = false;
          hover = false;
          paint();
        } else if (e.target === target && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          activate(e);
        }
      });
      ctx.on(window, 'blur', () => {
        hover = false;
        focused = false;
        paint();
      });
      ctx.cleanup(() => {
        hover = false;
        focused = false;
        target.classList.toggle('is-active', pinned);
        target.setAttribute('aria-expanded', String(pinned));
        faces.forEach(face => {
          const visible = (face.dataset.materialFace === 'after') === pinned;
          face.inert = !visible;
          face.setAttribute('aria-hidden', String(!visible));
        });
      });
      paint();
      return { setActive, getActive: () => active };
    }
  );
})();
