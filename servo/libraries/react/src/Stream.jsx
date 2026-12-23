import { Suspense, use, useState } from 'react';

function Part({ id, promise }) {
  const [count, setCount] = useState(0);
  return <button id={id} onClick={() => setCount(count + 1)}>{use(promise)} {count}</button>;
}

export default function Stream({ slow, slower }) {
  return (
    <div id="stream-root">
      <Suspense fallback={<i id="wait-1">waiting 1</i>}><Part id="part-1" promise={slower} /></Suspense>
      <Suspense fallback={<i id="wait-2">waiting 2</i>}><Part id="part-2" promise={slow} /></Suspense>
    </div>
  );
}
