<script>
  let count = $state(0);
  let text = $state('server');
  let more = $state(false);
  const id = $props.id();
</script>
<div id="ssr-root">
  <h2>Hello {'Svelte'} &amp; {'<friends>'}</h2>
  <button id="ssr-inc" onclick={() => count++}>Count {count}</button>
  <label for={id}>Label</label>
  <input {id} class="ssr-input" bind:value={text}><output id="ssr-echo">{text}</output>
  <select id="ssr-select" value="b"><option value="a">a</option><option value="b">b</option></select>
  <table><tbody>{#each [1, 2, 3] as n (n)}<tr><td>{n}</td><td>{n * n}</td></tr>{/each}</tbody></table>
  {#if more}<p id="ssr-more">more</p>{/if}
  <button id="ssr-toggle" onclick={() => { more = !more; }}>Toggle</button>
  <svg id="ssr-svg" viewBox="0 0 10 10" width="20"><circle cx="5" cy="5" r={count + 1} /></svg>
</div>
