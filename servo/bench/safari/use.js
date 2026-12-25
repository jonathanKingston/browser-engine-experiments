// Open the first menu, and type into the first text field. Both browsers get the same steps, through
// the DOM, so this doesn't test real input events. Links are left alone, or the page would go away.
const seen = (node) => {
  const box = node.getBoundingClientRect();
  return box.width > 4 && box.height > 4 && box.top >= 0 && box.top < innerHeight && box.left >= 0 &&
    box.left < innerWidth && getComputedStyle(node).visibility === "visible";
};
const name = (node) => node && `${node.localName}.${String(node.className?.baseVal ?? node.className).slice(0, 40)}`;
const menu = [...document.querySelectorAll("button, summary, [role=button], [aria-expanded=false], [aria-haspopup]")]
  .find((node) => seen(node) && !node.closest("a[href], form") &&
    (node.localName === "summary" || node.getAttribute("aria-expanded") === "false" || node.hasAttribute("aria-haspopup")));
menu?.click();
const field = [...document.querySelectorAll("input:not([type]), input[type=search], input[type=text], textarea")]
  .find((node) => seen(node) && !node.disabled && !node.readOnly);
let typed = null;
if (field) {
  field.focus();
  document.execCommand("insertText", false, "news");
  typed = field.value;
}
return {menu: name(menu), expanded: menu?.getAttribute("aria-expanded"), field: name(field), typed,
  focused: name(document.activeElement)};
