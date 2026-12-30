/* Measure only the available space. Content can grow beyond the reference and scroll. */
PersonalDesign.register('fit', '[data-pds-fit]', (area, ctx) => {
  const size = area.dataset.pdsFit.trim().split(/\s+/);
  if (area.childElementCount !== 1 || size.length !== 2 ||
      !size.every(n => /^\d*\.?\d+$/.test(n) && Number.isFinite(+n) && +n > 0) ||
      !CSS.supports('zoom', '1') || !window.ResizeObserver) return;

  const [width, height] = size.map(Number);
  area.dataset.pdsFitView = 'flow';
  area.style.setProperty('--pds-fit-width', width + 'px');
  area.style.setProperty('--pds-fit-height', height + 'px');
  ctx.cleanup(() => {
    delete area.dataset.pdsFitView;
    area.style.removeProperty('--pds-fit-width');
    area.style.removeProperty('--pds-fit-height');
    area.style.removeProperty('--pds-fit-zoom');
  });
  ctx.observe(new ResizeObserver(([{ contentRect }]) => {
    const zoom = Math.min(contentRect.width / width, contentRect.height / height);
    area.dataset.pdsFitView = zoom >= 1 ? 'fit' : 'flow';
    if (zoom >= 1) area.style.setProperty('--pds-fit-zoom', zoom);
    else area.style.removeProperty('--pds-fit-zoom');
  }), area);
});
