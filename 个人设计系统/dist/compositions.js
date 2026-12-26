import { PersonalDesign } from "./runtime.js";
(() => {
  PersonalDesign.register('hairline-grid', '[data-pds-sequence="hairline-grid"]', (root, ctx) => {
    const surface = root.querySelector('.d-swiss'),
      blocks = surface.querySelector('.blocks'),
      layer = surface.querySelector('[data-grid-lines]'),
      toggle = root.querySelector('[data-grid-toggle]');
    let shown = root.dataset.lines === 'true',
      frame;
    function measure() {
      if (!ctx.alive) return false;
      const sr = surface.getBoundingClientRect(),
        rects = [...blocks.children].map(e => e.getBoundingClientRect()).filter(r => r.width && r.height),
        cols = [],
        rows = [];
      for (const rect of rects) {
        if (!cols.some(c => Math.abs(c.left - rect.left) < 1)) cols.push(rect);
        if (!rows.some(c => Math.abs(c.top - rect.top) < 1)) rows.push(rect);
      }
      cols.sort((a, b) => a.left - b.left);
      rows.sort((a, b) => a.top - b.top);
      const lines = [];
      for (let i = 1; i < cols.length; i++)
        lines.push(['gv', (cols[i - 1].right + cols[i].left) / 2 - sr.left - surface.clientLeft - 0.5]);
      for (let i = 1; i < rows.length; i++)
        lines.push(['gh', (rows[i - 1].bottom + rows[i].top) / 2 - sr.top - surface.clientTop - 0.5]);
      while (layer.children.length > lines.length) layer.lastChild.remove();
      lines.forEach(([kind, pos], i) => {
        let line = layer.children[i];
        if (!line) {
          line = document.createElement('div');
          layer.append(line);
        }
        line.className = 'gline ' + kind;
        line.style.cssText = (kind === 'gv' ? 'left:' : 'top:') + pos + 'px';
      });
      return true;
    }
    function schedule() {
      ctx.cancelFrame(frame);
      frame = ctx.frame(measure);
    }
    function setVisible(value) {
      if (!ctx.alive || typeof value !== 'boolean') return false;
      shown = value;
      root.dataset.lines = String(shown);
      surface.classList.toggle('on', shown);
      if (toggle) {
        toggle.textContent = shown
          ? PersonalDesign.message(root, 'grid-hide', '隐藏网格线')
          : PersonalDesign.message(root, 'grid-show', '显示网格线');
        toggle.setAttribute('aria-expanded', String(shown));
      }
      schedule();
      return true;
    }
    if (toggle) ctx.on(toggle, 'click', () => setVisible(!shown));
    ctx.observe(new ResizeObserver(schedule), blocks);
    ctx.observe(new MutationObserver(schedule), blocks, {
      childList: true,
      subtree: true,
      characterData: true
    });
    ctx.on(window, 'resize', schedule);
    ctx.on(blocks, 'load', schedule, true);
    document.fonts?.ready.then(() => {
      if (ctx.alive) schedule();
    });
    ctx.cleanup(() => {
      ctx.cancelFrame(frame);
      layer.replaceChildren();
    });
    setVisible(shown);
    return { measure, setVisible, getVisible: () => shown };
  });
})();
