<script setup>
import { ref, useId } from 'vue';
const count = ref(0);
const text = ref('server');
const more = ref(false);
const id = useId();
</script>
<template>
  <div id="ssr-root">
    <h2>Hello {{ 'Vue' }} &amp; {{ '<friends>' }}</h2>
    <button id="ssr-inc" @click="count++">Count {{ count }}</button>
    <label :for="id">Label</label>
    <input :id="id" class="ssr-input" v-model="text"><output id="ssr-echo">{{ text }}</output>
    <select id="ssr-select" value="b"><option value="a">a</option><option value="b" selected>b</option></select>
    <table><tbody><tr v-for="n in 3" :key="n"><td>{{ n }}</td><td>{{ n * n }}</td></tr></tbody></table>
    <p v-if="more" id="ssr-more">more</p>
    <button id="ssr-toggle" @click="more = !more">Toggle</button>
    <svg id="ssr-svg" viewBox="0 0 10 10" width="20"><circle cx="5" cy="5" :r="count + 1" /></svg>
  </div>
</template>
