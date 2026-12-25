// Returns the page's errors, text and size, and the box and main styles of each element that shows something.
const boxes = {};
const skipped = new Set(["script", "style", "noscript", "template"]);
const replaced = new Set(["img", "svg", "video", "canvas", "input", "button", "iframe", "select", "textarea"]);
const properties = ["display", "position", "font-family", "font-size", "font-weight", "line-height", "letter-spacing",
  "white-space-collapse", "text-transform", "color", "background-color", "opacity", "visibility"];
let count = 0;
function visit(parent, path) {
  const seen = {};
  for (const node of parent.children) {
    const tag = node.localName;
    const name = `${path}/${tag}${seen[tag] = (seen[tag] || 0) + 1}`;
    if (skipped.has(tag) || count >= 4000) continue;
    const text = [...node.childNodes].some((child) => child.nodeType === 3 && child.data.trim());
    const rect = node.getBoundingClientRect();
    const plain = !text && !replaced.has(tag);
    if (rect.width && rect.height) {
      const style = getComputedStyle(node);
      boxes[name] = {
        box: [rect.x + scrollX, rect.y + scrollY, rect.width, rect.height].map((edge) => Math.round(edge * 10) / 10),
        style: properties.map((property) => style.getPropertyValue(property)), plain,
        label: `${tag}${node.id && "#" + node.id}${[...node.classList].slice(0, 3).map((part) => "." + part).join("")}`,
      };
      count++;
    }
    if (tag === "svg") continue;
    if (node.shadowRoot) visit(node.shadowRoot, `${name}#`);
    visit(node, name);
  }
}
if (document.body) visit(document.body, "");
const root = document.documentElement;
const fonts = [...document.fonts].map((face) => `${face.family} ${face.weight} ${face.style} ${face.status}`).sort();
return {
  title: document.title, url: location.href, state: document.readyState,
  elements: document.getElementsByTagName("*").length, text: document.body ? document.body.innerText : "",
  size: [root.scrollWidth, root.scrollHeight], fonts, boxes,
  images: [...document.images].map((image) => [image.currentSrc.slice(0, 200), image.complete, image.naturalWidth]),
  errors: window.__observed ? window.__observed.errors : null,
  console: window.__observed ? window.__observed.console : null,
};
