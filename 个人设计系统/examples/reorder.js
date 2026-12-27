mount(document);
const queue = document.querySelector('#queue');
const list = PersonalDesign.get(queue, 'reorder');
const copy = document.querySelector('#copy');
const clipboard = PersonalDesign.get(copy, 'copy-button');
const undo = document.querySelector('#undo');
const ring = document.querySelector('.dial svg');
const start = document.querySelector('#start').textContent.split(':').reduce((n, v) => n * 60 + Number(v), 0);
const edits = [];
copy.querySelector('button').classList.add('pds-button--primary');

const digits = n => String(n).padStart(2, '0');
const time = seconds => [Math.floor(seconds / 3600) % 24, Math.floor(seconds / 60) % 60, seconds % 60].map(digits).join(':');
const shows = new Map([...queue.children].map(row => {
  const { seconds, tone } = row.querySelector('.duration').dataset;
  const color = 'color-mix(in srgb, var(--pds-accent) ' + tone + '%, var(--pds-paper))';
  row.style.setProperty('--tone', color);
  const arc = document.createElementNS(ring.namespaceURI, 'circle');
  for (const [key,value] of Object.entries({cx:50,cy:50,r:41,pathLength:100,fill:'none','stroke-width':5}))
    arc.setAttribute(key, value);
  arc.style.stroke = color;
  ring.append(arc);
  return [row.dataset.value, {row, arc, seconds:Number(seconds), title:row.querySelector('strong').textContent}];
}));
const total = [...shows.values()].reduce((sum, show) => sum + show.seconds, 0);
document.querySelector('#total').textContent = time(total).slice(3);
document.querySelector('#end').textContent = time(start + total);

function showOrder(order) {
  let elapsed = 0;
  const titles = order.map((id,index) => {
    const {row,arc,seconds,title} = shows.get(id);
    const at = time(start + elapsed);
    row.querySelector('.position').textContent = digits(index + 1);
    row.querySelector('.start time').textContent = at;
    row.setAttribute('aria-label', '第' + (index + 1) + '位，' + title + '，' + at + '起播，时长' + time(seconds).slice(3));
    arc.setAttribute('stroke-dasharray', (100 * seconds / total - 0.6) + ' 100');
    arc.setAttribute('stroke-dashoffset', -100 * elapsed / total);
    elapsed += seconds;
    return title;
  });
  const text = titles.join('、');
  document.querySelector('#preview').textContent = text;
  clipboard.setText(text);
  undo.disabled = !edits.length;
}

queue.addEventListener('pds:reorder', event => {
  const {previous,order,reason,value} = event.detail;
  if (reason !== 'undo') edits.push({previous,value});
  showOrder(order);
  const prefix = reason === 'undo' ? '已撤销，' : '';
  document.querySelector('#feedback').textContent = prefix + '《' + shows.get(value).title + '》已移至第 ' + (order.indexOf(value) + 1) + ' 位。';
});
undo.addEventListener('click', () => {
  const last = edits.pop();
  if (last) list.setOrder(last.previous, 'undo', last.value);
});
showOrder(list.getOrder());
