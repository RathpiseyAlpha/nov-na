// The map of one place: search, route card, pins and controls. Opened by landing.js; it knows no place by name.
// Grown from design/app.js, without the invented rooms: only real buildings and places can be found.
import { makePaths } from './engine/path.js';
import { icon, has } from './engine/icons.js';

const VIEWS = ['map', 'walk', 'drone', 'spin'];
const MARKUP = (name) => `
  <canvas id="map"></canvas><div id="plan" hidden></div><div id="pins"></div><div id="tip" hidden></div>
  <div class="panel" id="panel">
    <div class="where"><button class="ghost" id="back" type="button">${icon('back')}</button><b id="pname"></b><button class="ghost" id="lang" type="button"></button></div>
    <div class="field">${icon('search')}<input id="q" type="text" autocomplete="off" spellcheck="false"><button class="ghost" id="clear" type="button" hidden>${icon('x')}</button></div>
    <div id="find" class="trip" hidden><div class="chips" id="kinds"></div><ul class="rows" id="list"></ul><p class="hint" id="note" hidden></p></div>
    <div class="trip" id="trip" hidden>
      <div class="from"><label id="fromLabel" for="from"></label><select id="from"></select></div>
      <p class="sum"><b id="time"></b><span id="dist"></span></p>
      <div class="step-nav"><button id="prev" type="button">${icon('back')}</button><button id="next" type="button">${icon('next')}</button></div>
      <p class="hint" id="trouble" hidden></p><ol class="steps" id="steps"></ol>
      <div class="acts" id="acts"><button class="btn main" id="walk" type="button"></button><button class="btn" id="whole" type="button"></button></div>
    </div>
  </div>
  <div class="ctl ne only3d"><div class="set row"><button id="light" type="button"></button><button id="city" type="button" aria-pressed="false"></button></div><div class="set row"><button id="names" type="button"></button><button id="full" type="button"></button></div></div>
  <div class="ctl se only3d"><div class="set"><button id="flat" type="button">2D</button><button id="north" type="button"><svg viewBox="0 0 26 26" id="needle" aria-hidden="true"><path d="M13 2 18 13H8Z" fill="#d8352a"/><path d="M13 24 8 13h10Z" fill="currentColor" opacity=".45"/></svg></button></div><div class="set" id="zoom"><button id="in" type="button">${icon('plus')}</button><button id="outz" type="button">${icon('minus')}</button></div><div class="set" id="lift" hidden><button id="up" type="button">${icon('straight')}</button><button id="down" type="button">${icon('down')}</button></div></div>
  <div class="ctl views only3d"><p id="tell" role="status" hidden></p><div class="set row" id="views" role="group">${VIEWS.map((v) => `<button type="button" data-v="${v}" aria-pressed="${v === 'map'}"></button>`).join('')}</div></div>
  <div class="ctl stick only3d" id="stick" aria-hidden="true">${icon('straight')}${icon('straight')}${icon('straight')}${icon('straight')}<i></i></div>
  <p class="credit">© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>, Esri</p>`;

const $ = (id) => document.getElementById(id);
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

const T = {
  en: { where: 'Where do you want to go?', from: 'Start from', min: 'min', m: 'm', walk: 'Preview the walk', stop: 'Stop', whole: 'Whole route', clear: 'Choose another place', prev: 'Previous step', next: 'Next step', floors: 'Floors', out: 'Outside', none: 'Nothing found. Try a building letter, “canteen” or “toilet”.', sample: 'Rooms are a sample, not the real plan of Building H.', made: 'Sample room: these indoor directions are not real yet.', noway: 'No open path to this place. Try another entrance.', day: 'Day', evening: 'Evening', city: 'City in colour', hide: 'Hide labels', show: 'Show labels', full: 'Full screen', unfull: 'Exit full screen', back: 'All places', other: 'ខ្មែរ', flat: 'Switch between 2D and 3D', north: 'Turn north to the top', zin: 'Zoom in', zout: 'Zoom out', model: '3D map. Use the search box and the steps to move around it.',
    ways: 'Ways to look', v: { map: 'Map', walk: 'Walk', drone: 'Drone', spin: 'Rotate' }, vt: { map: 'Map from above', walk: 'Walk around at eye level', drone: 'Fly around like a drone', spin: 'Turn slowly around this point' }, up: 'Up', down: 'Down', face: 'Turn north',
    how: { walk: ['Drag to look around. Move with the round stick or the keys W A S D. Hold Shift to go faster.', 'Drag to look around. Move with the round stick.'], drone: ['Drag to look around. Move with the round stick or the keys W A S D. E goes up, Q goes down.', 'Drag to look around. Move with the round stick. The arrows go up and down.'], spin: ['The map turns slowly by itself. You can still drag and zoom.', 'The map turns slowly by itself. You can still drag and zoom.'] },
    kinds: { building: 'Buildings', room: 'Rooms', food: 'Food', toilet: 'Toilets', office: 'Offices', parking: 'Parking', sport: 'Sport', gate: 'Entrances' }, room: (r) => `Room ${r}`, inside: (b, f) => `${b}, ${f ? `floor ${f}` : 'ground floor'}`,
    straight: (m, u) => `Go straight for ${m}\u00a0m${u ? `, through the open hall of ${u}` : ''}`, turn: (d, n, m, u) => `Turn ${d}${n ? ` at ${n}` : ''}, then walk ${m}\u00a0m${u ? ` through the open hall of ${u}` : ''}`, up: (b, f) => (f ? `Go into ${b} and take the stairs to floor ${f}` : `Go into ${b}`), door: (r, n) => `Room ${r} is the ${['first', 'second', 'third', 'fourth'][n - 1]} door on the right`, there: (n) => `You are at ${n}`, stairs: 'Stairs' },
  km: { where: 'ចង់ទៅណា?', from: 'ចាប់ផ្ដើមពី', min: 'នាទី', m: 'ម៉ែត្រ', walk: 'សាកដើរមើល', stop: 'ឈប់', whole: 'ផ្លូវទាំងមូល', clear: 'ជ្រើសកន្លែងផ្សេង', prev: 'ជំហានមុន', next: 'ជំហានបន្ទាប់', floors: 'ជាន់', out: 'ខាងក្រៅ', none: 'រកមិនឃើញទេ។ សាកវាយអក្សរអគារ ឬ «អាហារដ្ឋាន»។', sample: 'បន្ទប់ទាំងនេះជាគំរូ មិនមែនប្លង់ពិតរបស់អគារ H ទេ។', made: 'បន្ទប់គំរូ៖ ការណែនាំក្នុងអគារមិនទាន់ពិតទេ។', noway: 'គ្មានផ្លូវទៅកន្លែងនេះទេ។ សាកច្រកចូលផ្សេង។', day: 'ថ្ងៃ', evening: 'ល្ងាច', city: 'ទីក្រុងពណ៌', hide: 'លាក់ឈ្មោះ', show: 'បង្ហាញឈ្មោះ', full: 'ពេញអេក្រង់', unfull: 'ចេញពីពេញអេក្រង់', back: 'កន្លែងទាំងអស់', other: 'English', flat: 'ប្ដូររវាង 2D និង 3D', north: 'បង្វិលទិសខាងជើងទៅលើ', zin: 'ពង្រីក', zout: 'បង្រួម', model: 'ផែនទី 3D។ ប្រើប្រអប់ស្វែងរក និងជំហាន ដើម្បីផ្លាស់ទី។',
    ways: 'របៀបមើល', v: { map: 'ផែនទី', walk: 'ដើរ', drone: 'ដ្រូន', spin: 'បង្វិល' }, vt: { map: 'មើលផែនទីពីលើ', walk: 'ដើរមើលដោយខ្លួនឯង', drone: 'ហោះមើលដូចដ្រូន', spin: 'បង្វិលយឺតៗជុំវិញកន្លែងនេះ' }, up: 'ឡើងលើ', down: 'ចុះក្រោម', face: 'បែរទៅទិសខាងជើង',
    how: { walk: ['អូសដើម្បីមើលជុំវិញ។ ផ្លាស់ទីដោយប៊ូតុងមូល ឬគ្រាប់ចុច W A S D។ ចុច Shift ឱ្យជាប់ ដើម្បីទៅលឿន។', 'អូសដើម្បីមើលជុំវិញ។ ផ្លាស់ទីដោយប៊ូតុងមូល។'], drone: ['អូសដើម្បីមើលជុំវិញ។ ផ្លាស់ទីដោយប៊ូតុងមូល ឬគ្រាប់ចុច W A S D។ E ឡើងលើ Q ចុះក្រោម។', 'អូសដើម្បីមើលជុំវិញ។ ផ្លាស់ទីដោយប៊ូតុងមូល។ ព្រួញសម្រាប់ឡើងចុះ។'], spin: ['ផែនទីវិលយឺតៗដោយខ្លួនឯង។ អាចអូស និងពង្រីកបាន។', 'ផែនទីវិលយឺតៗដោយខ្លួនឯង។ អាចអូស និងពង្រីកបាន។'] },
    kinds: { building: 'អគារ', room: 'បន្ទប់', food: 'អាហារ', toilet: 'បង្គន់', office: 'ការិយាល័យ', parking: 'ចំណត', sport: 'កីឡា', gate: 'ច្រកចូល' }, room: (r) => `បន្ទប់ ${r}`, inside: (b, f) => `${b} ${f ? `ជាន់ទី ${f}` : 'ជាន់ផ្ទាល់ដី'}`,
    straight: (m, u) => `ដើរត្រង់ ${m} ម៉ែត្រ${u ? ` កាត់តាមក្រោម ${u}` : ''}`, turn: (d, n, m, u) => `បត់${d === 'left' ? 'ឆ្វេង' : 'ស្ដាំ'}${n ? `នៅ ${n}` : ''} រួចដើរ ${m} ម៉ែត្រ${u ? ` កាត់តាមក្រោម ${u}` : ''}`, up: (b, f) => (f ? `ចូល${b} រួចឡើងជណ្ដើរទៅជាន់ទី ${f}` : `ចូល${b}`), door: (r, n) => `បន្ទប់ ${r} គឺទ្វារទី ${n} នៅខាងស្ដាំ`, there: (n) => `ដល់ ${n} ហើយ`, stairs: 'ជណ្ដើរ' },
};

// place: one record of places/index.json. goal: the id of a building or place, or a kind such as food. Returns what landing.js needs.
export async function openMap(host, place, { lang = 'en', goal = '', onBack, onLang, onReady }) {
let t = T[lang]; const base = `places/${place.id}/`;
const nameOf = (o) => (lang === 'km' && o.km) || o.name;

const data = await fetch(base + 'campus.json').then((r) => { if (!r.ok) throw new Error('campus.json ' + r.status); return r.json(); });
host.innerHTML = MARKUP();
const paths = makePaths(data);

// ---- everything a person can look for
const spots = [
  ...data.buildings.filter((b) => b.name).map((b) => ({ id: b.id, kind: b.id[0] === 'M' ? 'food' : 'building', letter: b.letter || b.id, name: b.name, km: b.km, sub: b.sub, building: b, shape: b.p })),
  ...data.places.map((p) => { const b = p.at && data.buildings.find((q) => q.id === p.at); return { ...p, sub: p.note, ...(b ? { building: b, shape: b.p } : {}) }; }),      // `at`: the place has a building of its own
];
const LETTERS = spots.filter((s) => s.kind === 'building').sort((a, b) => a.letter.localeCompare(b.letter));

let model = null, dest = null, from = place.start || data.places.find((p) => p.kind === 'gate').id, trip = { route: null, floor: null }, step = 0, steps = [], kind = 'building', open = true, labels = true, wide = false, view = 'map', light = 'day';      // every visit starts in daylight, whatever the device's theme; the button changes it

// ---- the map, or a flat plan when 3D is not available
let NORTH = 0;
try {
  const lib = await import('./engine/model.js');
  NORTH = lib.NORTH;
  await Promise.race([document.fonts.load('700 40px "Kantumruy Pro"', 'A'), new Promise((r) => setTimeout(r, 2500))]);
  await new Promise((r) => setTimeout(r, 30));
  model = lib.createModel($('map'), data, { small: innerWidth < 768 || (navigator.hardwareConcurrency || 8) <= 4, reduced: REDUCED });
} catch (e) { console.warn('3D is off:', e.message); $('map').hidden = true; $('plan').hidden = false; document.querySelectorAll('.only3d').forEach((x) => { x.hidden = true; }); }

// finished Blender models take the place of the simple ones as soon as they have loaded
const swaps = [];
if (model) {
  const setLight = model.setLight, setGoal = model.setGoal; let now = null;
  model.setLight = (n) => { setLight(n); swaps.forEach((s) => s.b.setLight(n)); };
  model.setGoal = (b) => { now = b && b.id; setGoal(b); swaps.forEach((s) => s.b.setGoal(s.id === now)); };
  // the ground and the destination first, then the other buildings one after another, so that a phone is never asked for everything at once
  const load = { small: innerWidth < 768, get light() { return light; } }, first = (m) => m.building.toLowerCase() === String(goal).toLowerCase();
  import('./engine/building.js').then(async (l) => {
    const put = async (id, job) => { try { const b = await job; swaps.push({ id, b }); b.setLight(light); b.setGoal(id === now); if (id === now || (dest && dest.building)) buildPins(); model.changed(); model.draw(); } catch (e) { console.warn('The simple model of', id, 'stays:', e.message); } };
    const ground = place.ground && put('ground', l.addGround(model, base, place.ground, data.campus, load));
    for (const m of [...(place.models || [])].sort((a, b) => first(b) - first(a))) await put(m.building, l.addBuilding(model, base, m, load));
    if (place.front) await put('front', l.addFront(model, base, place.front, load));
    await ground; host.dataset.models = 'ready';
  }).catch((e) => console.warn('The simple models stay:', e.message));
}
const eye = () => view === 'walk' || view === 'drone', phone = () => innerWidth < 768, home = () => (trip.route ? model.views.route(nameRoom()) : trip.here ? model.views.spot(dest.p) : model.views.campus());
let area = { W: 1, H: 1, L: 0, B: 1, busy: [] };   // read once per layout, never while drawing
function size() {
  const sheet = $('panel').offsetHeight; document.documentElement.style.setProperty('--sheet', sheet + 'px');
  if (!model) return;
  const A = $('app').getBoundingClientRect(), W = $('app').clientWidth, H = $('app').clientHeight;
  area = { W, H, L: phone() || wide ? 0 : 372, B: phone() ? H - sheet : H, busy: [...document.querySelectorAll('#app .set, .credit, #stick')].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left - A.left, r.top - A.top, r.right - A.left, r.bottom - A.top]) };
  model.resize(W, H, phone() ? { l: 0, r: 0, t: 40, b: sheet } : { l: wide ? 62 : 364, r: 62, t: 20, b: 20 });
}

// ---- pins: placed with transforms only; their sizes are read once, not on every frame
const COLORS = { food: '--food', toilet: '--toilet', office: '--office', parking: '--parking', sport: '--sport', gate: '--gate' };
const pins = [];
function buildPins() {
  $('pins').textContent = ''; pins.length = 0;
  const add = (o, html, cls, rank, p, z) => { const b = document.createElement(cls === 'pin room' ? 'div' : 'button'); b.className = cls; if (b.type) { b.type = 'button'; b.setAttribute('aria-label', nameOf(o)); b.onclick = () => choose(o); } b.innerHTML = html; $('pins').append(b); pins.push({ el: b, o, rank, p, z, goal: cls.includes('goal'), room: cls.includes('room'), flip: false }); };
    {
    if (dest) { const b = dest.building, c = b ? b.letterAt || b.p[0] : dest.p; add(dest, `<span>${esc(nameOf(dest))}</span>`, 'pin goal', 0, [c[0], c[1]], b ? (b.height || 6) + 1.5 : 1.5); }
    const start = spots.find((s) => s.id === from);
    for (const s of data.places) { if (dest && s.id === dest.id) continue; const wanted = open && kind === s.kind, isStart = s.id === start.id; if (!wanted && !isStart && !['gate', 'food', 'toilet', 'parking'].includes(s.kind)) continue; const o = spots.find((q) => q.id === s.id), label = s.kind === 'gate' || wanted || isStart; add(o, `<i style="--k:var(${COLORS[s.kind]})">${icon(s.kind)}</i>${label ? `<span>${esc(nameOf(o))}</span>` : ''}`, 'pin', isStart ? 1 : wanted ? 2 : s.kind === 'gate' ? 3 : 4, s.p, o.building ? (o.building.height || 3) + .8 : ['toilet', 'office'].includes(s.kind) ? 12 : 3); }
    for (const s of spots) if (s.kind === 'food' && s.building && !s.at && s !== dest) add(s, `<i style="--k:var(--food)">${icon('food')}</i>${open && kind === 'food' ? `<span>${esc(nameOf(s))}</span>` : ''}`, 'pin', 2, s.building.letterAt || s.building.p[0], 7);
    if (view === 'walk') for (const s of spots) if (s.kind === 'building' && s !== dest) { add(s, `<i style="--k:var(--deep)">${esc(s.letter)}</i><span>${esc(nameOf(s))}</span>`, 'pin', 2, [0, 0], 4.5); pins.at(-1).wall = s.building.p; }      // the roof letters cannot be seen from the ground
  }
  pins.sort((a, b) => a.rank - b.rank); for (const p of pins) { p.w = p.el.offsetWidth; p.h = p.el.offsetHeight; }
}
const nearWall = ([x, y], w) => { let best = null, bd = 1e9, hit = false; w.forEach(([ax, ay], i) => { const [bx, by] = w[(i + 1) % w.length], L = (bx - ax) ** 2 + (by - ay) ** 2 || 1, k = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L)), q = [ax + (bx - ax) * k, ay + (by - ay) * k], d = Math.hypot(q[0] - x, q[1] - y); if (d < bd) { bd = d; best = q; } if ((ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit; }); return hit ? null : best; };      // the closest point of a building; nothing when you stand under it
const over = (b, q) => b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1];
// the label of the destination, for the view of the whole route: does it fit with its tip at this point of the screen?
function nameRoom() {
  const g = labels && pins.find((p) => p.goal); if (!g) return null;
  const { W, L, B } = area; return { p: g.p, z: g.z, fits: (x, y) => { const l = Math.max(L + 8, Math.min(W - g.w - 8, x - g.w / 2)), b = [l - 6, y - g.h - 6, l + g.w + 6, y + 6]; return x > L && x < W && b[1] > 4 && b[3] < B && !area.busy.some((q) => over(b, q)); } };
}
function placePins(az) {
  const { W, L, B } = area, put = [...area.busy];
  const me = eye() ? model.at() : null;
  for (const p of pins) {
    let far = false; if (me) { if (p.wall) p.p = nearWall(me, p.wall); far = !p.goal && (!p.p || Math.hypot(p.p[0] - me[0], p.p[1] - me[1]) > (view === 'walk' ? 70 : 260)); if (far) { p.box = null; p.el.style.visibility = 'hidden'; continue; } }      // from the ground only what is near: walls hide the rest
    const s = model.project(p.p[0], p.p[1], p.z), can = labels && s.ok && !model.walking, y = Math.round(s.y - (p.goal ? p.h : p.h / 2)), mid = p.goal || p.room;
    let x = 0, box = null; const fits = (left) => { x = Math.round(left); box = [x - 3, y - 3, x + p.w + 3, y + p.h + 3]; return box[2] < W - 4 && box[0] > L && box[1] > 4 && box[3] < B && !put.some((q) => over(box, q)); };
    const left = s.x - (mid ? p.w / 2 : 14), kept = p.goal && s.x > L && s.x < W ? Math.max(L + 8, Math.min(W - p.w - 8, left)) : left;      // the name of the destination slides in from the edge instead of vanishing
    let ok = can && fits(kept), flip = false;
    if (!ok && can && !mid && p.w > 40) ok = flip = fits(s.x - p.w + 14);   // no room on the right: the name goes on the left
    p.box = ok ? box : null; if (ok) { put.push(box); if (flip !== p.flip) { p.flip = flip; p.el.style.flexDirection = flip ? 'row-reverse' : ''; } p.el.style.transform = `translate(${x}px,${y}px)`; } p.el.style.visibility = ok ? 'visible' : 'hidden';
  }
  $('needle').style.transform = `rotate(${az + NORTH}rad)`;
}

// ---- the route in words
function makeSteps() {
  if (trip.here) return [{ icon: 'pin', text: t.there(nameOf(dest)), end: true }];
  if (!trip.route) return [];
  const r5 = (m) => (m > 20 ? Math.round(m / 5) * 5 : Math.max(2, Math.round(m)));
  const list = paths.legs(trip.route, dest).filter((l, i, a) => l.m > 9 || i === a.length - 1 || i === 0).map((l, i) => ({ icon: i ? l.turn : 'straight', text: i && l.turn !== 'straight' ? t.turn(l.turn, l.near ? nameOf(l.near) : '', r5(l.m), l.through && nameOf(l.through)) : t.straight(r5(l.m), l.through && nameOf(l.through)), a: l.from, b: l.to }));
  list.push({ icon: 'pin', text: t.there(nameOf(dest)), end: true });
  return list;
}
function choose(o, { move = true } = {}) {
  model && model.stop(); dest = o; open = false; step = 0;
  const start = spots.find((s) => s.id === from); trip = { route: o === start ? null : paths.route(start.p, o), here: o === start, floor: null };      // here: the person wants to go to where they start
  steps = makeSteps();
  if (model) {
    model.setFloor(null); model.setGoal(o.building || null); model.setRoute(trip.route ? trip.route.points : null, null);
  } else drawPlan();
  draw(); if (model && move) arrive();
}
const middle = () => [0, 1].map((i) => { const v = data.campus.map((q) => q[i]); return (Math.min(...v) + Math.max(...v)) / 2; });
// a new destination, seen in the way the person is looking now
function arrive() { const r = trip.route && trip.route.points; if (view === 'walk') { if (r) model.foot(); else if (trip.here) model.foot(dest.p, middle()); } else if (view === 'drone') { if (trip.here) model.drone(dest.p, middle()); else if (r) { let k = 1; while (k < r.length - 1 && Math.hypot(r[k][0] - r[0][0], r[k][1] - r[0][1]) < 12) k++; model.drone(r[0], r[k]); } } else if (view === 'spin') model.spin(true, dest && dest.building); else model.fly(home()); }
function goStep(i) {
  model && model.stop(); step = Math.max(0, Math.min(steps.length - 1, i)); const s = steps[step];
  const mid = dest.building ? dest.building.letterAt || dest.building.p[0] : dest.p, old = steps[Math.max(0, step - 1)];
  if (model && eye()) { const a = s.a || old.b, b = s.b || mid; if (view === 'walk') model.foot(a, b); else model.drone(a, b); }
  else if (model) { { if (view === 'spin') setView('map', false); model.wake(9); model.fly(trip.here ? home() : s.a ? model.views.leg(s.a, s.b) : dest.building ? model.views.building(dest.building) : model.views.leg(steps[Math.max(0, step - 1)].a, dest.p)); } }
  draw();
}

// ---- drawing the panel
function draw() {
  t = T[lang]; const p = $('panel'); p.lang = lang; $('q').placeholder = t.where; $('q').setAttribute('aria-label', t.where); $('lang').textContent = t.other; $('pname').textContent = nameOf({ name: place.short || place.name.en, km: place.name.km }); $('map').setAttribute('aria-label', t.model); for (const [id, w] of [['back', t.back], ['flat', t.flat], ['north', t.north], ['in', t.zin], ['outz', t.zout]]) { $(id).setAttribute('aria-label', w); $(id).title = w; } $('lang').lang = lang === 'en' ? 'km' : 'en';
  $('clear').hidden = !(dest && !open) && !$('q').value; $('clear').setAttribute('aria-label', t.clear); if (!open) $('q').value = dest ? nameOf(dest) : '';
  $('find').hidden = !open; $('trip').hidden = open || !dest; host.toggleAttribute('data-trip', !open && !!dest);
  if (open) {
    const q = $('q').value.trim().toLowerCase();
    $('kinds').hidden = !!q; $('kinds').innerHTML = ['building', 'food', 'toilet', 'office', 'parking', 'sport', 'gate'].map((k) => `<button type="button" data-k="${k}" aria-pressed="${k === kind}">${icon(k)}${esc(t.kinds[k])}</button>`).join('');
    const words = (s) => `${s.name} ${s.km || ''} ${s.sub || ''} ${T.en.kinds[s.kind]} ${T.km.kinds[s.kind]} ${s.letter ? 'building ' + s.letter : ''} ${s.kind === 'toilet' ? 'wc restroom bathroom' : ''} ${s.kind === 'food' ? 'eat lunch canteen cafe coffee restaurant' : ''}`.toLowerCase();
    const hit = q ? spots.filter((s) => q.split(/\s+/).every((w) => has(words(s), w))).sort((a, b) => (b.name.toLowerCase().includes(q) - a.name.toLowerCase().includes(q)) || ((b.letter || '').toLowerCase() === q) - ((a.letter || '').toLowerCase() === q)).slice(0, 6) : spots.filter((s) => s.kind === kind);
    const tile = !q && kind === 'building';
    $('list').className = tile ? `tiles ${kind}s` : 'rows';
    $('list').innerHTML = tile ? LETTERS.map((s) => `<li><button type="button" data-id="${s.id}" aria-label="${esc(nameOf(s))}" title="${esc(nameOf(s))}" style="width:100%">${esc(s.code || s.letter)}</button></li>`).join('')
      : hit.map((s) => `<li><button type="button" data-id="${s.id}"><i style="--k:var(${COLORS[s.kind] || '--deep'})">${s.letter && s.kind === 'building' ? s.letter : icon(s.kind)}</i><span><b>${esc(nameOf(s))}</b>${s.sub ? `<small>${esc(s.sub)}</small>` : ''}</span></button></li>`).join('');
    $('note').hidden = hit.length > 0; $('note').textContent = t.none;
  } else if (dest) {
    const r = trip.route;
    $('time').textContent = r ? `${Math.max(1, Math.round(r.metres / 75))} ${t.min}` : trip.here ? '' : '–'; $('dist').textContent = r ? `${r.metres} ${t.m}${dest.sub && lang === 'en' ? ', ' + dest.sub : ''}` : trip.here && lang === 'en' && dest.sub || '';
    $('steps').innerHTML = steps.map((s, i) => `<li class="${i === step ? 'on' : ''}"><button type="button" data-s="${i}" ${i === step ? 'aria-current="step"' : ''}><i>${icon(s.icon)}</i><span>${esc(s.text)}</span></button></li>`).join('');
    $('trouble').hidden = !!r || trip.here; $('trouble').textContent = t.noway; $('acts').hidden = !r || !model; $('prev').disabled = step === 0; $('next').disabled = step >= steps.length - 1; $('prev').setAttribute('aria-label', t.prev); $('next').setAttribute('aria-label', t.next);
    $('walk').innerHTML = model && model.walking ? icon('stop') + esc(t.stop) : icon('play') + esc(t.walk); $('whole').innerHTML = icon('whole') + esc(t.whole);
  }
  $('fromLabel').textContent = t.from; $('from').innerHTML = spots.filter((s) => s.kind === 'gate').map((s) => `<option value="${s.id}" ${s.id === from ? 'selected' : ''}>${esc(nameOf(s))}</option>`).join('');
  const L = $('light'); L.innerHTML = icon(light === 'day' ? 'moon' : 'sun') + `<span>${esc(light === 'day' ? t.evening : t.day)}</span>`; L.setAttribute('aria-label', light === 'day' ? t.evening : t.day); $('city').innerHTML = icon('city') + `<span>${esc(t.city)}</span>`; $('city').setAttribute('aria-label', t.city);
  for (const [id, pic, w] of [['names', 'tag', labels ? t.hide : t.show], ['full', wide ? 'unfull' : 'full', wide ? t.unfull : t.full]]) { $(id).innerHTML = icon(pic) + `<span>${esc(w)}</span>`; $(id).setAttribute('aria-label', w); $(id).title = w; }
  $('views').setAttribute('aria-label', t.ways); $('views').querySelectorAll('button').forEach((b) => { const v = b.dataset.v; b.innerHTML = icon(v) + `<span>${esc(t.v[v])}</span>`; b.setAttribute('aria-label', t.vt[v]); b.title = t.vt[v]; b.setAttribute('aria-pressed', v === view); });
  $('flat').hidden = $('zoom').hidden = eye(); $('lift').hidden = view !== 'drone'; for (const [id, w] of [['up', t.up], ['down', t.down], ['north', eye() ? t.face : t.north]]) { $(id).setAttribute('aria-label', w); $(id).title = w; }
  size(); if (model) { buildPins(); model.draw(); }
}

// ---- flat plan: the same route without 3D
function planSVG(route, to) {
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
$('kinds').onclick = (e) => { const b = e.target.closest('[data-k]'); if (b) { kind = b.dataset.k; draw(); if (model && view === 'map') model.fly(model.views.campus()); $('kinds').querySelector(`[data-k=${kind}]`).focus(); } };
$('list').onclick = (e) => { const b = e.target.closest('[data-id]'); if (b) choose(spots.find((s) => s.id === b.dataset.id)); };
$('steps').onclick = (e) => { const b = e.target.closest('[data-s]'); if (b) goStep(+b.dataset.s); };
$('prev').onclick = () => goStep(step - 1); $('next').onclick = () => goStep(step + 1);
$('from').onchange = (e) => { from = e.target.value; if (dest) choose(dest); };
const setLang = (l) => { lang = l; t = T[lang]; steps = makeSteps(); if ($('tell')) $('tell').hidden = true; draw(); };
$('lang').onclick = () => { setLang(lang === 'en' ? 'km' : 'en'); onLang(lang); };
$('back').onclick = () => onBack();
if (model) {
  $('whole').onclick = () => { model.stop(); setView('map', false); model.wake(9); model.fly(home()); };
  $('walk').onclick = () => {
    if (model.walking) { model.stop(); return; }
    if (REDUCED) { goStep(step >= steps.length - 1 ? 0 : step + 1); return; }
    const ends = []; let s = 0; steps.forEach((x) => { if (x.a) { s += Math.hypot(x.b[0] - x.a[0], x.b[1] - x.a[1]); ends.push(s); } }); const all = s;
    const run = () => { model.walk((d, total) => { const k = ends.findIndex((v) => (d / total) * all < v); if (k >= 0 && k !== step) { step = k; draw(); } }, (done) => { if (done) { if (eye()) step = steps.length - 1; else goStep(steps.length - 1); } draw(); }); draw(); };
    if (view === 'drone' || view === 'spin') { setView('map', false); model.fly(home(), 700, run); } else run();      // on foot the walk is shown at eye level, otherwise from above
  };
  $('light').onclick = () => { light = light === 'day' ? 'evening' : 'day'; model.setLight(light); host.dataset.light = light; draw(); };
  $('city').onclick = () => { const on = $('city').getAttribute('aria-pressed') !== 'true'; $('city').setAttribute('aria-pressed', on); model.setCity(on); };
  $('names').onclick = () => setLabels(!labels); $('full').onclick = () => setWide(!wide);
  $('in').onclick = () => model.zoom(.72); $('outz').onclick = () => model.zoom(1.38); $('north').onclick = () => { if (eye()) return model.compass(); setView('map', false); model.north(); };
  $('flat').onclick = () => { model.stop(); setView('map', false); model.wake(9); model.fly(model.look().tilt > .12 ? model.views.top() : home()); }; model.onDraw((az) => { $('flat').textContent = model.look().tilt > .12 ? '2D' : '3D'; placePins(az); });
  $('map').addEventListener('contextmenu', (e) => e.preventDefault());
  // pins let every gesture through to the map; a tap is matched to a pin here, with at least 44 by 44 pixels to hit
  const pinAt = ([x, y]) => { const hit = pins.find((p) => p.box && !p.room && x >= Math.min(p.box[0], (p.box[0] + p.box[2]) / 2 - 22) - 2 && x <= Math.max(p.box[2], (p.box[0] + p.box[2]) / 2 + 22) + 2 && y >= Math.min(p.box[1], (p.box[1] + p.box[3]) / 2 - 22) && y <= Math.max(p.box[3], (p.box[1] + p.box[3]) / 2 + 22)); return hit ? hit.o : null; };
  let down = null; const at = (e) => { const r = $('map').getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  $('map').addEventListener('pointerdown', (e) => { down = at(e); }); $('map').addEventListener('pointerup', (e) => { const p = at(e); if (looking()) { down = null; return; } if (down && Math.hypot(p[0] - down[0], p[1] - down[1]) < 5) { const o = pinAt(p), b = o ? null : model.pick(...p); if (o) choose(o); else if (b) choose(spots.find((s) => s.building === b)); } down = null; });
  let last = 0; $('map').addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse' || e.buttons || !labels || eye() || performance.now() - last < 60) return; last = performance.now(); const p = at(e), o = pinAt(p), b = o ? null : model.pick(...p), n = o || b; model.setHover(b); $('map').classList.toggle('on', !!n); $('tip').hidden = !n; if (n) { $('tip').textContent = nameOf(n) + (n.sub && lang === 'en' ? ': ' + n.sub : ''); $('tip').style.transform = `translate(${Math.round(p[0] + 14)}px,${Math.round(p[1] + 14)}px)`; } });
  $('map').addEventListener('pointerleave', () => { model.setHover(null); $('tip').hidden = true; });
}
let shown = true; addEventListener('resize', () => { if (!shown) return; size(); if (model && !wide && view === 'map' && performance.now() - turned > 1500) model.fly(home(), 0); });      // going in or out of full screen keeps the view the person chose

// ---- labels, and the full-screen view: only the map, without the panel or any label. Where the browser has no full screen (iPhone), the page itself does the same
let turned = -1e4, before = true; const looking = () => (wide && !labels) || eye();      // just looking: a tap does not start a route
function setLabels(v) { labels = v; model.setLabels(v); if (!v) { model.setHover(null); $('tip').hidden = true; $('map').classList.remove('on'); } draw(); }
function setWide(v) {
  if (v === wide) return; wide = v; turned = performance.now(); if (v) before = labels; host.toggleAttribute('data-wide', v); setLabels(v ? false : before);
  if (v) { const ask = document.documentElement.requestFullscreen?.(); if (ask) ask.catch(() => {}); } else if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
}
document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement) setWide(false); });
addEventListener('keydown', (e) => { if (e.key !== 'Escape' || !shown || e.target.matches?.('input,select')) return; if (wide) setWide(false); else if (model && view !== 'map') setView('map'); });

// ---- four ways to look: the map, on foot at eye level, as a drone, and turning slowly by itself
let telling = 0;
function setView(v, move = true) {      // move: false when the caller moves the camera itself
  if (v === view || !model) return; const was = view, here = model.look(); model.stop(); view = v; host.dataset.view = v; hands.clear(); steer(); model.setHover(null); $('tip').hidden = true; $('map').classList.remove('on'); if (was === 'spin') model.spin(false); draw();
  clearTimeout(telling); $('tell').hidden = v === 'map' || !move; if (!$('tell').hidden) { $('tell').textContent = t.how[v][matchMedia('(pointer: coarse)').matches ? 1 : 0]; telling = setTimeout(() => { $('tell').hidden = true; }, 7000); }
  if (!move) return; const c = [here.target.x, -here.target.z], ahead = ([x, y]) => [x - Math.sin(here.az) * 10, y + Math.cos(here.az) * 10];
  if (v === 'walk') { if (was === 'drone') { const p = model.at(); model.foot(p, ahead(p)); } else if (trip.route) model.foot(); else if (here.d < 300) model.foot(c, ahead(c)); else model.foot(spots.find((s) => s.id === from).p, middle()); }      // from close by you come down where you are looking, otherwise you start at the entrance
  else if (v === 'drone') model.drone(); else if (v === 'spin') model.spin(true, dest && dest.building); else if (was !== 'spin') model.land();
}
// the stick, the arrows and the keys all steer the same thing. Keys are read by their place on the keyboard, so they work with a Khmer layout too
const hands = new Set(); let lean = [0, 0];
const KEY = { KeyW: 'n', ArrowUp: 'n', KeyS: 's', ArrowDown: 's', KeyA: 'w', KeyD: 'e', ArrowLeft: 'l', ArrowRight: 'r', KeyQ: 'q', KeyE: 'x', PageUp: 'up', PageDown: 'down', ShiftLeft: 'fast', ShiftRight: 'fast' };
function steer() {
  if (!model) return; const on = (k) => (hands.has(k) ? 1 : 0), d = model.drive, e = eye(), fly = view === 'drone';
  d.x = lean[0] + on('e') - on('w') + (e ? 0 : on('r') - on('l')); d.y = lean[1] + on('n') - on('s'); d.turn = (e ? on('l') - on('r') : 0) + (fly ? 0 : on('q') - on('x')); d.up = view === 'walk' ? 0 : on('up') - on('down') + (fly ? on('x') - on('q') : 0); d.fast = !!on('fast');
  if (d.x || d.y || d.up || d.turn) model.moved();
}
const drop = () => { hands.clear(); lean = [0, 0]; if (model) { $('stick').lastElementChild.style.transform = ''; steer(); } };
addEventListener('keydown', (e) => { const k = KEY[e.code]; if (!k || !shown || !model || e.ctrlKey || e.altKey || e.metaKey || e.target.matches?.('input,select,textarea')) return; if (k !== 'fast') e.preventDefault(); if (!hands.has(k)) { hands.add(k); steer(); } });
addEventListener('keyup', (e) => { const k = KEY[e.code]; if (k && hands.delete(k)) steer(); }); addEventListener('blur', drop);
if (model) {
  $('views').onclick = (e) => { const b = e.target.closest('[data-v]'); if (b) setView(b.dataset.v); };
  const st = $('stick'), nub = st.lastElementChild; let hold = null;
  const tilt = (e) => { const q = st.getBoundingClientRect(), R = q.width / 2, x = (e.clientX - q.left - R) / (R * .62), y = (e.clientY - q.top - R) / (R * .62), l = Math.hypot(x, y), k = l > 1 ? 1 / l : 1; nub.style.transform = `translate(${x * k * R * .62}px,${y * k * R * .62}px)`; lean = l < .14 ? [0, 0] : [x * k, -y * k]; steer(); };
  const free = (e) => { if (hold !== e.pointerId) return; hold = null; lean = [0, 0]; nub.style.transform = ''; steer(); };
  st.addEventListener('pointerdown', (e) => { if (hold !== null) return; hold = e.pointerId; try { st.setPointerCapture(hold); } catch { /* the finger is already up */ } e.preventDefault(); tilt(e); }); st.addEventListener('pointermove', (e) => { if (hold === e.pointerId) tilt(e); });
  for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) st.addEventListener(n, free);
  for (const id of ['up', 'down']) { const b = $(id), off = () => { if (hands.delete(id)) steer(); }; b.addEventListener('pointerdown', () => { hands.add(id); steer(); }); for (const n of ['pointerup', 'pointercancel', 'pointerleave', 'blur']) b.addEventListener(n, off); b.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); hands.add(id); steer(); } }); b.addEventListener('keyup', off); b.addEventListener('contextmenu', (e) => e.preventDefault()); }
}

// ---- arriving: the camera starts where the picture on the front page was taken, then flies to the place
const go = (id) => {
  const o = spots.find((s) => s.id.toLowerCase() === id);
  if (o) { if (model) setView('map', false); return choose(o); } if (spots.some((s) => s.kind === id)) kind = id;
  dest = null; open = true; trip = { route: null, floor: null }; steps = []; $('q').value = ''; if (model) { model.setGoal(null); model.setRoute(null, null); setView('map', false); } else drawPlan(); draw(); if (model) model.fly(home());
};
if (model) {
  model.setLight(light); host.dataset.light = light; host.dataset.view = view; size(); const v = place.hero && place.hero[phone() ? 'tall' : 'wide'];
  if (v && !REDUCED) { const c = model.views.campus(); c.target.set(v.view[0], 0, -v.view[1]); model.fly({ target: c.target, d: v.view[2], az: v.view[3], tilt: v.view[4] }, 0); }
  $('panel').addEventListener('transitionend', size);
}
draw(); if (model) model.draw(); await new Promise((r) => setTimeout(r, 60)); onReady && onReady(); go(goal);
document.fonts.ready.then(() => { if (shown) { size(); buildPins(); if (model) model.draw(); } });
return { go, setLang, show: (v) => { shown = v; if (!v) setWide(false); if (!v && model) { drop(); model.stop(); model.rest(); if (view !== 'map') { setView('map', false); model.fly(home(), 0); } } if (v) size(); }, model, spots, get dest() { return dest; }, get steps() { return steps; }, get trip() { return trip; } };
}
