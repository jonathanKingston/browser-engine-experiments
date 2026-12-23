// A plain custom element, used by every app to check properties, events and slots.
const sheet = new CSSStyleSheet();
sheet.replaceSync('button { color: rgb(200, 0, 0); } ::slotted(em) { font-weight: 700; }');

class Counter extends HTMLElement {
  static observedAttributes = ['label'];
  #data = null;
  #count = 0;
  constructor() {
    super();
    const root = this.attachShadow({ mode: 'open' });
    root.adoptedStyleSheets = [sheet];
    root.innerHTML = '<button part="button"></button><slot></slot>';
    root.querySelector('button').addEventListener('click', () => {
      this.#count += this.#data?.step ?? 1;
      this.#render();
      this.dispatchEvent(new CustomEvent('countchange', { detail: this.#count, bubbles: true }));
    });
    this.#render();
  }
  get data() { return this.#data; }
  set data(value) { this.#data = value; this.#render(); }
  attributeChangedCallback() { this.#render(); }
  #render() {
    this.shadowRoot.querySelector('button').textContent =
      `${this.getAttribute('label')}:${this.#data?.step}:${this.#count}`;
  }
}
customElements.define('x-counter', Counter);
