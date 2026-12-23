// The keyed list changes, shared so that every library gets the same input.
export const initial = () => [1, 2, 3, 4, 5].map((id) => ({ id }));
// New rows count up from 100. The number comes from the list, so that a change can safely run
// twice, as React's StrictMode does.
const next = (list) => Math.max(99, ...list.map(({ id }) => id)) + 1;
export const changes = {
  'ins-front': (list) => [{ id: next(list) }, ...list],
  'ins-mid': (list) => [...list.slice(0, 2), { id: next(list) }, ...list.slice(2)],
  append: (list) => [...list, { id: next(list) }],
  remove: (list) => list.filter((_, i) => i !== 1),
  reverse: (list) => [...list].reverse(),
  swap: (list) => [list.at(-1), ...list.slice(1, -1), list[0]],
  clear: () => [],
  reset: () => initial(),
};
export function submitted(form) {
  const data = new FormData(form);
  const out = {};
  for (const key of new Set(data.keys())) {
    const all = data.getAll(key);
    out[key] = key === 'multi' ? all : all[0];
  }
  return JSON.stringify(out);
}
export const fields = {
  name: '', agree: false, color: 'red', fruit: 'pear', multi: ['b'], bio: 'hi', level: 3, qty: 1,
};
