// Runs before the page's own scripts and records what they report.
(() => {
  if (window.top !== window || window.__observed) return;
  const seen = { errors: [], console: 0 };
  Object.defineProperty(window, "__observed", { value: seen });
  const add = (kind, text) => {
    if (seen.errors.length < 50) seen.errors.push(`${kind}: ${String(text).slice(0, 300)}`);
  };
  addEventListener("error", (event) => {
    if (event instanceof ErrorEvent) add("error", event.message);
  });
  addEventListener("unhandledrejection", (event) => {
    add("rejection", event.reason && event.reason.message || event.reason);
  });
  const original = console.error;
  console.error = function (...args) {
    seen.console++;
    return original.apply(this, args);
  };
})();
