<script setup>
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, reactive, ref, useTemplateRef, version, watch } from 'vue';
import { useRouter } from 'vue-router';
import { changes, fields, initial, submitted } from '../../shared/list.js';
import AsyncText from './AsyncText.vue';
import Scoped from './Scoped.vue';

const router = useRouter();
const items = ref(initial());
const flip = ref([1, 2, 3, 4]);

const form = reactive({ ...fields });
const sent = ref('');
const upper = computed({ get: () => form.name, set: (value) => { form.name = value.toUpperCase(); } });
const onReset = () => Object.assign(form, fields);

const outer = ref(0);
const inner = ref(0);
const hover = ref('');
const keys = ref('');
const focus = ref('');

const lazy = ref(false);
const Lazy = defineAsyncComponent(() => import('./Lazy.vue'));
const asyncOpen = ref(false);

const modal = ref(false);
const modalCount = ref(0);
const bubbles = ref(0);
const closeButton = useTemplateRef('closeButton');
const dialog = useTemplateRef('dialog');
const result = ref('');
const onKey = (e) => { if (e.key === 'Escape') modal.value = false; };
watch(modal, async (open) => {
  document[open ? 'addEventListener' : 'removeEventListener']('keydown', onKey);
  if (open) { await nextTick(); closeButton.value.focus(); }
});

const panel = ref(false);
const total = ref(0);
const step = ref(2);
const data = computed(() => ({ step: step.value }));
const cols = ref(2);
const width = ref(0);
const seen = ref(false);
const cell = useTemplateRef('cell');
const foot = useTemplateRef('foot');
const observers = [];
onMounted(() => {
  const ro = new ResizeObserver(([entry]) => { width.value = Math.round(entry.contentRect.width); });
  ro.observe(cell.value);
  const io = new IntersectionObserver((entries) => { if (entries.at(-1).isIntersecting) seen.value = true; });
  io.observe(foot.value);
  observers.push(ro, io);
});
onBeforeUnmount(() => observers.forEach((o) => o.disconnect()));
</script>
<template>
  <h1 id="title">Vue {{ version }}</h1>
  <nav>
    <RouterLink id="nav-home" to="/">home</RouterLink>{{ ' ' }}
    <RouterLink id="nav-about" to="/about">about</RouterLink>{{ ' ' }}
    <RouterLink id="nav-item" to="/item/7?q=x">item</RouterLink>{{ ' ' }}
    <button id="nav-prog" @click="router.push('/item/9?q=prog')">go</button>
  </nav>
  <div id="view"><RouterView /></div>
  <section>
    <button v-for="(change, name) in changes" :id="name" :key="name" @click="items = change(items)">{{ name }}</button>
    <ul id="list"><li v-for="{ id } in items" :key="id" :data-id="id">item {{ id }} <input class="note"></li></ul>
    <button id="flip-reverse" @click="flip.reverse()">flip</button>
    <TransitionGroup id="flip-list" name="flip" tag="ul"><li v-for="n in flip" :key="n" :data-id="n">{{ n }}</li></TransitionGroup>
  </section>
  <section>
    <form id="form" @submit.prevent="sent = submitted($event.currentTarget)" @reset="onReset">
      <input id="name" v-model="upper" name="name">
      <input id="agree" v-model="form.agree" name="agree" type="checkbox">
      <input v-for="c in ['red', 'blue']" :id="`c-${c}`" :key="c" v-model="form.color" type="radio" name="color" :value="c">
      <select id="fruit" v-model="form.fruit" name="fruit"><option v-for="f in ['apple', 'pear', 'plum']" :key="f" :value="f">{{ f }}</option></select>
      <select id="multi" v-model="form.multi" name="multi" multiple size="3"><option v-for="f in ['a', 'b', 'c']" :key="f" :value="f">{{ f }}</option></select>
      <textarea id="bio" v-model="form.bio" name="bio" />
      <input id="level" v-model.number="form.level" name="level" type="range" min="0" max="10">
      <input id="qty" v-model.number="form.qty" name="qty" type="number">
      <input id="req" name="req" required>
      <button id="submit">Send</button><button id="reset-form" type="reset">Reset</button>
    </form>
    <pre id="form-state">{{ JSON.stringify(form) }}</pre><pre id="submitted">{{ sent }}</pre>
  </section>
  <section>
    <div id="outer" @click="outer++">
      <button id="inner" @click="inner++"><span id="deep">deep</span></button><button id="stop" @click.stop>stop</button>
    </div>
    <output id="counts">{{ outer }},{{ inner }}</output>
    <div id="hover" @mouseenter="hover += 'E'" @mouseleave="hover += 'L'"><b id="hover-child">child</b></div>
    <output id="hover-log">{{ hover }}</output>
    <div @focusin="focus += 'F'" @focusout="focus += 'B'"><input id="keys" @keydown="keys += `${$event.key} `"></div>
    <output id="key-log">{{ keys }}</output><output id="focus-log">{{ focus }}</output>
  </section>
  <section>
    <button id="load-lazy" @click="lazy = true">Lazy</button>
    <Suspense v-if="lazy"><Lazy /><template #fallback><p id="lazy-fallback">loading</p></template></Suspense>
    <button id="load-async" @click="asyncOpen = true">Async</button>
    <Suspense v-if="asyncOpen"><AsyncText /><template #fallback><p id="async-fallback">loading</p></template></Suspense>
  </section>
  <section @click="bubbles++">
    <button id="open-modal" @click="modal = true">Modal</button><output id="modal-count">{{ modalCount }}</output><output id="portal-bubbles">{{ bubbles }}</output>
    <Teleport to="#portal-root"><div v-if="modal" id="modal">
      <button id="modal-btn" @click="modalCount++">Add</button><button id="modal-close" ref="closeButton" @click="modal = false">Close</button>
    </div></Teleport>
    <button id="open-dialog" @click="dialog.showModal()">Dialog</button>
    <dialog id="dialog" ref="dialog" @close="result = dialog.returnValue">
      <form method="dialog"><input id="dialog-input" autofocus><button id="dialog-ok" value="ok">OK</button></form>
    </dialog>
    <output id="dialog-result">{{ result }}</output>
  </section>
  <section>
    <button id="toggle-panel" @click="panel = !panel">Panel</button>
    <Transition name="slide"><div v-if="panel" id="panel" class="panel" /></Transition>
  </section>
  <section>
    <x-counter id="ce" label="ce" :data="data" @countchange="total = $event.detail"><em id="slotted">slot</em></x-counter>
    <output id="ce-total">{{ total }}</output><button id="ce-step" @click="step = 5">step</button>
    <lib-widget id="own-ce" label="own" :info="{ n: step }"><em>slot</em></lib-widget>
    <Scoped />
    <svg id="svg" width="40" height="40" viewBox="0 0 40 40"><circle id="circle" cx="20" cy="20" :r="cols * 5" /></svg>
    <div id="raw" v-html="'<b data-raw=&quot;1&quot;>raw</b><td>cell</td>'" />
    <button id="more-cols" @click="cols++">columns</button>
    <div id="grid" :style="{ '--cols': cols }"><div id="cell" ref="cell" /><div /><div /></div>
    <output id="cell-width">{{ width }}</output>
    <div style="height: 1500px" /><p id="foot" ref="foot">{{ seen ? 'seen' : 'unseen' }}</p>
  </section>
</template>
<style>
.slide-enter-active, .slide-leave-active { transition: opacity 300ms linear; }
.slide-enter-from, .slide-leave-to { opacity: 0; }
.flip-move { transition: transform 300ms linear; }
</style>
