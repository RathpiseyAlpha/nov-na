// The front page: one search over every place, the list of places, and the door into each map.
// It reads places/index.json and knows no place by name, so a new place is a new folder, not new code.
import { NAME, W } from './words.js';
import { icon, has } from './engine/icons.js';

const $ = (id) => document.getElementById(id), root = document.documentElement;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const COLOR = { building: '--deep', food: '--food', toilet: '--toilet', office: '--office', parking: '--parking', sport: '--sport', gate: '--deep' };
const EXTRA = { building: 'building', food: 'eat lunch canteen cafe coffee restaurant food', toilet: 'toilet toilets wc restroom bathroom', office: 'office', parking: 'parking car motorcycle park', sport: 'sport football', gate: 'entrance gate door' };
const keep = { get: () => { try { return localStorage.getItem('guide.lang'); } catch { return null; } }, set: (v) => { try { localStorage.setItem('guide.lang', v); } catch { /* private window */ } } };
const night = matchMedia('(prefers-color-scheme: dark)'), isDark = () => (root.dataset.theme ? root.dataset.theme === 'dark' : night.matches), light = () => (isDark() ? 'evening' : 'day');

let lang = keep.get() === 'km' ? 'km' : 'en', w = W[lang], places = [], kind = 'all', hits = [], at = -1, map = null, mapOf = null, opener = null, top = 0, ticket = 0;
const say = (o) => (o && (o[lang] || o.en)) || '', named = (f) => (lang === 'km' && f.km) || f.en;
const pic = (p, n) => `places/${p.id}/pictures/${n}-${light()}.webp`, img = (p, n, alt = '', lazy = true) => `<img src="${pic(p, n)}" data-pic="${esc(p.id)}/${n}" alt="${esc(alt)}"${lazy ? ' loading="lazy"' : ''}>`;
const near = (p, goal) => `#${p.id}${goal ? '-' + goal.toLowerCase() : ''}`;

// ---- the picture at the top: an example town with five kinds of places. The blue line stays inside one of them, because each map ends at its own street
let scene = null, shape = '';
function drawStage() {
  const tall = innerWidth < 600, now = tall + lang; if (!scene || now === shape) return; shape = now;
  const n = tall ? 'tall' : 'wide', h = scene[n], [W0, H0] = h.size, at = ([x, y]) => `style="left:${x}%;top:${y}%"`, d = 'M' + h.line.map(([x, y]) => `${(x * W0 / 100).toFixed(1)} ${(y * H0 / 100).toFixed(1)}`).join('L');
  $('stage').innerHTML = `<div class="shot" style="--ar:${W0 / H0}"><img src="pictures/hero-${n}-${light()}.webp" data-pic="/hero-${n}" alt=""></div><div class="veil"></div><div class="shot" style="--ar:${W0 / H0}"><svg viewBox="0 0 ${W0} ${H0}"><path class="edge" pathLength="1" d="${d}"/><path class="way" pathLength="1" d="${d}"/></svg>
    ${Object.entries(h.labels).filter(([k]) => k !== 'goal').map(([k, p]) => `<div class="tag" ${at(p)}>${esc(w.kind[k])}</div>`).join('')}<div class="gate" ${at(h.line[0])}>${esc(w.start)}</div><div class="mark" ${at(h.labels.goal)}><b>${esc(w.goal)}</b></div></div>`;
}
const door = (p) => { const [W0, H0] = p.hero[innerWidth < 600 ? 'tall' : 'wide'].size; return `<div class="shot" style="--ar:${W0 / H0}"><img src="places/${p.id}/pictures/${innerWidth < 600 ? 'hero-tall' : 'hero-wide'}-day.webp" alt=""></div>`; };   // the opening screen shows the place itself, by day like the map behind it

// ---- the places: the same card for one place or for many. A single one lies on its side and fills the row
function drawPlaces() {
  const n = places.length, kinds = [...new Set(places.map((p) => p.kind))], show = places.filter((p) => kind === 'all' || p.kind === kind);
  const inside = (p) => [...new Set(p.find.map((f) => f.kind))].map((k) => w.things[k]).filter(Boolean), list = (p) => { const t = inside(p); return lang === 'en' ? t.map((x, i) => (i ? x.toLowerCase() : x)).join(', ') : t.join(' '); };
  $('places').innerHTML = `<h2>${esc(w.places)}</h2><p class="count" role="status">${esc(n === 1 ? w.one : kind === 'all' ? w.many(n) : w.some(show.length))}</p>${kinds.length > 1 ? `<div class="kinds">${['all', ...kinds].map((k) => `<button type="button" data-kind="${esc(k)}" aria-pressed="${k === kind}">${esc(k === 'all' ? w.all : w.kinds[k] || w.kinds.other)}</button>`).join('')}</div>` : ''}
    <ul class="many${n === 1 ? ' single' : ''}">${show.map((p) => `<li><button type="button" data-go="${near(p)}"><span class="pic">${img(p, 'card')}</span><span class="about"><b>${esc(say(p.name))}</b><small>${esc(w.kind[p.kind] || w.kind.other)}, ${esc(say(p.city))}</small>${n === 1 ? `<span class="inside"><strong>${esc(w.find)}</strong>${esc(list(p))}</span><span class="btn main">${esc(w.open)}</span>` : ''}</span></button></li>`).join('')}</ul>`;
}

function draw() {
  w = W[lang]; root.lang = lang; document.title = NAME; document.querySelectorAll('[data-name]').forEach((e) => { e.textContent = NAME; });
  document.querySelectorAll('[data-w]').forEach((e) => { e.textContent = w[e.dataset.w]; });
  $('tongue').textContent = w.other; $('tongue').lang = lang === 'en' ? 'km' : 'en'; $('find-any').placeholder = w.hint; $('wipe').setAttribute('aria-label', w.clear); $('found').setAttribute('aria-label', w.results); $('glass').innerHTML = icon('search'); $('wipe').innerHTML = icon('x');
  $('walkthrough').innerHTML = w.s.map(([h, p], i) => `<li><div class="pic"><img src="pictures/step-${i + 1}-evening.webp" alt="" loading="lazy"></div><h3>${esc(h)}</h3><p>${esc(p)}</p></li>`).join('');
  if (!places.length) return;
  $('nowopen').innerHTML = `<span>${esc(w.open1)}</span>${places.slice(0, 3).map((p) => `<button type="button" data-go="${near(p)}">${esc(say(p.name))}</button>`).join('')}${places.length > 3 ? `<a href="#places">${esc(w.some(places.length))}</a>` : ''}`;
  const from = places.map((p) => `<p><b>${esc(p.short || say(p.name))}.</b> ${esc(say(p.credit)).replace('OpenStreetMap contributors', '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>')}</p>`).join('');
  $('sources').innerHTML = places.length > 3 ? `<details><summary>${esc(w.credits)}</summary>${from}</details>` : from;
  drawStage(); drawPlaces();
}
const setLang = (l) => { lang = l; keep.set(l); draw(); search(); };
const repaint = () => document.querySelectorAll('[data-pic]').forEach((e) => { const [id, n] = e.dataset.pic.split('/'), s = id ? pic({ id }, n) : `pictures/${n}-${light()}.webp`; if (!e.src.endsWith(s)) e.src = s; });

const sort = (k) => [W.en, W.km].map((x) => `${x.kind[k] || x.kind.other} ${x.kinds[k] || x.kinds.other}`).join(' ').toLowerCase();   // the words for a kind of place
const names = (p) => `${p.name.en} ${p.name.km} ${p.short || ''} ${p.also || ''}`.toLowerCase();   // also: other names people use for it
// ---- search over every place and everything in it
function search() {
  const q = $('find-any').value.trim().toLowerCase(), words = q.split(/\s+/); $('wipe').hidden = !q; at = -1; hits = [];
  if (q) for (const p of places) {
    const own = names(p), town = `${p.city.en} ${p.city.km}`.toLowerCase();
    const near1 = (text) => words.every((x) => has(text, x));
    if (near1(`${own} ${town} ${sort(p.kind)}`)) hits.push({ p, score: 50 + (p.short || '').toLowerCase().startsWith(q) * 40 + ((p.short || '').toLowerCase() === q) * 60 });
    for (const f of p.find) {
      const name = `${f.en} ${f.km || ''}`.toLowerCase(), about = `${name} ${f.sub || ''} ${EXTRA[f.kind] || ''} ${W.km.things[f.kind] || ''}`.toLowerCase();
      if (!words.some((x) => has(about, x)) || !near1(`${about} ${own}`)) continue;
      hits.push({ p, f, score: ((f.letter || '').toLowerCase() === q) * 100 + name.startsWith(q) * 45 + name.split(/\s+/).some((x) => x === words[words.length - 1]) * 30 + near1(name) * 20 });
    }
  }
  hits.sort((a, b) => b.score - a.score);
  if (places.length > 1) { const seen = {}, own = (p) => words.some((x) => has(names(p), x)); hits = hits.filter((h) => !h.f || own(h.p) || (seen[h.p.id] = (seen[h.p.id] || 0) + 1) < 3); }   // “toilets” shows two from each place, not six from one
  hits = hits.slice(0, innerHeight < 760 ? 5 : 6);
  $('found').innerHTML = hits.map((h, i) => `<li role="option" id="hit-${i}" aria-selected="false" data-i="${i}"><i style="--k:var(${h.f ? COLOR[h.f.kind] || '--deep' : '--deep'})">${h.f && h.f.kind === 'building' ? esc(h.f.letter) : icon(h.f ? h.f.kind : 'building')}</i><span><b>${esc(h.f ? named(h.f) : say(h.p.name))}</b><small>${esc(h.f ? h.p.short || say(h.p.name) : say(h.p.city))}${h.f && h.f.sub && lang === 'en' ? `: ${esc(h.f.sub)}` : ''}</small></span></li>`).join('');
  $('found').hidden = !hits.length; $('nothing').hidden = !q || !!hits.length; $('nothing').innerHTML = q && !hits.length ? `<b>${esc(Object.keys(w.kinds).some((k) => q.length > 2 && sort(k).split(' ').some((x) => x.startsWith(q))) ? w.notyet : w.none($('find-any').value.trim()))}</b>${esc(w.tip)}` : '';
  showList(!!q);
}
const showList = (v) => { $('foundbox').hidden = !v; $('find-any').setAttribute('aria-expanded', v && !!hits.length); if (!v) $('find-any').removeAttribute('aria-activedescendant'); };
const mark = (i) => { at = (i + hits.length) % hits.length; [...$('found').children].forEach((e, k) => e.setAttribute('aria-selected', k === at)); $('find-any').setAttribute('aria-activedescendant', `hit-${at}`); };
const take = (h) => { if (h) { showList(false); $('find-any').value = ''; $('wipe').hidden = true; go(near(h.p, h.f && h.f.id), $('find-any')); } };
$('find-any').oninput = search; $('find-any').onfocus = () => { if ($('find-any').value.trim()) showList(true); };
$('find-any').onkeydown = (e) => {
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && hits.length) { e.preventDefault(); showList(true); mark(e.key === 'ArrowDown' ? at + 1 : at < 0 ? -1 : at - 1); }
  else if (e.key === 'Enter') { e.preventDefault(); take(hits[Math.max(0, at)]); } else if (e.key === 'Escape') showList(false);
};
$('found').onclick = (e) => { const li = e.target.closest('[data-i]'); if (li) take(hits[+li.dataset.i]); };
$('wipe').onclick = () => { $('find-any').value = ''; search(); $('find-any').focus(); };
document.addEventListener('pointerdown', (e) => { if (!$('finder').contains(e.target)) showList(false); });
$('finder').addEventListener('focusout', (e) => { if (e.relatedTarget && !$('finder').contains(e.relatedTarget)) showList(false); });

// ---- into a map and back. The address is #place or #place-goal, so a link can point at one building
function go(hash, from) { opener = from || null; if (location.hash === hash) route(); else location.hash = hash; }
$('front').addEventListener('click', (e) => {
  const b = e.target.closest('[data-go]'); if (b) return go(b.dataset.go, b);
  const k = e.target.closest('[data-kind]'); if (k) { kind = k.dataset.kind; drawPlaces(); $('places').querySelector(`[data-kind="${kind}"]`).focus(); }
});
$('tongue').onclick = () => setLang(lang === 'en' ? 'km' : 'en');
function read() { const h = decodeURIComponent(location.hash.slice(1)).toLowerCase(), i = h.indexOf('-'), id = i < 0 ? h : h.slice(0, i), p = places.find((x) => x.id === id); return p && { p, goal: i < 0 ? '' : h.slice(i + 1) }; }
const leave = () => { if (opener) history.back(); else location.hash = '#top'; };
const cover = (v) => { if (v) { $('opening').hidden = false; $('opening').classList.remove('gone'); } else { $('opening').classList.add('gone'); setTimeout(() => { if ($('opening').classList.contains('gone')) $('opening').hidden = true; }, 600); } };
async function route() {
  const to = read(), mine = ++ticket;
  if (!to) {
    if ($('app').hidden && $('opening').hidden) return;
    if (map) map.show(false); $('app').hidden = true; $('opening').hidden = true; $('front').hidden = false; document.title = NAME;
    if (!['#places', '#how'].includes(location.hash)) scrollTo({ top, behavior: 'instant' }); if (opener && opener.isConnected) opener.focus({ preventScroll: true }); opener = null; return;
  }
  const { p, goal } = to; if (!$('front').hidden) top = scrollY; document.title = `${p.short || say(p.name)} | ${NAME}`;
  if (map && mapOf === p.id) { $('app').hidden = false; $('front').hidden = true; map.show(true); map.setLang(lang); map.go(goal); $('back').focus({ preventScroll: true }); return; }
  const o = $('opening'), box = o.querySelector('.say'), bar = o.querySelector('.bar'); o.querySelector('.stage').innerHTML = door(p); cover(true); $('front').hidden = true;
  box.querySelector('b').textContent = w.opening(p.short || say(p.name)); box.querySelector('span').textContent = w.once; bar.hidden = false; bar.firstChild.style.width = '12%'; box.querySelector('.acts').hidden = true;
  try {
    if (map) { map.show(false); if (map.model) map.model.renderer.dispose(); map = null; }
    const { openMap } = await import('./map.js'); if (mine !== ticket) return; bar.firstChild.style.width = '45%'; $('app').hidden = false; await new Promise((r) => setTimeout(r, 40));
    const m = await openMap($('app'), p, { lang, goal, onBack: leave, onLang: (l) => { if (l !== lang) { lang = l; keep.set(l); draw(); } }, onReady: () => { bar.firstChild.style.width = '100%'; if (mine === ticket) cover(false); } });
    map = m; mapOf = p.id; if (mine !== ticket) { m.show(false); route(); return; } $('back').focus({ preventScroll: true });
  } catch (err) {
    console.warn('The map did not open:', err.message); if (mine !== ticket) return; map = mapOf = null; $('app').hidden = true; $('app').textContent = '';
    box.querySelector('b').textContent = w.failed; box.querySelector('span').textContent = w.again; bar.hidden = true; box.querySelector('.acts').hidden = false; $('retry').textContent = w.retry; $('leave').textContent = w.back; $('retry').focus();
  }
}
$('retry').onclick = () => route(); $('leave').onclick = leave;
addEventListener('hashchange', route); addEventListener('resize', drawStage); night.addEventListener('change', repaint); new MutationObserver(repaint).observe(root, { attributes: true, attributeFilter: ['data-theme'] });

history.scrollRestoration = 'manual';
draw();
try {
  fetch('pictures/scene.json').then((r) => r.json()).then((v) => { scene = v; drawStage(); }).catch((e) => console.warn('pictures/scene.json:', e.message));
  const r = await fetch('places/index.json'); if (!r.ok) throw new Error(r.status); places = await r.json(); draw(); await route(); if (['#places', '#how'].includes(location.hash)) $(location.hash.slice(1)).scrollIntoView();
} catch (e) { console.warn('places/index.json:', e.message); $('places').innerHTML = `<h2>${esc(w.places)}</h2><p class="count">${esc(w.broken)}</p>`; }
window.guide = { get map() { return map; }, get places() { return places; }, set places(v) { places = v; shape = ''; draw(); }, setLang, route };
root.dataset.ready = '1';
