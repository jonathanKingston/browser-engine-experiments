import { Component, ViewEncapsulation, input, signal } from '@angular/core';

@Component({
  selector: 'app-widget',
  encapsulation: ViewEncapsulation.ShadowDom,
  template: '<button (click)="count.set(count() + 1)">{{ label() }}:{{ info()?.n }}:{{ count() }}</button><slot></slot>',
  styles: 'button { color: rgb(0, 128, 0); }',
})
export class Widget {
  label = input('');
  info = input<{ n: number }>();
  count = signal(0);
}
