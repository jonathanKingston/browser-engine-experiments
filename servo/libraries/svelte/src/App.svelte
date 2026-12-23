<script>
  import { tick } from 'svelte';
  import { flip } from 'svelte/animate';
  import { fade } from 'svelte/transition';
  import { version } from 'svelte/package.json';
  import { changes, fields, initial, submitted } from '../../shared/list.js';

  // Svelte's router is part of SvelteKit, so this uses the History API directly.
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  let url = $state.raw(new URL(location.href));
  const route = $derived(url.pathname.slice(base.length) || '/');
  function go(to) { history.pushState({}, '', base + to); url = new URL(location.href); }
  function link(event) { event.preventDefault(); go(event.currentTarget.getAttribute('href').slice(base.length)); }

  let items = $state.raw(initial());
  let flips = $state.raw([1, 2, 3, 4]);

  let form = $state({ ...fields });
  let sent = $state('');
  let outer = $state(0);
  let inner = $state(0);
  let hover = $state('');
  let keys = $state('');
  let focus = $state('');
  let lazy = $state.raw(null);
  let data = $state.raw(null);
  const load = async () => (await fetch('/api/data')).json();
  let modal = $state(false);
  let modalCount = $state(0);
  let closeButton = $state();
  let dialog;
  let result = $state('');
  function portal(node) {
    document.getElementById('portal-root').append(node);
    return () => node.remove();
  }
  async function openModal() { modal = true; await tick(); closeButton.focus(); }
  let panel = $state(false);
  let total = $state(0);
  let step = $state(2);
  let cols = $state(2);
  let width = $state(0);
  let seen = $state(false);
  function visible(node) {
    const io = new IntersectionObserver((entries) => { if (entries.at(-1).isIntersecting) seen = true; });
    io.observe(node);
    return () => io.disconnect();
  }
</script>
<svelte:window onpopstate={() => { url = new URL(location.href); }} />
<svelte:document onkeydown={(e) => { if (e.key === 'Escape') modal = false; }} />
<h1 id="title">Svelte {version}</h1>
<nav>
  <a id="nav-home" href="{base}/" onclick={link}>home</a> <a id="nav-about" href="{base}/about" onclick={link}>about</a>
  <a id="nav-item" href="{base}/item/7?q=x" onclick={link}>item</a> <button id="nav-prog" onclick={() => go('/item/9?q=prog')}>go</button>
</nav>
<div id="view">
  {#if route === '/about'}{#await import('./About.svelte') then { default: About }}<About />{/await}
  {:else if route.startsWith('/item/')}<p id="view-text">Item {route.slice(6)} q={url.searchParams.get('q')}</p>
  {:else}<p id="view-text">Home view</p>{/if}
</div>
<section>
  {#each Object.entries(changes) as [name, change] (name)}<button id={name} onclick={() => { items = change(items); }}>{name}</button>{/each}
  <ul id="list">{#each items as { id } (id)}<li data-id={id}>item {id} <input class="note"></li>{/each}</ul>
  <button id="flip-reverse" onclick={() => { flips = [...flips].reverse(); }}>flip</button>
  <ul id="flip-list">{#each flips as n (n)}<li data-id={n} animate:flip={{ duration: 300 }}>{n}</li>{/each}</ul>
</section>
<section>
  <form id="form" onsubmit={(e) => { e.preventDefault(); sent = submitted(e.currentTarget); }} onreset={() => setTimeout(() => { form = { ...fields }; })}>
    <input id="name" name="name" bind:value={() => form.name, (v) => { form.name = v.toUpperCase(); }}>
    <input id="agree" name="agree" type="checkbox" bind:checked={form.agree}>
    {#each ['red', 'blue'] as c (c)}<input id="c-{c}" type="radio" name="color" value={c} bind:group={form.color}>{/each}
    <select id="fruit" name="fruit" bind:value={form.fruit}>{#each ['apple', 'pear', 'plum'] as f (f)}<option value={f}>{f}</option>{/each}</select>
    <select id="multi" name="multi" multiple size="3" bind:value={form.multi}>{#each ['a', 'b', 'c'] as f (f)}<option value={f}>{f}</option>{/each}</select>
    <textarea id="bio" name="bio" bind:value={form.bio}></textarea>
    <input id="level" name="level" type="range" min="0" max="10" bind:value={form.level}>
    <input id="qty" name="qty" type="number" bind:value={form.qty}>
    <input id="req" name="req" required>
    <button id="submit">Send</button><button id="reset-form" type="reset">Reset</button>
  </form>
  <pre id="form-state">{JSON.stringify(form)}</pre><pre id="submitted">{sent}</pre>
</section>
<section>
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
  <div id="outer" onclick={() => outer++}>
    <button id="inner" onclick={() => inner++}><span id="deep">deep</span></button><button id="stop" onclick={(e) => e.stopPropagation()}>stop</button>
  </div>
  <output id="counts">{outer},{inner}</output>
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div id="hover" onmouseenter={() => { hover += 'E'; }} onmouseleave={() => { hover += 'L'; }}><b id="hover-child">child</b></div>
  <output id="hover-log">{hover}</output>
  <div onfocusin={() => { focus += 'F'; }} onfocusout={() => { focus += 'B'; }}><input id="keys" onkeydown={(e) => { keys += `${e.key} `; }}></div>
  <output id="key-log">{keys}</output><output id="focus-log">{focus}</output>
</section>
<section>
  <button id="load-lazy" onclick={() => { lazy = import('./Lazy.svelte'); }}>Lazy</button>
  {#if lazy}{#await lazy}<p id="lazy-fallback">loading</p>{:then { default: Lazy }}<Lazy />{/await}{/if}
  <button id="load-async" onclick={() => { data = load(); }}>Async</button>
  {#if data}{#await data}<p id="async-fallback">loading</p>{:then { message }}<p id="async-content">{message}</p>{/await}{/if}
</section>
<section>
  <button id="open-modal" onclick={openModal}>Modal</button><output id="modal-count">{modalCount}</output>
  {#if modal}<div id="modal" {@attach portal}><button id="modal-btn" onclick={() => modalCount++}>Add</button>
    <button id="modal-close" bind:this={closeButton} onclick={() => { modal = false; }}>Close</button></div>{/if}
  <button id="open-dialog" onclick={() => dialog.showModal()}>Dialog</button>
  <dialog id="dialog" bind:this={dialog} onclose={() => { result = dialog.returnValue; }}>
    <!-- svelte-ignore a11y_autofocus -->
    <form method="dialog"><input id="dialog-input" autofocus><button id="dialog-ok" value="ok">OK</button></form>
  </dialog>
  <output id="dialog-result">{result}</output>
</section>
<section>
  <button id="toggle-panel" onclick={() => { panel = !panel; }}>Panel</button>
  {#if panel}<div id="panel" class="panel" transition:fade={{ duration: 300 }}></div>{/if}
</section>
<section>
  <x-counter id="ce" label="ce" data={{ step }} oncountchange={(e) => { total = e.detail; }}><em id="slotted">slot</em></x-counter>
  <output id="ce-total">{total}</output><button id="ce-step" onclick={() => { step = 5; }}>step</button>
  <lib-widget id="own-ce" label="own" info={{ n: step }}><em>slot</em></lib-widget>
  <p id="box-in" class="box">inside</p>
  <svg id="svg" width="40" height="40" viewBox="0 0 40 40"><circle id="circle" cx="20" cy="20" r={cols * 5} /></svg>
  <div id="raw">{@html '<b data-raw="1">raw</b><td>cell</td>'}</div>
  <button id="more-cols" onclick={() => cols++}>columns</button>
  <div id="grid" style:--cols={cols}><div id="cell" bind:clientWidth={width}></div><div></div><div></div></div>
  <output id="cell-width">{width}</output>
  <div style="height: 1500px"></div><p id="foot" {@attach visible}>{seen ? 'seen' : 'unseen'}</p>
</section>
<style>.box { color: rgb(255, 0, 0); }</style>
