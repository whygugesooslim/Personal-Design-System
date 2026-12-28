// Vite example with button, field, 08 and 02 from the project's ESM entry.
// In the entry module call renderWorkbench(container, { loadTeams, onAssign }).
import React, { StrictMode, useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { PersonalDesign, project } from './design/index.js';
import './design/index.css';
import icons from './design/icons.svg?url';

function Icon({ name }) {
  const classes = name === 'chevron' ? 'pds-icon pds-select-chevron' : 'pds-icon';
  return <svg className={classes} aria-hidden="true" viewBox="0 0 24 24"><use href={icons + '#' + name} /></svg>;
}

// Each wrapper owns exactly one instance. Nested controls retain their own lifetimes.
function useControl(kind, onAction) {
  const root = useRef(null), controller = useRef(null), action = useRef(onAction);
  useLayoutEffect(() => { action.current = onAction; }, [onAction]);
  useLayoutEffect(() => {
    const node = root.current;
    if (PersonalDesign.get(node, kind)) throw new Error('请移除外层对同一控件的重复挂载');
    const instance = PersonalDesign.create(kind, node, {
      onAction: (name, context) => action.current?.(name, context)
    });
    controller.current = instance;
    return () => {
      controller.current = null;
      instance.destroy();
    };
  }, [kind]);
  return [root, controller];
}

export function PdsSelect({ name, label, options, value, onChange, disabled = false }) {
  const [root, controller] = useControl('anchored');
  useLayoutEffect(() => {
    controller.current.refresh();
  }, [options, value, disabled, label]);
  return <span className="pds-select-wrap" ref={root}>
    <select className="pds-select" name={name} aria-label={label} value={value}
            disabled={disabled || !options.length} onChange={event => onChange(event.target.value)}>
      {options.map(item =>
        <option key={item.value} value={item.value} disabled={item.disabled}>{item.label}</option>)}
    </select>
    <Icon name="chevron" />
    <span data-pds-select-panel="" hidden />
  </span>;
}

export function PdsDialog({ title, trigger, children, onConfirm, background }) {
  const [root] = useControl('overlay', (_, { signal }) => onConfirm(signal));
  return <div ref={root} className="pds-overlay" data-pds-overlay="dialog" data-overlay-local="">
    <div className="pds-overlay-viewport">
      <div className="pds-overlay-background" data-overlay-background="">{background}</div>
      <div className="pds-overlay-layer" data-overlay-layer="" hidden aria-hidden="true">
        <div className="pds-overlay-scrim" data-overlay-dismiss="backdrop" aria-hidden="true" />
        <section className="pds-overlay-panel pds-overlay-surface" role="dialog" aria-modal="false" tabIndex={-1}>
          <h3>{title}</h3>
          <div className="pds-overlay-content">{children}</div>
          <p className="pds-overlay-status" data-overlay-status="" role="alert" hidden />
          <div className="pds-overlay-actions">
            <button type="button" className="pds-button" data-overlay-dismiss="cancel">取消</button>
            <button type="button" className="pds-button pds-button--primary" data-overlay-action="confirm">确认</button>
          </div>
        </section>
      </div>
    </div>
    <button type="button" className="pds-button" data-overlay-trigger="" aria-haspopup="dialog">{trigger}</button>
  </div>;
}

const initial = [{ value: 'a', label: '一组' }, { value: 'b', label: '二组' }];

function Workbench({ loadTeams, onTeamChange, onAssign, readOnly }) {
  const [search] = useControl('search');
  const [query, setQuery] = useState('维修');
  const [team, setTeam] = useState(initial[0].value);
  const [teams, setTeams] = useState(initial);
  const [note, setNote] = useState('');
  const [error, setError] = useState('');
  const request = useRef(null);
  useLayoutEffect(() => () => request.current?.abort(), []);

  async function reload() {
    request.current?.abort();
    const controller = request.current = new AbortController();
    setError('');
    try {
      const next = await loadTeams(controller.signal);
      if (controller.signal.aborted) return;
      setTeams(next);
      setTeam(next.find(item => !item.disabled)?.value ?? '');
    } catch (reason) {
      if (!controller.signal.aborted) setError(reason.message || '班组更新失败，请重试');
    }
  }

  function reset(event) {
    event.preventDefault();
    request.current?.abort();
    setTeam(teams.find(item => !item.disabled)?.value ?? '');
    setQuery('维修');
    setNote('');
    setError('');
  }

  return <section className="pds" data-pds-project={project.id}>
    <form onReset={reset} onSubmit={event => event.preventDefault()}>
      <div className="pds-field pds-search" data-pds-search="" role="search" ref={search}>
        <Icon name="search" />
        <input type="search" aria-label="搜索" value={query} onChange={e => setQuery(e.target.value)} />
        <button type="button" className="pds-button pds-button--quiet" data-search-clear="" aria-label="清空搜索"><Icon name="close" /></button>
      </div>
      <PdsSelect name="team" label="班组" options={teams} value={team} disabled={readOnly}
                 onChange={value => { setTeam(value); onTeamChange?.(value); }} />
      <button type="button" className="pds-button" data-reload="" onClick={reload}>更新班组</button>
      <button type="reset" className="pds-button">重置</button>
      <output>{query}·{team}</output>
      {error && <p role="alert">{error}</p>}
    </form>
    {team && !readOnly && <PdsDialog title="确认分派" trigger="分派工单"
        background={<p>接收班组 · {teams.find(item => item.value === team)?.label}</p>}
        onConfirm={signal => onAssign({ team, note }, signal)}>
      <label>分派备注<input className="pds-input" value={note} onChange={e => setNote(e.target.value)} /></label>
    </PdsDialog>}
  </section>;
}

function App(props) {
  const [active, setActive] = useState(true);
  return <>
    <button type="button" data-route="" onClick={() => setActive(!active)}>{active ? '退出工作台' : '打开工作台'}</button>
    {active && <Workbench {...props} />}
  </>;
}

export function renderWorkbench(container, props) {
  const root = createRoot(container);
  const render = next => root.render(<StrictMode><App {...next} /></StrictMode>);
  render(props);
  return { update: render, destroy: () => root.unmount() };
}
