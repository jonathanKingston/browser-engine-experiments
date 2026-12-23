// Returns the page's errors, its size and the position of each element with text.
const boxes = {};
const skipped = new Set(["script", "style", "noscript", "template"]);
const replaced = new Set(["img", "svg", "video", "canvas", "input", "button"]);
let count = 0, elements = 0;
function visit(parent, path) {
  const seen = {};
  for (const node of parent.children) {
    elements++;
    const tag = node.localName;
    const name = `${path}/${tag}${seen[tag] = (seen[tag] || 0) + 1}`;
    if (skipped.has(tag) || count >= 4000) continue;
    const text = [...node.childNodes].some((child) => child.nodeType === 3 && child.data.trim());
    if (text || replaced.has(tag)) {
      const rect = node.getBoundingClientRect();
      if (rect.width && rect.height) {
        boxes[name] = [rect.x + scrollX, rect.y + scrollY, rect.width, rect.height].map(Math.round);
        count++;
      }
    }
    if (tag === "svg") continue;
    if (node.shadowRoot) visit(node.shadowRoot, `${name}#`);
    visit(node, name);
  }
}
if (document.body) visit(document.body, "");
const root = document.documentElement;
const hosts = new Set(performance.getEntriesByType("resource").map((entry) => new URL(entry.name).host));
return {
  title: document.title, url: location.href, state: document.readyState, elements,
  size: [root.scrollWidth, root.scrollHeight], hosts: [...hosts].sort(),
  errors: window.__observed ? window.__observed.errors : null,
  console: window.__observed ? window.__observed.console : null,
  boxes,
};
