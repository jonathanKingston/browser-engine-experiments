import $ from 'jquery';
import '../../shared/base.css';
import '../../shared/x-counter.js';
import { changes, fields, initial } from '../../shared/list.js';

const base = import.meta.env.BASE_URL.replace(/\/$/, '');
const options = (values) => values.map((v) => `<option value="${v}">${v}</option>`).join('');
$('#app').html(`
<h1 id="title">jQuery ${$.fn.jquery}</h1>
<nav><a id="nav-home" href="${base}/">home</a> <a id="nav-about" href="${base}/about">about</a>
  <a id="nav-item" href="${base}/item/7?q=x">item</a> <button id="nav-prog">go</button></nav>
<div id="view"></div>
<section>${Object.keys(changes).map((n) => `<button id="${n}" class="change">${n}</button>`).join('')}<ul id="list"></ul></section>
<section><form id="form">
  <input id="name" name="name"><input id="agree" name="agree" type="checkbox">
  <input id="c-red" type="radio" name="color" value="red"><input id="c-blue" type="radio" name="color" value="blue">
  <select id="fruit" name="fruit">${options(['apple', 'pear', 'plum'])}</select>
  <select id="multi" name="multi" multiple size="3">${options(['a', 'b', 'c'])}</select>
  <textarea id="bio" name="bio"></textarea><input id="level" name="level" type="range" min="0" max="10">
  <input id="qty" name="qty" type="number"><input id="req" name="req" required>
  <button id="submit">Send</button><button id="reset-form" type="reset">Reset</button></form>
  <pre id="form-state"></pre><pre id="submitted"></pre></section>
<section><div id="outer"><button id="inner"><span id="deep">deep</span></button><button id="stop">stop</button></div>
  <output id="counts">0,0</output><div id="hover"><b id="hover-child">child</b></div><output id="hover-log"></output>
  <div id="focus-wrap"><input id="keys"></div><output id="key-log"></output><output id="focus-log"></output></section>
<section><button id="load-lazy">Lazy</button><div id="lazy"></div><button id="load-async">Async</button><div id="async"></div></section>
<section id="modal-section"><button id="open-modal">Modal</button><output id="modal-count">0</output>
  <button id="open-dialog">Dialog</button><dialog id="dialog"><form method="dialog"><input id="dialog-input" autofocus>
  <button id="dialog-ok" value="ok">OK</button></form></dialog><output id="dialog-result"></output></section>
<section id="panel-section"><button id="toggle-panel">Panel</button></section>
<section><x-counter id="ce" label="ce"><em id="slotted">slot</em></x-counter><output id="ce-total">0</output>
  <button id="ce-step">step</button>
  <svg id="svg" width="40" height="40" viewBox="0 0 40 40"><circle id="circle" cx="20" cy="20" r="10"/></svg>
  <div id="raw"></div><button id="more-cols">columns</button>
  <div id="grid"><div id="cell"></div><div></div><div></div></div><output id="cell-width"></output>
  <div style="height: 1500px"></div><p id="foot">unseen</p></section>`);

// jQuery has no router, so this uses the History API directly.
async function route() {
  const url = new URL(location.href);
  const path = url.pathname.slice(base.length) || '/';
  if (path === '/about') $('#view').html((await import('./about.js')).default);
  else if (path.startsWith('/item/')) $('#view').html($('<p id="view-text">').text(`Item ${path.slice(6)} q=${url.searchParams.get('q')}`));
  else $('#view').html('<p id="view-text">Home view</p>');
}
const go = (to) => { history.pushState({}, '', to); route(); };
$('nav').on('click', 'a', function (e) { e.preventDefault(); go($(this).attr('href')); });
$('#nav-prog').on('click', () => go(`${base}/item/9?q=prog`));
$(window).on('popstate', route);
route();

let items = [];
function update(next) {
  items = next;
  const old = new Map($('#list > li').map((_, li) => [[Number(li.dataset.id), li]]).get());
  const nodes = items.map(({ id }) => old.get(id) ?? $(`<li data-id="${id}">item ${id} <input class="note"></li>`)[0]);
  $('#list > li').not(nodes).remove();
  // Moves only what is out of place, as jQuery's own insertion methods allow.
  nodes.forEach((node, i) => {
    const at = $('#list').children().eq(i);
    if (!at.length) $('#list').append(node);
    else if (at[0] !== node) at.before(node);
  });
}
update(initial());
$('.change').on('click', function () { update(changes[this.id](items)); });

function show() {
  $('#form-state').text(JSON.stringify({
    name: $('#name').val(), agree: $('#agree').prop('checked'), color: $('[name=color]:checked').val(),
    fruit: $('#fruit').val(), multi: $('#multi').val(), bio: $('#bio').val(),
    level: Number($('#level').val()), qty: Number($('#qty').val()),
  }));
}
function fill() {
  for (const key of ['name', 'fruit', 'multi', 'bio', 'level', 'qty']) $(`#${key}`).val(fields[key]);
  $('#agree').prop('checked', fields.agree);
  $('[name=color]').val([fields.color]);
  show();
}
fill();
$('#name').on('input', function () {
  const at = this.selectionStart;
  $(this).val(this.value.toUpperCase());
  this.setSelectionRange(at, at);
});
$('#form').on('input change', show).on('reset', () => setTimeout(fill)).on('submit', function (e) {
  e.preventDefault();
  const out = {};
  for (const { name, value } of $(this).serializeArray()) {
    if (name === 'multi') (out.multi ??= []).push(value);
    else out[name] = value;
  }
  $('#submitted').text(JSON.stringify(out));
});

let [outer, inner] = [0, 0];
const counts = () => $('#counts').text(`${outer},${inner}`);
$('#outer').on('click', '#inner', () => { inner++; counts(); }).on('click', () => { outer++; counts(); });
$('#stop').on('click', (e) => e.stopPropagation());
const log = (id, text) => $(id).text($(id).text() + text);
$('#hover').on('mouseenter', () => log('#hover-log', 'E')).on('mouseleave', () => log('#hover-log', 'L'));
$('#focus-wrap').on('focusin', () => log('#focus-log', 'F')).on('focusout', () => log('#focus-log', 'B'));
$('#keys').on('keydown', (e) => log('#key-log', `${e.key} `));

$('#load-lazy').on('click', async () => {
  $('#lazy').html('<p id="lazy-fallback">loading</p>');
  (await import('./lazy.js')).default($('#lazy'));
});
$('#load-async').on('click', () => {
  $('#async').html('<p id="async-fallback">loading</p>');
  $.ajax('/api/data', { dataType: 'json' }).done(({ message }) => $('#async').html($('<p id="async-content">').text(message)));
});

let modalCount = 0;
$('#open-modal').on('click', () => {
  $('<div id="modal"><button id="modal-btn">Add</button><button id="modal-close">Close</button></div>').appendTo('#portal-root');
  $('#modal-close').trigger('focus');
});
$('#portal-root').on('click', '#modal-btn', () => $('#modal-count').text(++modalCount))
  .on('click', '#modal-close', () => $('#modal').remove());
$(document).on('keydown', (e) => { if (e.key === 'Escape') $('#modal').remove(); });
$('#open-dialog').on('click', () => $('#dialog')[0].showModal());
$('#dialog').on('close', function () { $('#dialog-result').text(this.returnValue); });

$('#toggle-panel').on('click', () => {
  const $panel = $('#panel');
  if ($panel.length) $panel.fadeOut(300, () => $panel.remove());
  else $('<div id="panel" class="panel">').hide().appendTo('#panel-section').fadeIn(300);
});

$('#ce').prop('data', { step: 2 }).on('countchange', (e) => $('#ce-total').text(e.originalEvent.detail));
$('#ce-step').on('click', () => $('#ce').prop('data', { step: 5 }));
$('#raw').html('<b data-raw="1">raw</b><td>cell</td>');
let cols = 2;
$('#more-cols').on('click', () => { cols++; $('#grid').css('--cols', cols); $('#circle').attr('r', cols * 5); });
new ResizeObserver(([entry]) => $('#cell-width').text(Math.round(entry.contentRect.width))).observe($('#cell')[0]);
new IntersectionObserver((entries) => { if (entries.at(-1).isIntersecting) $('#foot').text('seen'); }).observe($('#foot')[0]);
