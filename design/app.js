// The map's interface: search, route card, floors, pins and controls. English and Khmer.
import { makePaths } from './path.js';
import { icon } from './icons.js';

const $ = (id) => document.getElementById(id);
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

document.querySelectorAll('[data-i]').forEach((e) => { e.innerHTML = icon(e.dataset.i) + e.innerHTML; });

const T = {
  en: { where: 'Where do you want to go?', from: 'Start from', min: 'min', m: 'm', walk: 'Preview the walk', stop: 'Stop', whole: 'Whole route', clear: 'Choose another place', prev: 'Previous step', next: 'Next step', floors: 'Floors', out: 'Outside', none: 'Nothing found. Try a building letter, “canteen” or “toilet”.', sample: 'Rooms are a sample, not the real plan of Building H.', made: 'Sample room: these indoor directions are not real yet.', noway: 'No open path to this place. Try another entrance.', day: 'Day', evening: 'Evening', city: 'City in colour',
    kinds: { building: 'Buildings', room: 'Rooms', food: 'Food', toilet: 'Toilets', office: 'Offices', parking: 'Parking', sport: 'Sport', gate: 'Entrances' }, room: (r) => `Room ${r}`, inside: (b, f) => `${b}, ${f ? `floor ${f}` : 'ground floor'}`,
    straight: (m) => `Go straight for ${m}\u00a0m`, turn: (d, n, m) => `Turn ${d}${n ? ` at ${n}` : ''}, then walk ${m}\u00a0m`, up: (b, f) => (f ? `Go into ${b} and take the stairs to floor ${f}` : `Go into ${b}`), door: (r, n) => `Room ${r} is the ${['first', 'second', 'third', 'fourth'][n - 1]} door on the right`, there: (n) => `You are at ${n}`, stairs: 'Stairs' },
  km: { where: 'ចង់ទៅណា?', from: 'ចាប់ផ្ដើមពី', min: 'នាទី', m: 'ម៉ែត្រ', walk: 'សាកដើរមើល', stop: 'ឈប់', whole: 'ផ្លូវទាំងមូល', clear: 'ជ្រើសកន្លែងផ្សេង', prev: 'ជំហានមុន', next: 'ជំហានបន្ទាប់', floors: 'ជាន់', out: 'ខាងក្រៅ', none: 'រកមិនឃើញទេ។ សាកវាយអក្សរអគារ ឬ «អាហារដ្ឋាន»។', sample: 'បន្ទប់ទាំងនេះជាគំរូ មិនមែនប្លង់ពិតរបស់អគារ H ទេ។', made: 'បន្ទប់គំរូ៖ ការណែនាំក្នុងអគារមិនទាន់ពិតទេ។', noway: 'គ្មានផ្លូវទៅកន្លែងនេះទេ។ សាកច្រកចូលផ្សេង។', day: 'ថ្ងៃ', evening: 'ល្ងាច', city: 'ទីក្រុងពណ៌',
    kinds: { building: 'អគារ', room: 'បន្ទប់', food: 'អាហារ', toilet: 'បង្គន់', office: 'ការិយាល័យ', parking: 'ចំណត', sport: 'កីឡា', gate: 'ច្រកចូល' }, room: (r) => `បន្ទប់ ${r}`, inside: (b, f) => `${b} ${f ? `ជាន់ទី ${f}` : 'ជាន់ផ្ទាល់ដី'}`,
    straight: (m) => `ដើរត្រង់ ${m} ម៉ែត្រ`, turn: (d, n, m) => `បត់${d === 'left' ? 'ឆ្វេង' : 'ស្ដាំ'}${n ? `នៅ ${n}` : ''} រួចដើរ ${m} ម៉ែត្រ`, up: (b, f) => (f ? `ចូល${b} រួចឡើងជណ្ដើរទៅជាន់ទី ${f}` : `ចូល${b}`), door: (r, n) => `បន្ទប់ ${r} គឺទ្វារទី ${n} នៅខាងស្ដាំ`, there: (n) => `ដល់ ${n} ហើយ`, stairs: 'ជណ្ដើរ' },
};
let lang = 'en', t = T.en;
const nameOf = (o) => (lang === 'km' && o.km) || o.name;

const data = await fetch('data/campus.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(() => null);
if (!data) { $('wait').innerHTML = '<b>The campus map did not load</b><span>Check the connection and reload the page. The design system below still works.</span>'; $('panel').hidden = true; document.querySelectorAll('.only3d').forEach((x) => { x.hidden = true; }); throw new Error('campus.json did not load'); }
const paths = makePaths(data);

// ---- everything a person can look for
const DOOR = [-124.4, 42.4];
const spots = [
  ...data.buildings.filter((b) => b.name).map((b) => ({ id: b.id, kind: b.id[0] === 'M' ? 'food' : 'building', letter: b.letter || b.id, name: b.name, km: b.km, sub: b.sub, building: b, shape: b.p, door: b.id === 'H' ? DOOR : null })),
  ...data.places.map((p) => ({ ...p, sub: p.note })),
];
const buildingH = spots.find((s) => s.id === 'H');
for (let f = 0; f < 4; f++) for (let i = 1; i <= 4; i++) spots.push({ id: `H-${f}0${i}`, kind: 'room', code: `H-${f}0${i}`, floor: f, nth: i, building: buildingH.building, shape: buildingH.shape, door: DOOR, get name() { return T.en.room(this.code); }, get km() { return T.km.room(this.code); } });
const LETTERS = spots.filter((s) => s.kind === 'building').sort((a, b) => a.letter.localeCompare(b.letter));

let model = null, dest = null, from = 'east', trip = null, step = 0, steps = [], kind = 'building', open = false, light = 'day';

// ---- the map, or a flat plan when 3D is not available
let ROOMS = null, roomCentre = null, NORTH = 0;
try {
  if (location.hash === '#no-3d') throw new Error('flat plan asked for');
  const lib = await import('./model.js');
  ROOMS = lib.ROOMS; NORTH = lib.NORTH; roomCentre = lib.roomCentre;
  await Promise.race([document.fonts.load('700 40px "Kantumruy Pro"', 'A'), new Promise((r) => setTimeout(r, 2500))]);
  await new Promise((r) => setTimeout(r, 30));
  model = lib.createModel($('map'), data, { small: innerWidth < 768 || (navigator.hardwareConcurrency || 8) <= 4, reduced: REDUCED });
} catch (e) { console.warn('3D is off:', e.message); $('map').hidden = true; $('plan').hidden = false; document.querySelectorAll('.only3d').forEach((x) => { x.hidden = true; }); }

const phone = () => innerWidth < 768;
let area = { W: 1, H: 1, L: 0, B: 1, busy: [] };   // read once per layout, never while drawing
function size() {
  const sheet = $('panel').offsetHeight; document.documentElement.style.setProperty('--sheet', sheet + 'px');
  if (!model) return;
  const A = $('app').getBoundingClientRect(), W = $('app').clientWidth, H = $('app').clientHeight;
  area = { W, H, L: phone() ? 0 : 372, B: phone() ? H - sheet : H, busy: [...document.querySelectorAll('#app .set, .credit')].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left - A.left, r.top - A.top, r.right - A.left, r.bottom - A.top]) };
  model.resize(W, H, phone() ? { l: 0, r: 0, t: 40, b: sheet } : { l: 364, r: 62, t: 20, b: 20 });
}

// ---- pins: placed with transforms only; their sizes are read once, not on every frame
const COLORS = { food: '--food', toilet: '--toilet', office: '--office', parking: '--parking', sport: '--sport', gate: '--gate' };
const pins = [];
function buildPins() {
  $('pins').textContent = ''; pins.length = 0;
  const add = (o, html, cls, rank, p, z) => { const b = document.createElement(cls === 'pin room' ? 'div' : 'button'); b.className = cls; if (b.type) { b.type = 'button'; b.setAttribute('aria-label', nameOf(o)); b.onclick = () => choose(o); } b.innerHTML = html; $('pins').append(b); pins.push({ el: b, o, rank, p, z, goal: cls.includes('goal'), room: cls.includes('room'), flip: false }); };
  const floor = trip && trip.floor;
  if (floor !== null && floor !== undefined && ROOMS) {
    for (let i = 1; i <= 4; i++) { const c = roomCentre(4 - i), code = `H-${floor}0${i}`; add({ name: code }, `<span>${code}</span>`, 'pin room' + (dest && dest.code === code ? ' sel' : ''), dest && dest.code === code ? 0 : 1, c, model.levelY(floor) + 2.4); }
    add({ name: t.stairs }, `<span>${esc(t.stairs)}</span>`, 'pin room', 1, [ROOMS.stairs[0], ROOMS.stairs[1] + 2], model.levelY(floor) + 2.4);
  } else {
    if (dest) { const b = dest.building, c = b ? b.letterAt || b.p[0] : dest.p; add(dest, `<span>${esc(nameOf(dest))}</span>`, 'pin goal', 0, [c[0], c[1]], b ? (b.height || 6) + 1.5 : 1.5); }
    const start = spots.find((s) => s.id === from);
    for (const s of data.places) { if (dest && s.id === dest.id) continue; const wanted = open && kind === s.kind, isStart = s.id === start.id; if (!wanted && !isStart && !['gate', 'food', 'toilet', 'parking'].includes(s.kind)) continue; const o = spots.find((q) => q.id === s.id), label = s.kind === 'gate' || wanted || isStart; add(o, `<i style="--k:var(${COLORS[s.kind]})">${icon(s.kind)}</i>${label ? `<span>${esc(nameOf(o))}</span>` : ''}`, 'pin', isStart ? 1 : wanted ? 2 : s.kind === 'gate' ? 3 : 4, s.p, ['toilet', 'office'].includes(s.kind) ? 12 : 3); }
    for (const s of spots) if (s.kind === 'food' && s.building && s !== dest) add(s, `<i style="--k:var(--food)">${icon('food')}</i>${open && kind === 'food' ? `<span>${esc(nameOf(s))}</span>` : ''}`, 'pin', 2, s.building.letterAt || s.building.p[0], 7);
  }
  pins.sort((a, b) => a.rank - b.rank); for (const p of pins) { p.w = p.el.offsetWidth; p.h = p.el.offsetHeight; }
}
function placePins(az) {
  const { W, L, B } = area, put = [...area.busy];
  for (const p of pins) {
    const s = model.project(p.p[0], p.p[1], p.z), y = Math.round(s.y - (p.goal ? p.h : p.h / 2)), mid = p.goal || p.room;
    let x = 0, box = null; const fits = (left) => { x = Math.round(left); box = [x - 3, y - 3, x + p.w + 3, y + p.h + 3]; return box[2] < W - 4 && box[0] > L && box[1] > 4 && box[3] < B && !put.some((q) => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1]); };
    let ok = s.ok && !model.walking && fits(s.x - (mid ? p.w / 2 : 14)), flip = false;
    if (!ok && s.ok && !model.walking && !mid && p.w > 40) ok = flip = fits(s.x - p.w + 14);   // no room on the right: the name goes on the left
    p.box = ok ? box : null; if (ok) { put.push(box); if (flip !== p.flip) { p.flip = flip; p.el.style.flexDirection = flip ? 'row-reverse' : ''; } p.el.style.transform = `translate(${x}px,${y}px)`; } p.el.style.visibility = ok ? 'visible' : 'hidden';
  }
  $('needle').style.transform = `rotate(${az + NORTH}rad)`;
}

// ---- the route in words
function makeSteps() {
  if (!trip.route) return [];
  const r5 = (m) => (m > 20 ? Math.round(m / 5) * 5 : Math.max(2, Math.round(m)));
  const list = paths.legs(trip.route, dest).filter((l, i, a) => l.m > 9 || i === a.length - 1 || i === 0).map((l, i) => ({ icon: i ? l.turn : 'straight', text: i && l.turn !== 'straight' ? t.turn(l.turn, l.near ? nameOf(l.near) : '', r5(l.m)) : t.straight(r5(l.m)), a: l.from, b: l.to }));
  if (dest.kind === 'room') list.push({ icon: 'stairs', text: t.up(nameOf(buildingH), dest.floor), enter: true }, { icon: 'room', text: t.door(dest.code, dest.nth), floor: dest.floor });
  else list.push({ icon: 'pin', text: t.there(nameOf(dest)), end: true });
  return list;
}
function choose(o, { move = true } = {}) {
  model && model.stop(); dest = o; open = false; step = 0;
  const start = spots.find((s) => s.id === from); trip = { route: paths.route(start.p, o), floor: null };
  steps = makeSteps();
  if (model) {
    let inner = null;
    if (o.kind === 'room') { const z = model.levelY(o.floor) + .1, door = ROOMS.cuts[5 - o.nth] - 1.2, line = [[ROOMS.stairs[0], 50.6], [ROOMS.stairs[0], 45], [door, 45], [door, 49]]; inner = paths.round(line.map((q) => [...q])).map((q) => [q[0], q[1], z]); }
    model.setFloor(null); model.setGoal(o.building || null); model.setRoute(trip.route ? trip.route.points : null, inner);
  } else drawPlan();
  draw(); if (model && move) model.fly(trip.route ? model.views.route() : model.views.campus());
}
function goStep(i) {
  model && model.stop(); step = Math.max(0, Math.min(steps.length - 1, i)); const s = steps[step];
  if (model) { if (s.floor !== undefined) showFloor(s.floor); else { if (trip.floor !== null) showFloor(null, false); model.wake(9); model.fly(s.a ? model.views.leg(s.a, s.b) : dest.building ? model.views.building(dest.building) : model.views.leg(steps[Math.max(0, step - 1)].a, dest.p)); } }
  draw();
}
function showFloor(f, move = true) { trip.floor = f; model.setFloor(f, dest && dest.kind === 'room' && dest.floor === f ? 4 - dest.nth : -1); model.wake(9); if (move) model.fly(f === null ? model.views.building(buildingH.building) : model.views.floor(f)); draw(); }

// ---- drawing the panel
function draw() {
  t = T[lang]; const p = $('panel'); p.lang = lang; $('q').placeholder = t.where; $('q').setAttribute('aria-label', t.where); $('lang').textContent = lang === 'en' ? 'ខ្មែរ' : 'English'; $('lang').lang = lang === 'en' ? 'km' : 'en';
  $('clear').hidden = !(dest && !open) && !$('q').value; $('clear').setAttribute('aria-label', t.clear); if (!open) $('q').value = dest ? nameOf(dest) : '';
  $('find').hidden = !open; $('trip').hidden = open || !trip;
  if (open) {
    const q = $('q').value.trim().toLowerCase();
    $('kinds').hidden = !!q; $('kinds').innerHTML = ['building', 'room', 'food', 'toilet', 'office', 'parking', 'sport', 'gate'].map((k) => `<button type="button" data-k="${k}" aria-pressed="${k === kind}">${icon(k)}${esc(t.kinds[k])}</button>`).join('');
    const words = (s) => `${s.name} ${s.km || ''} ${s.sub || ''} ${T.en.kinds[s.kind]} ${T.km.kinds[s.kind]} ${s.letter ? 'building ' + s.letter : ''} ${s.kind === 'toilet' ? 'wc restroom bathroom' : ''} ${s.kind === 'food' ? 'eat lunch canteen cafe coffee restaurant' : ''}`.toLowerCase();
    const hit = q ? spots.filter((s) => q.split(/\s+/).every((w) => words(s).includes(w))).sort((a, b) => (b.name.toLowerCase().includes(q) - a.name.toLowerCase().includes(q)) || ((b.letter || '').toLowerCase() === q) - ((a.letter || '').toLowerCase() === q)).slice(0, 6) : spots.filter((s) => s.kind === kind);
    const tile = !q && ['building', 'room'].includes(kind);
    $('list').className = tile ? `tiles ${kind}s` : 'rows';
    $('list').innerHTML = tile ? (kind === 'building' ? LETTERS : hit).map((s) => `<li><button type="button" data-id="${s.id}" aria-label="${esc(nameOf(s))}" title="${esc(nameOf(s))}" style="width:100%">${esc(s.code || s.letter)}</button></li>`).join('')
      : hit.map((s) => `<li><button type="button" data-id="${s.id}"><i style="--k:var(${COLORS[s.kind] || '--deep'})">${s.letter && s.kind === 'building' ? s.letter : icon(s.kind)}</i><span><b>${esc(nameOf(s))}</b>${s.sub || s.kind === 'room' ? `<small>${esc(s.kind === 'room' ? t.inside(nameOf(buildingH), s.floor) : s.sub)}</small>` : ''}</span></button></li>`).join('');
    $('note').hidden = !(hit.length === 0 || (!q && kind === 'room')); $('note').textContent = hit.length ? t.sample : t.none;
  } else if (trip) {
    const r = trip.route, inside = dest.kind === 'room' ? 1 : 0;
    $('time').textContent = r ? `${Math.max(1, Math.round(r.metres / 75) + inside)} ${t.min}` : '–'; $('dist').textContent = r ? `${r.metres} ${t.m}${dest.kind === 'room' ? ' · ' + t.inside(nameOf(buildingH), dest.floor) : dest.sub && lang === 'en' ? ' · ' + dest.sub : ''}` : '';
    $('steps').innerHTML = steps.map((s, i) => `<li class="${i === step ? 'on' : ''}"><button type="button" data-s="${i}" ${i === step ? 'aria-current="step"' : ''}><i>${icon(s.icon)}</i><span>${esc(s.text)}</span></button></li>`).join('');
    $('made').hidden = dest.kind !== 'room'; $('made').textContent = t.made; $('trouble').hidden = !!r; $('trouble').textContent = t.noway; $('acts').hidden = !r || !model; $('prev').disabled = step === 0; $('next').disabled = step >= steps.length - 1; $('prev').setAttribute('aria-label', t.prev); $('next').setAttribute('aria-label', t.next);
    $('walk').innerHTML = model && model.walking ? icon('stop') + esc(t.stop) : icon('play') + esc(t.walk); $('whole').innerHTML = icon('whole') + esc(t.whole);
  }
  $('fromLabel').textContent = t.from; $('from').innerHTML = spots.filter((s) => s.kind === 'gate').map((s) => `<option value="${s.id}" ${s.id === from ? 'selected' : ''}>${esc(nameOf(s))}</option>`).join('');
  const isH = !open && dest && dest.building && dest.building.id === 'H' && model; $('floors').hidden = !isH;
  if (isH) $('floors').innerHTML = [3, 2, 1, 0].map((f) => `<button type="button" data-f="${f}" aria-pressed="${trip.floor === f}" aria-label="${esc(t.inside(nameOf(buildingH), f))}">${f || 'G'}</button>`).join('') + `<button type="button" data-f="x" aria-pressed="${trip.floor === null}" aria-label="${esc(t.out)}" title="${esc(t.out)}">${icon('roof')}</button>`;
  const L = $('light'); L.innerHTML = icon(light === 'day' ? 'moon' : 'sun') + `<span>${esc(light === 'day' ? t.evening : t.day)}</span>`; L.setAttribute('aria-label', light === 'day' ? t.evening : t.day); $('city').innerHTML = icon('city') + `<span>${esc(t.city)}</span>`; $('city').setAttribute('aria-label', t.city);
  size(); if (model) { buildPins(); model.draw(); }
}

// ---- flat plan: the same route without 3D
export function planSVG(route, to) {
  const P = (p) => p.map(([x, y]) => `${x},${-y}`).join(' '), ink = '#14262d', roofs = { red: '#d98c88', rust: '#c48d79', white: '#ffffff', terrace: '#e3bda5', steel: '#c3c9cb', blue: '#cfdfee', dark: '#8b959b', grey: '#cfcac1', green: '#9fc4b1' }, G = data.ground;
  const mid = (b) => b.letterAt || [(Math.min(...b.p.map((q) => q[0])) + Math.max(...b.p.map((q) => q[0]))) / 2, (Math.min(...b.p.map((q) => q[1])) + Math.max(...b.p.map((q) => q[1]))) / 2];
  return `<svg viewBox="-205 -106 400 212" role="img" aria-label="Flat plan of the campus${to ? ' with the route to ' + esc(to.name) : ''}" font-family="Kantumruy Pro, sans-serif"><polygon points="${P(data.campus)}" fill="#e9e4da"/>${G.lawn.map((p) => `<polygon points="${P(p)}" fill="#c4d3a8"/>`).join('')}${G.lot.map((p) => `<polygon points="${P(p)}" fill="#d9d3c7"/>`).join('')}<polygon points="${P(G.pitch)}" fill="#8fb27e"/><polygon points="${P(G.basin)}" fill="#8cb3aa"/>${data.roads.map((r) => `<polyline points="${P(r.p)}" fill="none" stroke="${r.k === 'road' ? '#b9bcbc' : '#fbf6ea'}" stroke-width="${r.k === 'road' ? 5 : 2.4}"/>`).join('')}${data.trees.map(([x, y, r]) => `<circle cx="${x}" cy="${-y}" r="${r * .8}" fill="#9db67c" opacity=".55"/>`).join('')}${data.buildings.map((b) => [b.p, b.p2].filter(Boolean).map((p) => `<polygon points="${P(p)}" fill="${to && to.building === b ? '#ffb800' : roofs[b.roof]}" stroke="${ink}" stroke-width=".5"/>`).join('')).join('')}${route ? `<polyline points="${P(route.points)}" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><polyline points="${P(route.points)}" fill="none" stroke="#1f45ff" stroke-width="3.2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${route.points[0][0]}" cy="${-route.points[0][1]}" r="4" fill="#1f45ff" stroke="#fff" stroke-width="1.6"/>` : ''}${data.buildings.filter((b) => b.name).map((b) => { const c = mid(b); return `<text x="${c[0]}" y="${-c[1] + 3.6}" text-anchor="middle" font-size="10" font-weight="700" fill="${ink}">${b.letter || b.id}</text>`; }).join('')}</svg>`;
}
const drawPlan = () => { $('plan').innerHTML = planSVG(trip.route, dest); };

// ---- controls
const openList = () => { if (!open) { open = true; $('q').value = ''; draw(); } };
$('q').onfocus = $('q').onclick = openList;
$('q').oninput = () => { open = true; draw(); };
$('q').onkeydown = (e) => { if (e.key === 'Escape') { open = false; $('q').blur(); draw(); } if (e.key === 'Enter') { const b = $('list').querySelector('button'); if (b && $('q').value.trim()) { b.click(); $('q').blur(); } } };
$('clear').onclick = () => { $('q').value = ''; open = true; draw(); $('q').focus(); };
$('kinds').onclick = (e) => { const b = e.target.closest('[data-k]'); if (b) { kind = b.dataset.k; draw(); if (model) model.fly(model.views.campus()); $('kinds').querySelector(`[data-k=${kind}]`).focus(); } };
$('list').onclick = (e) => { const b = e.target.closest('[data-id]'); if (b) choose(spots.find((s) => s.id === b.dataset.id)); };
$('steps').onclick = (e) => { const b = e.target.closest('[data-s]'); if (b) goStep(+b.dataset.s); };
$('prev').onclick = () => goStep(step - 1); $('next').onclick = () => goStep(step + 1);
$('from').onchange = (e) => { from = e.target.value; if (dest) choose(dest); };
$('lang').onclick = () => { lang = lang === 'en' ? 'km' : 'en'; t = T[lang]; if (trip) steps = makeSteps(); draw(); };
if (model) {
  $('floors').onclick = (e) => { const b = e.target.closest('[data-f]'); if (b) showFloor(b.dataset.f === 'x' ? null : +b.dataset.f); };
  $('whole').onclick = () => { model.stop(); if (trip.floor !== null) showFloor(null, false); model.wake(9); model.fly(model.views.route()); };
  $('walk').onclick = () => {
    if (model.walking) { model.stop(); return; } if (trip.floor !== null) showFloor(null, false);
    if (REDUCED) { goStep(step >= steps.length - 1 ? 0 : step + 1); return; }
    const ends = []; let s = 0; steps.forEach((x) => { if (x.a) { s += Math.hypot(x.b[0] - x.a[0], x.b[1] - x.a[1]); ends.push(s); } }); const all = s;
    model.walk((d, total) => { const k = ends.findIndex((v) => (d / total) * all < v); if (k >= 0 && k !== step) { step = k; draw(); } }, (done) => { if (done) goStep(steps.length - 1); draw(); }); draw();
  };
  $('light').onclick = () => { light = light === 'day' ? 'evening' : 'day'; model.setLight(light); draw(); };
  $('city').onclick = () => { const on = $('city').getAttribute('aria-pressed') !== 'true'; $('city').setAttribute('aria-pressed', on); model.setCity(on); };
  $('in').onclick = () => model.zoom(.72); $('outz').onclick = () => model.zoom(1.38); $('north').onclick = () => model.north();
  $('flat').onclick = () => { model.stop(); if (trip.floor !== null) showFloor(null, false); model.wake(9); model.fly(model.look().tilt > .12 ? model.views.top() : model.views.route()); }; model.onDraw((az) => { $('flat').textContent = model.look().tilt > .12 ? '2D' : '3D'; placePins(az); });
  // the wheel scrolls the page; Ctrl and the wheel, or a click on the map first, zooms the map
  let live = false, quiet = 0; $('map').addEventListener('pointerdown', () => { live = true; }); $('app').addEventListener('pointerleave', () => { live = false; }); $('app').addEventListener('wheel', (e) => { if (!live && !e.ctrlKey) { e.stopImmediatePropagation(); $('wheel').hidden = false; clearTimeout(quiet); quiet = setTimeout(() => { $('wheel').hidden = true; }, 1400); } }, { capture: true, passive: true });
  $('map').addEventListener('contextmenu', (e) => e.preventDefault());
  // pins let every gesture through to the map; a tap is matched to a pin here, with at least 44 by 44 pixels to hit
  const pinAt = ([x, y]) => { const hit = pins.find((p) => p.box && !p.room && x >= Math.min(p.box[0], (p.box[0] + p.box[2]) / 2 - 22) - 2 && x <= Math.max(p.box[2], (p.box[0] + p.box[2]) / 2 + 22) + 2 && y >= Math.min(p.box[1], (p.box[1] + p.box[3]) / 2 - 22) && y <= Math.max(p.box[3], (p.box[1] + p.box[3]) / 2 + 22)); return hit ? hit.o : null; };
  let down = null; const at = (e) => { const r = $('map').getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  $('map').addEventListener('pointerdown', (e) => { down = at(e); }); $('map').addEventListener('pointerup', (e) => { const p = at(e); if (down && Math.hypot(p[0] - down[0], p[1] - down[1]) < 5) { const o = pinAt(p), b = o ? null : model.pick(...p); if (o) choose(o); else if (b) choose(spots.find((s) => s.building === b)); } down = null; });
  let last = 0; $('map').addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse' || e.buttons || performance.now() - last < 60) return; last = performance.now(); const p = at(e), o = pinAt(p), b = o ? null : model.pick(...p), n = o || b; model.setHover(b); $('map').classList.toggle('on', !!n); $('tip').hidden = !n; if (n) { $('tip').textContent = nameOf(n) + (n.sub && lang === 'en' ? ': ' + n.sub : ''); $('tip').style.transform = `translate(${Math.round(p[0] + 14)}px,${Math.round(p[1] + 14)}px)`; } });
  $('map').addEventListener('pointerleave', () => { model.setHover(null); $('tip').hidden = true; });
}
addEventListener('resize', () => { size(); if (model && trip) model.fly(trip.floor !== null ? model.views.floor(trip.floor) : model.views.route(), 0); });

const dark = () => (document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')) === 'dark';
if (model) { light = dark() ? 'evening' : 'day'; model.setLight(light); size(); model.fly(model.views.campus(), 0); }
choose(spots.find((s) => s.id === 'H-203'), { move: false });
if (model) { document.fonts.ready.then(() => { size(); buildPins(); model.fly(model.views.route(), REDUCED ? 0 : 1600); }); }
$('wait').classList.add('gone'); setTimeout(() => { $('wait').hidden = true; }, 450);

// ---- pictures for the design pages, from the same model
if (model) {
  const near = (v, frame, corners) => frame(corners([[44, -30], [166, 62]], 10), .55, .98, .8), M0 = {};
  const plain = ({ sun, hemi, renderer }) => { const k = [sun.intensity, hemi.intensity], at = sun.position.clone(); sun.intensity = 1.5; hemi.intensity = 1.45; sun.position.set(-90, 420, 60); renderer.shadowMap.needsUpdate = true; return () => { [sun.intensity, hemi.intensity] = k; sun.position.copy(at); }; };
  const hide = (root, names) => { const k = names.map((n) => root[n].visible); names.forEach((n) => { root[n].visible = false; }); return () => names.forEach((n, i) => { root[n].visible = k[i]; }); };
  const day = (x, then) => { const was = light, g = dest && dest.building; x.setLight('day'); x.setGoal(null); const u = then ? then(x) : null; return () => { u && u(); x.setLight(was); x.setGoal(g); }; };
  const noMap = (x) => { const m = x.groundMat.map; x.groundMat.map = null; x.groundMat.color.set('#cfcdc6'); x.groundMat.needsUpdate = true; return () => { x.groundMat.map = m; x.groundMat.color.set('#ffffff'); x.groundMat.needsUpdate = true; }; };
  const jobs = {
    s1: [near, (x) => day(x, () => { const a = hide(x.root, ['buildings', 'trees', 'things', 'letters', 'route']), b = plain(x), c = noMap(x); x.root.blocks.visible = true; return () => { x.root.blocks.visible = false; a(); b(); c(); }; })],
    s2: [near, (x) => day(x, () => { const a = hide(x.root, ['trees', 'things', 'letters', 'route']), b = plain(x), c = noMap(x); return () => { a(); b(); c(); }; })],
    s3: [near, (x) => day(x, () => { const a = hide(x.root, ['trees', 'things', 'letters', 'route']), m = x.groundMat.map; x.groundMat.map = x.bareGround(); return () => { x.groundMat.map.dispose(); x.groundMat.map = m; a(); }; })],
    s4: [near, (x) => day(x, () => hide(x.root, ['route']))],
    v1: [(v) => v.campus(), (x) => day(x, () => hide(x.root, ['route']))],
    v2: [(v) => v.building(buildingH.building), (x) => day(x, () => { x.setGoal(buildingH.building); return null; })],
    v3: [(v) => v.floor(2), (x) => day(x, () => { x.setFloor(2, 1); return () => x.setFloor(trip.floor); })],
    v4: [(v) => v.top(), (x) => day(x, () => null)],
    d1: [(v, f, c) => f(c([[-150, -40], [165, 60]], 10), -.35, 1.02, .82), (x) => day(x, () => hide(x.root, ['route']))],
    d2: [(v, f, c) => f(c([[-150, -40], [165, 60]], 10), -.35, 1.02, .82), (x) => { const was = light, a = hide(x.root, ['route']), g = dest && dest.building; x.setLight('evening'); x.setGoal(null); return () => { a(); x.setLight(was); x.setGoal(g); }; }],
  };
  const shoot = () => { for (const [id, [view, set]] of Object.entries(jobs)) model.still($(id), view, (x) => { x.you.visible = false; return set(x); }); size(); draw(); document.documentElement.dataset.shots = 'done'; };
  const later = () => (model.walking ? setTimeout(later, 2000) : shoot()); new IntersectionObserver((e, o) => { if (e.some((x) => x.isIntersecting)) { o.disconnect(); later(); } }, { rootMargin: '900px' }).observe($('look'));
}
window.guide = { model, choose, goStep, showFloor, spots, get trip() { return trip; }, get steps() { return steps; } };
document.documentElement.dataset.ready = '1';
