import { Suspense, use } from 'react';
import { renderToString } from 'react-dom/server';
import { renderToReadableStream } from 'react-dom/server.browser';
import Ssr from './Ssr.jsx';
import Stream from './Stream.jsx';

export const render = () => renderToString(<Ssr />);

// Streamed HTML fills Suspense boundaries out of order with inline scripts, as
// server frameworks do. The chunks are saved so that the test server can replay them.
export async function chunks() {
  const wait = (ms, value) => new Promise((resolve) => setTimeout(() => resolve(value), ms));
  const stream = await renderToReadableStream(
    <Stream slow={wait(150, 'slow part')} slower={wait(300, 'slower part')} />);
  const out = [];
  const decoder = new TextDecoder();
  for await (const chunk of stream) out.push(decoder.decode(chunk));
  return out;
}
