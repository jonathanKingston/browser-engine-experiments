import {
  StrictMode, Suspense, ViewTransition, lazy, startTransition, use, useActionState,
  useDeferredValue, useEffect, useLayoutEffect, useRef, useState, version,
} from 'react';
import { createPortal, flushSync } from 'react-dom';
import { createRoot } from 'react-dom/client';
import {
  Link, Outlet, RouterProvider, createBrowserRouter, useNavigate, useParams, useSearchParams,
} from 'react-router';
import '../../shared/base.css';
import '../../shared/x-counter.js';
import { changes, fields, initial, submitted } from '../../shared/list.js';
import styles from './box.module.css';

function List() {
  const [items, setItems] = useState(initial);
  return (
    <section>
      {Object.entries(changes).map(([name, change]) =>
        <button key={name} id={name} onClick={() => setItems(change)}>{name}</button>)}
      <ul id="list">
        {items.map(({ id }) => <li key={id} data-id={id}>item {id} <input className="note" /></li>)}
      </ul>
    </section>
  );
}

function Form() {
  const [state, setState] = useState(fields);
  const [sent, setSent] = useState('');
  const set = (key, value) => setState((old) => ({ ...old, [key]: value }));
  return (
    <section>
      <form id="form" onSubmit={(e) => { e.preventDefault(); setSent(submitted(e.currentTarget)); }}
        onReset={() => setState(fields)}>
        <input id="name" name="name" value={state.name} onChange={(e) => set('name', e.target.value.toUpperCase())} />
        <input id="agree" name="agree" type="checkbox" checked={state.agree} onChange={(e) => set('agree', e.target.checked)} />
        {['red', 'blue'].map((c) => <input key={c} id={`c-${c}`} type="radio" name="color" value={c}
          checked={state.color === c} onChange={() => set('color', c)} />)}
        <select id="fruit" name="fruit" value={state.fruit} onChange={(e) => set('fruit', e.target.value)}>
          {['apple', 'pear', 'plum'].map((f) => <option key={f} value={f}>{f}</option>)}
        </select>
        <select id="multi" name="multi" multiple size="3" value={state.multi}
          onChange={(e) => set('multi', [...e.target.selectedOptions].map((o) => o.value))}>
          {['a', 'b', 'c'].map((f) => <option key={f} value={f}>{f}</option>)}
        </select>
        <textarea id="bio" name="bio" value={state.bio} onChange={(e) => set('bio', e.target.value)} />
        <input id="level" name="level" type="range" min="0" max="10" value={state.level}
          onChange={(e) => set('level', Number(e.target.value))} />
        <input id="qty" name="qty" type="number" value={state.qty} onChange={(e) => set('qty', Number(e.target.value))} />
        <input id="req" name="req" required />
        <button id="submit">Send</button><button id="reset-form" type="reset">Reset</button>
      </form>
      <pre id="form-state">{JSON.stringify(state)}</pre><pre id="submitted">{sent}</pre>
    </section>
  );
}

function ActionForm() {
  const [result, action, pending] = useActionState(async (_, data) => {
    await new Promise((resolve) => setTimeout(resolve, 100));
    return `saved ${data.get('todo')}`;
  }, 'none');
  return (
    <section><form id="action-form" action={action}>
      <input id="todo" name="todo" /><button id="action-submit">Save</button>
      <output id="action-result">{pending ? 'pending' : result}</output>
    </form></section>
  );
}

function Events() {
  const [outer, setOuter] = useState(0);
  const [inner, setInner] = useState(0);
  const [hover, setHover] = useState('');
  const [keys, setKeys] = useState('');
  const [focus, setFocus] = useState('');
  return (
    <section>
      <div id="outer" onClick={() => setOuter((n) => n + 1)}>
        <button id="inner" onClick={() => setInner((n) => n + 1)}><span id="deep">deep</span></button>
        <button id="stop" onClick={(e) => e.stopPropagation()}>stop</button>
      </div>
      <output id="counts">{outer},{inner}</output>
      <div id="hover" onMouseEnter={() => setHover((h) => `${h}E`)} onMouseLeave={() => setHover((h) => `${h}L`)}>
        <b id="hover-child">child</b></div>
      <output id="hover-log">{hover}</output>
      <div onFocus={() => setFocus((f) => `${f}F`)} onBlur={() => setFocus((f) => `${f}B`)}>
        <input id="keys" onKeyDown={(e) => { const { key } = e; setKeys((k) => `${k}${key} `); }} /></div>
      <output id="key-log">{keys}</output><output id="focus-log">{focus}</output>
    </section>
  );
}

const Lazy = lazy(() => import('./Lazy.jsx'));
function LazyPart() {
  const [show, setShow] = useState(false);
  return (
    <section><button id="load-lazy" onClick={() => setShow(true)}>Lazy</button>
      {show && <Suspense fallback={<p id="lazy-fallback">loading</p>}><Lazy /></Suspense>}</section>
  );
}

function AsyncText({ promise }) { return <p id="async-content">{use(promise).message}</p>; }
function AsyncPart() {
  const [promise, setPromise] = useState(null);
  return (
    <section>
      <button id="load-async" onClick={() => setPromise(fetch('/api/data').then((r) => r.json()))}>Async</button>
      {promise && <Suspense fallback={<p id="async-fallback">loading</p>}><AsyncText promise={promise} /></Suspense>}
    </section>
  );
}

function Modal() {
  const [open, setOpen] = useState(false);
  const [count, setCount] = useState(0);
  const [bubbled, setBubbled] = useState(0);
  const dialog = useRef(null);
  const [result, setResult] = useState('');
  const close = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    close.current.focus();
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open]);
  return (
    <section onClick={() => setBubbled((n) => n + 1)}>
      <button id="open-modal" onClick={() => setOpen(true)}>Modal</button>
      <output id="modal-count">{count}</output><output id="portal-bubbles">{bubbled}</output>
      {open && createPortal(
        <div id="modal"><button id="modal-btn" onClick={() => setCount(count + 1)}>Add</button>
          <button id="modal-close" ref={close} onClick={() => setOpen(false)}>Close</button></div>,
        document.getElementById('portal-root'))}
      <button id="open-dialog" onClick={() => dialog.current.showModal()}>Dialog</button>
      <dialog id="dialog" ref={dialog} onClose={(e) => setResult(e.currentTarget.returnValue)}>
        <form method="dialog"><input id="dialog-input" autoFocus /><button id="dialog-ok" value="ok">OK</button></form>
      </dialog>
      <output id="dialog-result">{result}</output>
    </section>
  );
}

function Panel() {
  const [state, setState] = useState('gone');
  const [vt, setVt] = useState(false);
  return (
    <section>
      <button id="toggle-panel" onClick={() => setState(state === 'open' ? 'leaving' : 'open')}>Panel</button>
      {state !== 'gone' && <div id="panel" className={`panel fade ${state}`}
        onTransitionEnd={() => { if (state === 'leaving') setState('gone'); }} />}
      <button id="toggle-vt" onClick={() => startTransition(() => setVt(!vt))}>View transition</button>
      {vt && <ViewTransition><div id="vt-panel" className="panel" /></ViewTransition>}
    </section>
  );
}

function Misc() {
  const ce = useRef(null);
  const [total, setTotal] = useState(0);
  const [step, setStep] = useState(2);
  const [cols, setCols] = useState(2);
  const [width, setWidth] = useState(0);
  const [seen, setSeen] = useState(false);
  const [query, setQuery] = useState('');
  const deferred = useDeferredValue(query);
  const cell = useRef(null);
  const foot = useRef(null);
  useLayoutEffect(() => {
    const ro = new ResizeObserver(([entry]) => setWidth(Math.round(entry.contentRect.width)));
    ro.observe(cell.current);
    const io = new IntersectionObserver((entries) => { if (entries.at(-1).isIntersecting) setSeen(true); });
    io.observe(foot.current);
    return () => { ro.disconnect(); io.disconnect(); };
  }, []);
  return (
    <section>
      <x-counter id="ce" ref={ce} label="ce" data={{ step }} oncountchange={(e) => setTotal(e.detail)}><em id="slotted">slot</em></x-counter>
      <output id="ce-total">{total}</output><button id="ce-step" onClick={() => setStep(5)}>step</button>
      <p className={styles.box} id="box-in">inside</p>
      <svg id="svg" width="40" height="40" viewBox="0 0 40 40"><circle id="circle" cx="20" cy="20" r={cols * 5} /></svg>
      <div id="raw" dangerouslySetInnerHTML={{ __html: '<b data-raw="1">raw</b><td>cell</td>' }} />
      <button id="more-cols" onClick={() => flushSync(() => setCols(cols + 1))}>columns</button>
      <div id="grid" style={{ '--cols': cols }}><div id="cell" ref={cell} /><div /><div /></div>
      <output id="cell-width">{width}</output>
      <input id="query" value={query} onChange={(e) => setQuery(e.target.value)} /><output id="deferred">{deferred}</output>
      <div style={{ height: 1500 }} /><p id="foot" ref={foot}>{seen ? 'seen' : 'unseen'}</p>
    </section>
  );
}

function Item() {
  const { id } = useParams();
  const [params] = useSearchParams();
  return <p id="view-text">Item {id} q={params.get('q')}</p>;
}

function Shell() {
  const navigate = useNavigate();
  return (
    <>
      <h1 id="title">React {version}</h1>
      <nav>
        <Link id="nav-home" to="/">home</Link> <Link id="nav-about" to="/about">about</Link>{' '}
        <Link id="nav-item" to="/item/7?q=x">item</Link>{' '}
        <button id="nav-prog" onClick={() => navigate('/item/9?q=prog')}>go</button>
      </nav>
      <div id="view"><Outlet /></div>
      <List /><Form /><ActionForm /><Events /><LazyPart /><AsyncPart /><Modal /><Panel /><Misc />
    </>
  );
}

const router = createBrowserRouter([{
  path: '/', element: <Shell />, HydrateFallback: () => null, children: [
    { index: true, element: <p id="view-text">Home view</p> },
    { path: 'about', lazy: () => import('./About.jsx') },
    { path: 'item/:id', element: <Item /> },
  ],
}], { basename: import.meta.env.BASE_URL.replace(/\/$/, '') });

const root = createRoot(document.getElementById('app'));
root.render(import.meta.env.DEV_BUILD
  ? <StrictMode><RouterProvider router={router} /></StrictMode>
  : <RouterProvider router={router} />);
