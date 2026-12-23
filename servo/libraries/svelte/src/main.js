import { mount } from 'svelte';
import '../../shared/base.css';
import '../../shared/x-counter.js';
import './Widget.svelte';
import App from './App.svelte';

mount(App, { target: document.getElementById('app') });
