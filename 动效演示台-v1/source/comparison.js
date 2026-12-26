// Load each real page on first selection. Keep its state when the viewport changes.
import { mount } from '../../个人设计系统/design/index.js';
import { mountPreview } from '../../个人设计系统/dist/foundation-preview.js';
mountPreview(mount);

const main = document.querySelector('.sample-main');
const sizes = { compact: [960, 900], desktop: [1512, 982], wide: [2560, 1440], ultrawide: [3440, 1440] };
let mode = 'desktop',
  current;
function fit() {
  if (!current) return;
  const stage = current.querySelector('.sample-stage'),
    frame = stage.querySelector('iframe');
  const [width, height] = sizes[mode];
  const scale = Math.min(stage.clientWidth / width, stage.clientHeight / height);
  frame.style.width = width + 'px';
  frame.style.height = height + 'px';
  frame.style.transform = 'scale(' + scale + ')';
  frame.parentElement.style.width = width * scale + 'px';
  frame.parentElement.style.height = height * scale + 'px';
  current.querySelector('.sample-size').textContent =
    width + ' × ' + height + '　·　' + Math.round(scale * 100) + '%';
}

// Show the library's theme in the preview, without overwriting a standalone project's preference.
function matchTheme(frame) {
  const doc = frame.contentDocument,
    theme = document.body.dataset.pdsTheme;
  const page = doc?.querySelector('.pds[data-pds-project]');
  if (!theme || !page || page.dataset.pdsTheme === theme) return;
  page.dataset.pdsTheme = theme;
  page.dispatchEvent(new frame.contentWindow.CustomEvent('pds:theme', { detail: { value: theme } }));
}

function openSample(view) {
  const changed = current !== view;
  current = view;
  for (const group of document.querySelectorAll('[data-sample-uses]')) {
    group.hidden = group.dataset.sampleUses !== view.id;
    if (group.hidden) continue;
    const options = [...group.querySelectorAll('a')];
    const choice = options.find(row => row.hash === location.hash) || options[0];
    for (const link of options) {
      if (link === choice) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    for (const note of view.querySelectorAll('.sample-instruction'))
      note.hidden = '#' + note.id !== choice.hash;
    const rail = group.closest('.studio-index');
    if (changed) rail.scrollTop = 0;
    if (location.hash === choice.hash) choice.scrollIntoView({ block: 'nearest' });
  }
  PersonalDesign.get(view.querySelector('[data-pds-selection]'), 'selection').select(mode, false, false);
  fit();
  const frame = view.querySelector('iframe');
  if (frame.hasAttribute('src')) return;
  frame.addEventListener(
    'load',
    () => {
      matchTheme(frame);
      // Cross-page navigation in the catalog must never nest another gallery.
      frame.contentDocument?.addEventListener(
        'click',
        event => {
          const link = event.target.closest('a[href]');
          if (!link || link.target || link.getAttribute('href').startsWith('#')) return;
          link.target = '_top';
        },
        true
      );
    },
    { once: true }
  );
  frame.src = frame.dataset.src;
}
main.addEventListener('studio:view', event => openSample(event.detail.view));
main.addEventListener('pds:select', event => {
  if (event.detail.value in sizes) {
    mode = event.detail.value;
    fit();
  }
});
document.body.addEventListener('pds:theme', () =>
  document.querySelectorAll('.sample-browser iframe[src]').forEach(matchTheme)
);
openSample(main.querySelector('.studio-sample:not([hidden])'));
const sizing = new ResizeObserver(fit);
for (const stage of main.querySelectorAll('.sample-stage')) sizing.observe(stage);
