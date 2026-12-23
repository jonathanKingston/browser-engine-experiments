import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-ssr',
  imports: [FormsModule],
  template: `<div id="ssr-root">
    <h2>Hello {{ 'Angular' }} &amp; {{ friends }}</h2>
    <button id="ssr-inc" (click)="count.set(count() + 1)">Count {{ count() }}</button>
    <label for="ssr-field">Label</label>
    <input id="ssr-field" class="ssr-input" [value]="text()" (input)="text.set($any($event.target).value)">
    <output id="ssr-echo">{{ text() }}</output>
    <select id="ssr-select"><option value="a">a</option><option value="b" selected>b</option></select>
    <table><tbody>@for (n of [1, 2, 3]; track n) {<tr><td>{{ n }}</td><td>{{ n * n }}</td></tr>}</tbody></table>
    @if (more()) {<p id="ssr-more">more</p>}
    <button id="ssr-toggle" (click)="more.set(!more())">Toggle</button>
    <svg id="ssr-svg" viewBox="0 0 10 10" width="20"><circle cx="5" cy="5" [attr.r]="count() + 1" /></svg>
  </div>`,
})
export class Ssr {
  friends = '<friends>';
  count = signal(0);
  text = signal('server');
  more = signal(false);
}
