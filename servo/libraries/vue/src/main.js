import { createApp, defineCustomElement, h } from 'vue';
import { createRouter, createWebHistory, useRoute } from 'vue-router';
import '../../shared/base.css';
import '../../shared/x-counter.js';
import App from './App.vue';
import Widget from './Widget.ce.vue';

customElements.define('lib-widget', defineCustomElement(Widget));
const Item = { setup() { const route = useRoute(); return () => h('p', { id: 'view-text' }, `Item ${route.params.id} q=${route.query.q}`); } };
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', component: { render: () => h('p', { id: 'view-text' }, 'Home view') } },
    { path: '/about', component: () => import('./About.vue') },
    { path: '/item/:id', component: Item },
  ],
});
const app = createApp(App);
app.use(router).mount('#app');
