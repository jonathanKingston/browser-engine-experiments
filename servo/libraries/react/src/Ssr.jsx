import { useId, useState } from 'react';

export const NAME = 'React';
export default function Ssr() {
  const [count, setCount] = useState(0);
  const [text, setText] = useState('server');
  const [more, setMore] = useState(false);
  const id = useId();
  return (
    <div id="ssr-root">
      <h2>Hello {NAME} &amp; {'<friends>'}</h2>
      <button id="ssr-inc" onClick={() => setCount(count + 1)}>Count {count}</button>
      <label htmlFor={id}>Label</label>
      <input id={id} className="ssr-input" value={text} onChange={(e) => setText(e.target.value)} />
      <output id="ssr-echo">{text}</output>
      <select id="ssr-select" defaultValue="b"><option value="a">a</option><option value="b">b</option></select>
      <table><tbody>{[1, 2, 3].map((n) => <tr key={n}><td>{n}</td><td>{n * n}</td></tr>)}</tbody></table>
      {more && <p id="ssr-more">more</p>}
      <button id="ssr-toggle" onClick={() => setMore(!more)}>Toggle</button>
      <svg id="ssr-svg" viewBox="0 0 10 10" width="20"><circle cx="5" cy="5" r={count + 1} /></svg>
    </div>
  );
}
