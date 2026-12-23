import { createSSRApp } from 'vue';
import { renderToString } from '@vue/server-renderer';
import Ssr from './Ssr.vue';

export const render = () => renderToString(createSSRApp(Ssr));
