import {
  CUSTOM_ELEMENTS_SCHEMA, Component, ElementRef, VERSION,
  afterNextRender, inject, resource, signal, viewChild,
} from '@angular/core';
import { DomPortal } from './portal';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink, RouterOutlet } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { changes, fields, initial, submitted } from '../../shared/list.js';
import { Lazy } from './lazy';

@Component({ selector: 'app-home', template: '<p id="view-text">Home view</p>' })
export class Home {}

@Component({ selector: 'app-item', template: `<p id="view-text">Item {{ params()?.get('id') }} q={{ query()?.get('q') }}</p>` })
export class Item {
  private route = inject(ActivatedRoute);
  params = toSignal(this.route.paramMap);
  query = toSignal(this.route.queryParamMap);
}

@Component({
  selector: 'app-root',
  imports: [FormsModule, RouterLink, RouterOutlet, Lazy, DomPortal],
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
  templateUrl: './app.html',
  styles: `.box { color: rgb(255, 0, 0); }
    .enter { animation: fade 300ms linear; } .leave { animation: fade 300ms linear reverse; }
    @keyframes fade { from { opacity: 0; } to { opacity: 1; } }`,
  host: { '(document:keydown.escape)': 'modal.set(false)' },
})
export class App {
  version = VERSION.full;
  router = inject(Router);
  names = Object.keys(changes) as (keyof typeof changes)[];
  items = signal(initial());
  change(name: keyof typeof changes) { this.items.update(changes[name] as any); }

  form = { ...fields };
  sent = signal('');
  json() { return JSON.stringify(this.form); }
  submit(event: Event) { event.preventDefault(); this.sent.set(submitted(event.currentTarget as HTMLFormElement)); }
  // Angular's own reset would clear the model, so restore it after the browser's reset.
  reset() { setTimeout(() => { this.form = { ...fields }; this.tick.update((n) => n + 1); }); }
  tick = signal(0);

  outer = signal(0);
  inner = signal(0);
  hover = signal('');
  keys = signal('');
  focus = signal('');
  add(log: { update(fn: (old: string) => string): void }, text: string) { log.update((old) => old + text); }

  lazy = signal(false);
  asyncOpen = signal<true | undefined>(undefined);
  data = resource({ params: () => this.asyncOpen(), loader: async () => (await fetch('/api/data')).json() });

  modal = signal(false);
  modalCount = signal(0);
  dialogResult = signal('');
  panel = signal(false);
  total = signal(0);
  step = signal(2);
  ceData = signal({ step: 2 });
  info = signal({ n: 2 });
  setStep() { this.ceData.set({ step: 5 }); this.info.set({ n: 5 }); }
  cols = signal(2);
  width = signal(0);
  seen = signal(false);
  raw = '<b class="r">raw</b><td>cell</td>';
  cell = viewChild.required<ElementRef<HTMLElement>>('cell');
  foot = viewChild.required<ElementRef<HTMLElement>>('foot');
  constructor() {
    afterNextRender(() => {
      new ResizeObserver(([entry]) => this.width.set(Math.round(entry.contentRect.width))).observe(this.cell().nativeElement);
      new IntersectionObserver((entries) => { if (entries.at(-1)!.isIntersecting) this.seen.set(true); }).observe(this.foot().nativeElement);
    });
  }
}
