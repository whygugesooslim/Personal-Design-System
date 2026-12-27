mount(document);
const view = document.querySelector('.pds-progress-viewport');
const bar = document.querySelector('[role=progressbar]');
const links = [...document.querySelectorAll('nav a')];

function showPosition() {
  const percent = bar.getAttribute('aria-valuenow');
  document.querySelector('#percent').textContent = percent + '%';
  const top = view.getBoundingClientRect().top + 32;
  const current = view.scrollTop > 0 && view.scrollTop + view.clientHeight >= view.scrollHeight - 1 ? links.at(-1)
    : links.findLast(link => document.querySelector(link.hash).getBoundingClientRect().top <= top) || links[0];
  for (const link of links) {
    if (link === current) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}
new MutationObserver(showPosition).observe(bar, {attributes:true, attributeFilter:['aria-valuenow']});
showPosition();

const dialog = document.querySelector('#rename');
const trigger = dialog.querySelector('[data-overlay-trigger]');
const input = dialog.querySelector('#person');
function setName(value) {
  trigger.textContent = value;
  trigger.setAttribute('aria-label', '校正人名，当前为' + value);
}
setName(input.value);
dialog.addEventListener('pds:overlay', event => {
  if (event.detail.open) {
    input.value = trigger.textContent;
    input.select();
  }
});
async function saveName() {
  const value = input.value.trim();
  if (!value) {
    input.focus();
    throw new Error('请输入姓名，或取消本次修改。');
  }
  setName(value);
  document.querySelector('nav small').textContent = '已校';
  document.querySelector('#note').textContent = '校样已更新，点姓名可继续修改。';
}
dialog.addEventListener('pds:action', event => event.detail.respondWith(saveName()));
input.addEventListener('keydown', event => {
  if (event.key !== 'Enter' || event.isComposing) return;
  // Focus returns to the trigger before the browser dispatches Enter's default click.
  event.preventDefault();
  dialog.querySelector('[data-overlay-action]').click();
});
