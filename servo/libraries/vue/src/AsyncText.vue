<script setup>
const { message } = await (await fetch('/api/data')).json();
</script>
<template><p id="async-content">{{ message }}</p></template>
