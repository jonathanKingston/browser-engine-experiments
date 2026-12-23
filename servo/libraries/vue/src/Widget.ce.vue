<script setup>
import { ref } from 'vue';
defineProps({ label: String, info: Object });
const count = ref(0);
</script>
<template><div><button @click="count++">{{ label }}:{{ info?.n }}:{{ count }}</button><slot /></div></template>
<style>button { color: rgb(0, 128, 0); }</style>
