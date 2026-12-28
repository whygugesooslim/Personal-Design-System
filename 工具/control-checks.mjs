export async function controlChecks() {
  const { test } = window.materialChecks;
  const focused = el => document.activeElement === el;
  const enter = (input, value) => {
    input.value = value;
    input.dispatchEvent(new Event('input', {bubbles:true}));
  };
  const settle = el => el.getAnimations().forEach(a => a.finish());
  const matrix = el => {
    settle(el);
    return new DOMMatrixReadOnly(getComputedStyle(el).transform);
  };
  const selected = (root, button) =>
    root.querySelector('[data-demo-status]').textContent.includes(button.textContent.trim());

  await test([1,3], async ({root,id,check,until}) => {
    const trigger = root.querySelector('[data-overlay-trigger]'), panel = root.querySelector('[role=dialog]');
    const layer = root.querySelector('[data-overlay-layer]'), bg = root.querySelector('[data-overlay-background]');
    trigger.click();
    check(!layer.hidden && bg.inert && panel.contains(document.activeElement), '打开后焦点进入浮层，局部背景停用');
    if (id === 3) check(matrix(bg).a < 1, '底部浮层打开时背景缩小');
    root.querySelector(id === 1 ? '[data-overlay-dismiss=complete]' : '[data-overlay-dismiss=backdrop]').click();
    check(panel.inert && !bg.inert && focused(trigger), '退出立即恢复入口和背景');
    await until(() => layer.hidden, '收起浮层');
  });
  await test(4, ({root,check,key}) => {
    const [first,second] = root.querySelectorAll('[data-disclosure-trigger]');
    const [a,b] = root.querySelectorAll('.pds-reveal-body');
    second.click();
    settle(a);
    settle(b);
    check(a.inert && !a.offsetHeight && !b.inert && b.offsetHeight && second.ariaExpanded === 'true', '展开第二项时折叠第一项');
    check(matrix(first.querySelector('svg')).a > 0 && matrix(second.querySelector('svg')).a < 0, '箭头跟随开合方向');
    key(second,'Escape');
    check(b.inert && second.ariaExpanded === 'false', 'Esc 收起当前项');
    first.click();
  });
  await test(5, ({root,check,key}) => {
    const trigger = root.querySelector('[data-anchor-trigger]'), panel = root.querySelector('[role=dialog]');
    trigger.click();
    check(panel.contains(document.activeElement) && !panel.inert, '打开气泡卡片时焦点进入内容');
    key(document.activeElement,'Escape');
    check(panel.inert && focused(trigger), '退出气泡卡片后回焦');
    trigger.click();
    root.querySelector('.stage').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
    check(panel.inert && trigger.ariaExpanded === 'false', '点击卡片外部关闭');
  });
  await test(6, async ({root,check,until,key}) => {
    const trigger = root.querySelector('[data-anchor-trigger]'), tip = root.querySelector('[role=tooltip]');
    trigger.dispatchEvent(new PointerEvent('pointerenter'));
    check(tip.hidden, '悬停提示应延迟出现');
    await until(() => !tip.hidden, '悬停显示提示');
    trigger.dispatchEvent(new PointerEvent('pointerleave'));
    check(tip.inert, '指针离开后收起');
    trigger.focus();
    check(!tip.inert && trigger.getAttribute('aria-describedby') === tip.id, '键盘聚焦即可读到提示');
    key(trigger,'Escape');
    check(tip.inert && focused(trigger), '关闭提示保留入口焦点');
  });
  await test(7, async ({root,check,key,until}) => {
    const trigger = root.querySelector('[data-overlay-trigger]'), input = root.querySelector('[role=combobox]');
    trigger.click();
    enter(input,'不存在的命令');
    check(focused(input) && !root.querySelector('[data-command-empty]').hidden &&
      !input.hasAttribute('aria-activedescendant'), '无匹配命令时清空活动项');
    root.querySelector('[data-search-clear]').click();
    key(input,'ArrowDown');
    const next = root.querySelectorAll('[data-command]')[1];
    check(focused(input) && input.getAttribute('aria-activedescendant') === next.id, '清空后方向键切换命令');
    key(input,'Enter');
    await until(() => focused(trigger), '执行命令后回焦');
    check(selected(root,next), '执行当前命令');
  });
  await test(8, async ({root,api,check,key,until}) => {
    const trigger = root.querySelector('[data-anchor-trigger]');
    const [first,skip,target] = root.querySelectorAll('[role=menuitem]');
    skip.disabled = true;
    try {
      trigger.click();
      check(focused(first), '菜单打开时聚焦首项');
      key(first,'ArrowDown');
      check(focused(target), '方向键跳过禁用操作');
      key(target,'Enter');
      await until(() => focused(trigger), '键盘确认后回到菜单入口');
      check(trigger.ariaExpanded === 'false' && selected(root,target), '执行选定操作并收起菜单');
    } finally {
      skip.disabled = false;
    }
    // 多选和多行列表保留原生交互，单选移动高亮后按 Tab 不提交候选值。
    const form = document.createElement('form');
    form.innerHTML = ['','multiple','size="2"'].map((mode,i) =>
      '<span class="pds-select-wrap"><select class="pds-select" name="s'+i+'" '+mode+'>' +
      '<option value="a" selected>甲</option><option value="b">乙</option></select></span>').join('');
    root.append(form);
    try {
      api.mount(form);
      const [single,multi,list] = form.querySelectorAll('select');
      single.focus();
      key(single,'ArrowDown');
      check(single.ariaExpanded === 'true' && form.querySelector('[data-active]')?.textContent === '乙', '移动单选高亮');
      check(key(single,'Tab'), '关闭单选列表时保留 Tab 原生导航');
      multi.options[1].selected = true;
      list.value = 'b';
      const data = new FormData(form);
      check(single.ariaExpanded === 'false' && data.get('s0') === 'a' && data.getAll('s1').join() === 'a,b' &&
        data.get('s2') === 'b' && form.querySelectorAll('[data-anchor-panel]').length === 1, 'Tab 保留原值，多选和多行列表原生提交');
    } finally {
      api.destroy(form);
      form.remove();
    }
  });
  await test(18, async ({root,check,until,key,frame}) => {
    const [first,next] = root.querySelectorAll('[role=tab]'), line = root.querySelector('[data-indicator]');
    first.focus();
    key(first,'End');
    await frame();
    key(document.activeElement,'ArrowLeft');
    await until(() => !root.querySelectorAll('[role=tabpanel]')[1].hidden, '反向切换标签内容');
    settle(line);
    const rect = line.getBoundingClientRect(), x = rect.left + rect.width/2, box = next.getBoundingClientRect();
    check(focused(next) && next.ariaSelected === 'true' && rect.width && x > box.left && x < box.right &&
      root.querySelectorAll('[data-indicator]').length === 1, '反向切换时焦点、正文和同一条指示线跟随标签');
    key(next,'Home');
  });
  await test(21, async ({root,check,until,key}) => {
    const trigger = root.querySelector('[data-fab-trigger]'), actions = root.querySelector('[data-fab-actions]');
    const last = [...actions.querySelectorAll('button')].at(-1);
    trigger.click();
    key(trigger,'ArrowUp');
    check(!actions.inert && focused(last), '展开后向上选中末项');
    last.click();
    await until(() => actions.inert, '执行后停用收起中的快捷操作');
    check(focused(trigger) && selected(root,last), '快捷操作执行并回焦');
  });
  await test([52,53], ({root,id,check}) => {
    const label = root.querySelector('label'), input = label.querySelector('input');
    const mark = label.querySelector(id === 52 ? '.pds-switch-track i' : '.pds-checkmark path');
    const form = document.createElement('form');
    form.id = 'control-test-' + id;
    root.append(form);
    input.setAttribute('form',form.id);
    const matches = checked => {
      if (id === 53) settle(mark);
      const on = id === 52 ? matrix(mark).e > 0 : parseFloat(getComputedStyle(mark).strokeDashoffset) === 0;
      return on === checked && input.checked === checked && new FormData(form).get(input.name) === (checked ? input.value : null);
    };
    try {
      label.click();
      check(matches(!input.defaultChecked), '点击后图形和原生表单值同步');
      form.reset();
      check(matches(input.defaultChecked), '重置后恢复图形和默认值');
      input.disabled = true;
      label.click();
      check(input.checked === input.defaultChecked && !new FormData(form).has(input.name), '禁用时不可更改且不提交');
    } finally {
      input.disabled = false;
      input.removeAttribute('form');
      form.remove();
    }
  });
  await test(58, async ({root,api,check,until}) => {
    const field = root.querySelector('[data-pds-feedback]'), input = field.querySelector('input');
    const error = field.querySelector('[data-field-error]');
    field.querySelector('[data-field-submit]').click();
    await until(() => input.ariaInvalid === 'true', '提交无效邮箱');
    settle(error);
    check(error.textContent && getComputedStyle(error).opacity === '1' &&
      input.getAttribute('aria-describedby') === error.id, '校验错误可见且关联到输入框');
    enter(input,'a@example.com');
    check(!error.textContent && !input.hasAttribute('aria-invalid') && await api.get(field,'validation-field').validate(),
      '更正后清除错误并通过校验');
    input.form.reset();
  });
  await test(63, async ({root,api,check,frame}) => {
    const field = root.querySelector('[data-pds-feedback]'), stepper = api.get(field,'stepper');
    const next = field.querySelector('[data-step-next]'), value = field.querySelector('[data-step-value]');
    const steps = field.querySelectorAll('.st');
    const at = i => steps[i].ariaCurrent === 'step' && value.value === steps[i].dataset.value;
    field.addEventListener('pds:action',e => e.detail.respondWith(false),{once:true});
    const blocked = stepper.next();
    check(next.disabled && !(await blocked) && !next.disabled && at(0), '前置校验未通过时保留原步骤并允许重试');
    let retry;
    field.addEventListener('pds:action',e => {
      e.detail.respondWith(new Promise(() => {}));
      e.detail.signal.addEventListener('abort',() => { retry = stepper.next(); },{once:true});
      stepper.cancel();
    },{once:true});
    check(await Promise.race([stepper.next(),frame()]) === false && await retry && !field.hasAttribute('aria-busy') && at(1),
      '同步取消后仍在等待，或立即重试未能前进');
    check(await stepper.previous() && at(0) && !(await stepper.previous()),
      '前进和返回同步表单值，到达首项后停止');
  });
  await test(64, async ({root,check,key,until}) => {
    const input = root.querySelector('[role=combobox]'), list = root.querySelector('[role=listbox]');
    const field = root.querySelector('[data-auto-value]');
    input.focus();
    input.dispatchEvent(new CompositionEvent('compositionstart'));
    let query;
    root.addEventListener('pds:action',e => {
      query = e.detail.query;
      e.detail.respondWith(['系统','词条','规范'].map((name,i) => ({label:'设计'+name,value:String(i),disabled:i === 1})));
    },{once:true});
    enter(input,'设计');
    check(!query && list.hidden, '输入法组词期间暂缓查询');
    input.dispatchEvent(new CompositionEvent('compositionend'));
    await until(() => !list.hidden, '组词结束后显示候选');
    key(input,'ArrowDown');
    key(input,'Enter');
    check(query === '设计' && input.value === '设计规范' && field.value === '2' && focused(input) && list.hidden,
      '跳过禁用候选，显示名称并保存业务值');
    enter(input,input.defaultValue);
    input.blur();
    check(!field.value, '重新输入后清除旧选择');
  });
  await test(65, ({root,api,check}) => {
    const input = root.querySelector('input'), label = root.querySelector('label');
    const field = api.get(root.querySelector('[data-pds-feedback]'),'floating-field');
    const raised = () => matrix(label).f < 0;
    input.focus();
    check(label.control === input && raised(), '标签关联输入框，聚焦后上浮');
    field.setValue('a@example.com');
    input.blur();
    check(raised() && input.value === 'a@example.com', '有值失焦仍保持上浮');
    field.setValue('');
    check(!raised(), '清空且失焦后标签落回');
  });
  await test(66, ({root,api,check}) => {
    const level = api.get(root.querySelector('[data-pds-feedback]'),'password-strength');
    const meter = root.querySelector('[role=meter]'), label = meter.querySelector('.plabel b');
    const initial = level.getLevel(), before = label.textContent;
    meter.querySelector('[data-strength-next]').click();
    const bars = [...meter.querySelectorAll('.bars i')];
    bars.forEach(settle);
    const lit = bars.filter(b => getComputedStyle(b).backgroundColor === getComputedStyle(label).color);
    check(label.textContent !== before && lit.length === initial%4+1 && meter.getAttribute('aria-valuenow') === String(lit.length) &&
      meter.getAttribute('aria-valuetext') === label.textContent, '等级、点亮段数和可读文案同步');
    level.setLevel(initial,meter.closest('[data-description]').dataset.description);
  });
}
