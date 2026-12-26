// In a Vite host, generate design/ and dialog.html once with the library CLI.
import React, { StrictMode, useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { PersonalDesign, project, mount, destroy } from './design/index.js';
import './design/index.css';
import dialog from './dialog.html?raw';
import icons from './design/icons.svg?url';

function Icon({ name }) {
  const classes = name === 'chevron' ? 'pds-icon pds-select-chevron' : 'pds-icon';
  return <svg className={classes} aria-hidden="true" viewBox="0 0 24 24"><use href={icons + '#' + name} /></svg>;
}

function Workbench() {
  const root = useRef(null), slot = useRef(null), menu = useRef(null);
  const [query, setQuery] = useState('维修');
  const [team, setTeam] = useState('一组');
  const [teams, setTeams] = useState(['一组', '二组']);
  useLayoutEffect(() => {
    const node = root.current, panel = slot.current;
    panel.innerHTML = dialog; // A fixed template from render, never a user value.
    mount(node);
    return () => {
      destroy(node);
      panel.replaceChildren();
    };
  }, []);
  useLayoutEffect(() => {
    PersonalDesign.get(menu.current, 'anchored').refresh();
  }, [team, teams]);

  return <section ref={root} className="pds" data-pds-project={project.id}>
    <div className="pds-field pds-search" data-pds-search="" role="search">
      <Icon name="search" />
      <input type="search" aria-label="搜索" value={query} onChange={e => setQuery(e.target.value)} />
      <button type="button" className="pds-button pds-button--quiet" data-search-clear="" aria-label="清空搜索"><Icon name="close" /></button>
    </div>
    <span className="pds-select-wrap" ref={menu}>
      <select className="pds-select" aria-label="班组" value={team} onChange={e => setTeam(e.target.value)}>
        {teams.map(name => <option key={name}>{name}</option>)}
      </select>
      <Icon name="chevron" />
      <span data-pds-select-panel="" hidden />
    </span>
    <button type="button" className="pds-button" id="replace" onClick={() => {
      setTeams(['三组', '四组']);
      setTeam('四组');
    }}>更新班组</button>
    <output>{query}·{team}</output>
    <div ref={slot} />
  </section>;
}

function App() {
  const [active, setActive] = useState(true);
  return <>
    <button id="route" onClick={() => setActive(!active)}>{active ? '退出工作台' : '打开工作台'}</button>
    {active && <Workbench />}
  </>;
}

createRoot(document.getElementById('app')).render(<StrictMode><App /></StrictMode>);
