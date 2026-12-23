import { render as renderSvelte } from 'svelte/server';
import Ssr from './Ssr.svelte';

export const render = async () => (await renderSvelte(Ssr)).body;
