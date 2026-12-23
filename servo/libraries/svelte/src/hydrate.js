import { hydrate } from 'svelte';
import Ssr from './Ssr.svelte';

window.__hydrate = () => hydrate(Ssr, { target: document.getElementById('ssr') });
