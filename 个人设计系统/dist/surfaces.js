import { PersonalDesign } from "./runtime.js";
(() => {
  const kinds = [
    'elevation',
    'inner-highlight',
    'ambient-shadow',
    'glass',
    'grain',
    'aurora',
    'gradient-border',
    'neumorphic',
    'gradient-text',
    'shine'
  ];
  PersonalDesign.register(
    'material-surfaces',
    kinds.map(k => '[data-pds-material="' + k + '"]').join(','),
    (root, ctx) => {
      const kind = root.dataset.pdsMaterial,
        view = root.querySelector('.pds-material'),
        button = root.querySelector('[data-material-toggle]'),
        target = root.querySelector('[data-material-target]');
      const mapping = {
        'inner-highlight': ['.d-in', 'lit'],
        'ambient-shadow': ['.d-sh', 'layered'],
        glass: ['.d-glass', 'off'],
        grain: ['.d-grain', 'on'],
        neumorphic: ['.pad', 'is-active']
      };
      let active = root.dataset.active === 'true',
        paused = false;
      delete view.dataset.destroyed;
      function setActive(value) {
        if (!ctx.alive || button?.disabled) return false;
        active = Boolean(value);
        root.dataset.active = String(active);
        const recipe = mapping[kind];
        if (recipe)
          root.querySelector(recipe[0]).classList.toggle(recipe[1], kind === 'glass' ? !active : active);
        if (button) {
          button.setAttribute('aria-pressed', String(active));
          if (kind === 'ambient-shadow') button.textContent = active
            ? PersonalDesign.message(root, 'shadow-single', '切换为单层阴影')
            : PersonalDesign.message(root, 'shadow-multiple', '切换为多层阴影');
          if (kind === 'glass') button.textContent = active
            ? PersonalDesign.message(root, 'blur-off', '关掉模糊')
            : PersonalDesign.message(root, 'blur-on', '打开模糊');
          if (kind === 'grain') button.textContent = active
            ? PersonalDesign.message(root, 'grain-off', '去掉噪点')
            : PersonalDesign.message(root, 'grain-on', '叠加噪点');
        }
        if (kind === 'elevation') view.dataset.raised = String(active);
        root.dispatchEvent(
          new CustomEvent('pds:material', {
            bubbles: true,
            detail: { kind, active, value: button?.dataset.value }
          })
        );
        return true;
      }
      function setPaused(value) {
        if (!ctx.alive) return false;
        paused = Boolean(value);
        view.dataset.paused = String(paused || document.hidden);
        return true;
      }
      if (button) ctx.on(button, 'click', () => setActive(!active));
      if (kind === 'elevation') {
        ctx.on(target, 'pointerenter', e => {
          if (e.pointerType !== 'touch') setActive(true);
        });
        ctx.on(target, 'pointerleave', () => setActive(false));
        ctx.on(target, 'pointercancel', () => setActive(false));
        ctx.on(target, 'focus', () => setActive(true));
        ctx.on(target, 'blur', () => setActive(false));
        ctx.on(target, 'click', () => setActive(!active));
        ctx.on(target, 'keydown', e => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            setActive(!active);
          }
        });
      }
      ctx.on(document, 'visibilitychange', () => setPaused(paused));
      ctx.cleanup(() => {
        view.dataset.destroyed = 'true';
        delete view.dataset.paused;
        delete view.dataset.raised;
      });
      return { setActive, getActive: () => active, setPaused, getPaused: () => paused };
    }
  );
})();
