<svelte:options customElement={{ tag: 'lib-widget', props: { label: { type: 'String' }, info: { type: 'Object' } } }} />
<script>
  let { label, info } = $props();
  let count = $state(0);
</script>
<button onclick={() => count++}>{label}:{info?.n}:{count}</button><slot></slot>
<style>button { color: rgb(0, 128, 0); }</style>
