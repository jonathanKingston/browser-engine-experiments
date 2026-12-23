<template><div class="wrap"><p id="box-in" class="box">inside</p><div v-html="'<i id=&quot;deep-box&quot;>x</i>'" /></div></template>
<style scoped>
.box { color: rgb(255, 0, 0); }
.wrap :deep(i) { color: v-bind(accent); }
</style>
<script setup>
const accent = 'rgb(1, 2, 3)';
</script>
