import '../../shared/x-counter.js';
import { createCustomElement } from '@angular/elements';
import { bootstrapApplication } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { App, Home, Item } from './app';
import { Widget } from './widget';

bootstrapApplication(App, {
  providers: [provideRouter([
    { path: '', component: Home },
    { path: 'about', loadComponent: () => import('./about').then((m) => m.About) },
    { path: 'item/:id', component: Item },
  ])],
}).then((app) => {
  customElements.define('lib-widget', createCustomElement(Widget, { injector: app.injector }));
}).catch((error) => console.error(error));
