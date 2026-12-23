import { createSSRApp } from 'vue';
import Ssr from './Ssr.vue';

window.__hydrate = () => createSSRApp(Ssr).mount('#ssr');
