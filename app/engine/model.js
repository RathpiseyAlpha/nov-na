// The campus as a 3D model: built from data/campus.json, no picture files needed.
// Coordinates: the data is x east, y north; in the scene x = x, z = -y, and y is height. 1 unit = 1 metre.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { makeExplore, grain } from './explore.js';

const V = THREE.Vector3, FOV = 26;            // the map's lens; walking and flying have their own, in explore.js
export const NORTH = (7 * Math.PI) / 180;       // the campus grid is turned 7 degrees from true north
const col = (h) => new THREE.Color(h);
const rng = ((s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; })(11);

// The model's own colours: the real ones, a little quieter. Only the route and the destination are at full strength.
export const PAINT = {
  wall: '#f3f1ec', shade: '#d8d4cb', glass: '#5f7d88', trim: '#ffffff',
  red: '#c8645f', rust: '#9d5a45', white: '#f4f2ed', terrace: '#d3a081', steel: '#a9afb1', blue: '#bcd0e4', dark: '#59636a', grey: '#b5afa4',
  paving: '#e3ddd1', lot: '#d6cfc1', road: '#8b8f90', path: '#ece2d0', lawn: '#9cb07a', earth: '#bd9270', court: '#cfc9bd', pitch: '#6a9657', water: '#4d8c7e',
  leaf: ['#6f8a50', '#7f9a5b', '#5f7a48', '#8ea266'], palm: '#7f9a5a', trunk: '#8a7259',
  cityGround: '#dfe0dc', cityBlock: '#f3f3f0', cityRoad: '#c6c8c5', cityLeaf: '#c3c7c0',
  route: '#1f45ff', goal: '#ffb800',
};
export const LIGHTS = {
  day: { sky: '#dfe5e4', sun: '#fff3df', sunPower: 3.3, sunAt: [-262, 205, 118], above: '#e6efff', below: '#d3cbbd', fill: 1.2, env: .3, lamps: 0, tint: '#ffffff' },
  evening: { sky: '#0f2a31', sun: '#9dbbe0', sunPower: .75, sunAt: [-240, 170, 60], above: '#4d7480', below: '#1c2c30', fill: .8, env: .12, lamps: 1, tint: '#56707a' },
};

// ---------------------------------------------------------------- small geometry kit
class Mesh {
  constructor() { this.p = []; this.n = []; this.c = []; }
  tri(a, b, c, color, shade = [1, 1, 1]) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1;
    [a, b, c].forEach((q, i) => { this.p.push(...q); this.n.push(nx / l, ny / l, nz / l); this.c.push(color.r * shade[i], color.g * shade[i], color.b * shade[i]); });
  }
  quad(a, b, c, d, color, s = [1, 1, 1, 1]) { this.tri(a, b, c, color, [s[0], s[1], s[2]]); this.tri(a, c, d, color, [s[0], s[2], s[3]]); }
  // walls darken a little towards the ground: contact shade, painted once instead of computed every frame
  static foot(y) { return .8 + .2 * Math.min(1, Math.max(0, y / 5)); }
  prism(poly, y0, y1, color, { top = color, bottom = false, sides = true } = {}) {
    const n = poly.length, f0 = Mesh.foot(y0), f1 = Mesh.foot(y1);
    if (sides) for (let i = 0; i < n; i++) {
      const [ax, ay] = poly[i], [bx, by] = poly[(i + 1) % n];
      this.quad([ax, y0, -ay], [bx, y0, -by], [bx, y1, -by], [ax, y1, -ay], color, [f0, f0, f1, f1]);
    }
    const flat = THREE.ShapeUtils.triangulateShape(poly.map((q) => new THREE.Vector2(...q)), []);
    for (const [i, j, k] of flat) {
      const P = (m, y) => [poly[m][0], y, -poly[m][1]];
      if (top) this.tri(P(i, y1), P(j, y1), P(k, y1), top);
      if (bottom) this.tri(P(k, y0), P(j, y0), P(i, y0), color, [.7, .7, .7]);
    }
  }
  ring(outer, inner, y0, y1, color) {
    const n = outer.length;
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n, [a, b, c, d] = [outer[i], outer[j], inner[j], inner[i]], q = (p, y) => [p[0], y, -p[1]];
      this.quad(q(a, y0), q(b, y0), q(b, y1), q(a, y1), color);
      this.quad(q(a, y1), q(b, y1), q(c, y1), q(d, y1), color);
      this.quad(q(c, y0), q(d, y0), q(d, y1), q(c, y1), color, [.86, .86, .95, .95]);
    }
  }
  box(cx, cy, y0, y1, w, d, turn, color, top) {
    const c = Math.cos(turn), s = Math.sin(turn);
    this.prism([[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].map(([x, y]) => [cx + x * c - y * s, cy + x * s + y * c]), y0, y1, color, { top: top || color });
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    return g;
  }
}
const area = (p) => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0) / 2;
const ccw = (p) => (area(p) < 0 ? [...p].reverse() : p);
const inset = (p, d) => p.map((b, i) => {
  const a = p[(i + p.length - 1) % p.length], c = p[(i + 1) % p.length];
  const u = [b[0] - a[0], b[1] - a[1]], v = [c[0] - b[0], c[1] - b[1]], lu = Math.hypot(...u) || 1, lv = Math.hypot(...v) || 1;
  const n1 = [-u[1] / lu, u[0] / lu], n2 = [-v[1] / lv, v[0] / lv], k = 1 + n1[0] * n2[0] + n1[1] * n2[1];
  const m = Math.min(2.2, 1 / Math.max(.3, k));
  return [b[0] + (n1[0] + n2[0]) * d * m, b[1] + (n1[1] + n2[1]) * d * m];
});
const bounds = (p) => { const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
const circle = (x, y, r, n = 40) => Array.from({ length: n }, (_, i) => [x + r * Math.cos((i / n) * 2 * Math.PI), y + r * Math.sin((i / n) * 2 * Math.PI)]);

const C = Object.fromEntries(Object.entries(PAINT).filter(([, v]) => typeof v === 'string').map(([k, v]) => [k, col(v)]));
const G0 = 3.9, FH = 3.35;                       // ground floor and upper floor heights
const levelY = (f) => (f <= 0 ? 0 : G0 + (f - 1) * FH);

// ---------------------------------------------------------------- one building
function storey(solid, glass, lit, p, f, o) {
  const level = o.level || levelY, y0 = level(f), y1 = level(f + 1), open = f === 0 && o.stilts;
  const body = open ? 2.8 : 1;
  glass.prism(inset(p, body), y0, y1 - .3, open ? C.shade : C.glass, { top: false });
  const sill = f === 0 ? .5 : o.sill;
  if (!open) solid.prism(inset(p, .35), y0, y0 + sill, C.wall);
  if (o.lintel) solid.prism(inset(p, .35), y1 - .3 - o.lintel, y1 - .3, C.wall, { bottom: true });
  solid.prism(p, y1 - .34, y1, C.trim, { bottom: true });
  for (let i = 0; i < p.length; i++) {
    const a = p[i], b = p[(i + 1) % p.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]), t = Math.atan2(b[1] - a[1], b[0] - a[0]);
    const n = L < 3 ? 1 : Math.max(1, Math.round(L / o.step)), nx = -Math.sin(t), ny = Math.cos(t);
    for (let k = 0; k < n; k++) {
      const s = (k + .0) / n * L, x = a[0] + Math.cos(t) * (s + (k ? 0 : .3)), y = a[1] + Math.sin(t) * (s + (k ? 0 : .3));
      solid.box(x + nx * .58, y + ny * .58, y0, y1 - .3, open ? .5 : o.pier, .95, t, C.wall);
      if (!open && L > 3) {   // the pane that lights up in the evening
        const w = L / n - o.pier, m = (k + .5) / n * L, cx = a[0] + Math.cos(t) * m + nx * .94, cy = a[1] + Math.sin(t) * m + ny * .94;
        if (rng() < .46) {
          const h = w / 2 - .1, q = (d, yy) => [cx + Math.cos(t) * d, yy, -(cy + Math.sin(t) * d)], warm = col('#ffd08a').lerp(col('#fff0d2'), rng() * .8).multiplyScalar(.75 + rng() * .5);
          lit.quad(q(-h, y0 + sill), q(h, y0 + sill), q(h, y1 - .34 - (o.lintel || 0)), q(-h, y1 - .34 - (o.lintel || 0)), warm);
        }
      }
    }
  }
}
function gable(solid, [x0, y0, x1, y1], h, rise, color, { over = .6, ribs = 2.4, across = false, under = false } = {}) {
  // a low two-sided metal roof with standing seams; `across` turns the ridge to run north to south; `under` adds the side seen by people who walk below
  const flip = across ? ([x, y, z]) => [-z, y, -x] : (q) => q;
  let [a0, b0, a1, b1] = across ? [y0, x0, y1, x1] : [x0, y0, x1, y1];
  a0 -= over; a1 += over; b0 -= over; b1 += over;
  const m = (b0 + b1) / 2, q = (a, b, y) => flip(across ? [a, y, -b] : [a, y, -b]);
  const Q = (...v) => { const pts = across ? v.slice(0, 4).map(([a, b, y]) => [b, y, -a]).reverse() : v.slice(0, 4).map(([a, b, y]) => [a, y, -b]); solid.quad(...pts, v[4], v[5]); };
  Q([a0, b0, h], [a1, b0, h], [a1, m, h + rise], [a0, m, h + rise], color);
  Q([a0, m, h + rise], [a1, m, h + rise], [a1, b1, h], [a0, b1, h], color, [.96, .96, .96, .96]);
  if (under) { const k = .05, s = [.78, .78, .7, .7]; Q([a0, m, h + rise - k], [a1, m, h + rise - k], [a1, b0, h - k], [a0, b0, h - k], C.steel, s); Q([a0, b1, h - k], [a1, b1, h - k], [a1, m, h + rise - k], [a0, m, h + rise - k], C.steel, s); }
  const T = (a, s) => { const p = [[a, b0, h], [a, b1, h], [a, m, h + rise]].map(([u, v, y]) => (across ? [v, y, -u] : [u, y, -v])); solid.tri(...((s > 0) !== across ? p : p.reverse()), C.trim); };
  T(a1, 1); T(a0, -1);
  Q([a0, b0, h - .3], [a1, b0, h - .3], [a1, b0, h], [a0, b0, h], C.trim); Q([a1, b1, h - .3], [a0, b1, h - .3], [a0, b1, h], [a1, b1, h], C.trim);
  if (ribs) for (let a = a0 + ribs / 2; a < a1; a += ribs) for (const s of [0, 1]) {
    const w = .09, up = .13, bA = s ? m : b0, bB = s ? b1 : m, yA = s ? h + rise : h, yB = s ? h : h + rise;
    Q([a - w, bA, yA + up], [a + w, bA, yA + up], [a + w, bB, yB + up], [a - w, bB, yB + up], color, [1.05, 1.05, 1.05, 1.05]);
    Q([a - w, bB, yB], [a - w, bA, yA], [a - w, bA, yA + up], [a - w, bB, yB + up], color, [.8, .8, .8, .8]);
    Q([a + w, bA, yA], [a + w, bB, yB], [a + w, bB, yB + up], [a + w, bA, yA + up], color, [.8, .8, .8, .8]);
  }
}
function barrel(solid, [x0, y0, x1, y1], h, rise, color, over = .9) {
  // a curved metal roof along the long side
  const n = 14, half = (y1 - y0) / 2 + over, m = (y0 + y1) / 2, a = x0 - over, b = x1 + over;
  const at = (i) => { const t = -1 + (2 * i) / n; return [m + t * half, h + rise * (1 - t * t)]; };
  for (let i = 0; i < n; i++) {
    const [ya, ha] = at(i), [yb, hb] = at(i + 1);
    solid.quad([a, ha, -ya], [b, ha, -ya], [b, hb, -yb], [a, hb, -yb], color);
    solid.quad([b, h - .4, -ya], [b, h - .4, -yb], [b, hb, -yb], [b, ha, -ya], C.trim); solid.quad([a, h - .4, -yb], [a, h - .4, -ya], [a, ha, -ya], [a, hb, -yb], C.trim);
  }
  for (const s of [-1, 1]) { const y = m + s * half; const q = [[a, h - .4, -y], [b, h - .4, -y], [b, h, -y], [a, h, -y]]; solid.quad(...(s < 0 ? q : q.reverse()), C.trim); }
}

// ---------------------------------------------------------------- the two cafés in the garden, drawn after photos (sizes in buildings/README.md)
const CAFE = Object.fromEntries(Object.entries({ slat: '#a23a35', slatDark: '#7c2a28', maroon: '#5f2525', soffit: '#2f2a28', deck: '#a5765c', counter: '#4b352c', stool: '#dca53c', green: '#7fb39a', joint: '#5d8c77', cream: '#ddd7c8', sheet: '#ccd2d4', sheetDark: '#aeb6b9', iron: '#2c2f31', wood: '#7b543b', foot: '#cbc3b3', tile: '#96928c', brick: '#a5503a', soil: '#6f5c48', bush: '#5d7d43', bushLight: '#769752', blue: '#3e61ad', pale: '#eef1f6', table: '#5b4130' }).map(([k, v]) => [k, col(v)]));
function umbrella(solid, x, y, turn) {
  // eight cloth fields, blue and white in turn, over a table with two benches
  const at = (i, r, h) => { const t = turn + (i / 8) * 2 * Math.PI; return [x + r * Math.cos(t), h, -(y + r * Math.sin(t))]; }, top = [x, 2.62, -y];
  for (let i = 0; i < 8; i++) {
    const c = i % 2 ? CAFE.blue : CAFE.pale, a = at(i, .7, 2.46), b = at(i + 1, .7, 2.46), d = at(i + 1, 1.25, 2.1), e = at(i, 1.25, 2.1), d2 = at(i + 1, 1.25, 1.95), e2 = at(i, 1.25, 1.95);
    solid.tri(a, b, top, c); solid.quad(e, d, b, a, c); solid.quad(e2, d2, d, e, c, [.9, .9, .95, .95]);
    solid.tri(top, b, a, c, [.72, .72, .72]); solid.quad(a, b, d, e, c, [.72, .72, .8, .8]); solid.quad(e, d, d2, e2, c, [.8, .8, .8, .8]);
  }
  solid.box(x, y, 0, 2.55, .06, .06, 0, C.trim);
  const c = Math.cos(turn), s = Math.sin(turn), put = (u, v, y0, y1, w, d) => solid.box(x + u * c - v * s, y + u * s + v * c, y0, y1, w, d, turn, CAFE.table);
  put(0, 0, .68, .75, 1.6, .7); for (const v of [-.72, .72]) put(0, v, .4, .46, 1.6, .3); for (const u of [-.65, .65]) { put(u, 0, 0, .68, .08, .6); for (const v of [-.72, .72]) put(u, v, 0, .4, .07, .26); }
}
function bush(solid, x, y, r, h, c) {
  const rings = [[.45, 0], [1, .3], [.9, .66], [.45, .93]], at = (i, [q, z]) => { const t = (i / 7) * 2 * Math.PI + z * 2; return [x + q * r * Math.cos(t), z * h, -(y + q * r * Math.sin(t))]; };
  for (let k = 0; k < 3; k++) for (let i = 0; i < 7; i++) solid.quad(at(i, rings[k]), at(i + 1, rings[k]), at(i + 1, rings[k + 1]), at(i, rings[k + 1]), c, [.7 + k * .1, .7 + k * .1, .8 + k * .1, .8 + k * .1]);
  for (let i = 0; i < 7; i++) solid.tri(at(i, rings[3]), at(i + 1, rings[3]), [x, h, -y], c);
}
function natur(m, p, [x0, y0, x1, y1]) {
  // a low flat roof with a sloping skirt of red slats; the counter is open to the east, the rest is behind glass
  const room = rect(x0 + 1, y0 + 1, x1 - 3.2, y1 - 1), E = 2.6, T = 3.4, n = 8;
  m.solid.prism(inset(p, .25), 0, .25, CAFE.deck); m.glass.prism(room, .25, E, C.glass, { top: false }); m.lit.prism(inset(room, -.03), .5, E - .1, col('#ffd9a0'), { top: false });
  m.solid.prism(rect(x0 + .9, y0 + 3.4, x0 + 4.4, y1 - .9), .25, E, CAFE.cream); m.solid.prism(inset(room, -.05), .25, .8, CAFE.maroon);      // the kitchen at the back and the foot of the glass
  m.solid.prism(rect(x1 - 2.3, y0 + 3, x1 - 1.6, y1 - 2), .25, 1.3, CAFE.counter, { top: CAFE.table });
  for (let y = y0 + 3.5; y < y1 - 2.2; y += 1.1) { m.solid.box(x1 - 1.05, y, .95, 1.02, .36, .36, 0, CAFE.stool); for (const s of [-.13, .13]) for (const t of [-.13, .13]) m.solid.box(x1 - 1.05 + s, y + t, .25, .95, .05, .05, 0, CAFE.stool); }
  const posts = (a, b, k) => Array.from({ length: k + 1 }, (_, i) => a + ((b - a) * i) / k);
  for (const x of posts(x0 + .8, x1 - .8, 4)) for (const y of [y0 + .8, y1 - .8]) m.solid.box(x, y, 0, E, .14, .14, 0, CAFE.maroon);
  for (const y of posts(y0 + .8, y1 - .8, 5).slice(1, -1)) for (const x of [x0 + .8, x1 - .8]) m.solid.box(x, y, 0, E, .14, .14, 0, CAFE.maroon);
  for (let k = 0; k < n; k++) { const a = inset(p, (k / n) * .9), b = inset(p, ((k + 1) / n) * .9), za = E + ((T - E) * k) / n, zb = E + ((T - E) * (k + 1)) / n; for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; m.solid.quad([a[i][0], za, -a[i][1]], [a[j][0], za, -a[j][1]], [b[j][0], zb, -b[j][1]], [b[i][0], zb, -b[i][1]], k % 2 ? CAFE.slat : CAFE.slatDark); } }
  m.solid.prism(inset(p, .9), T - .1, T, C.grey); m.solid.prism(p, E - .06, E, CAFE.soffit, { bottom: true });
  return T;
}
function pavilion(m, p, [x0, y0, x1, y1]) {
  // cream panels and dark glass under a green band; a corrugated canopy on posts along the south and the east side, a tiled terrace with a brick edge, and a planted bed
  const F = .15, G = 2.7, T = 3.7, out = 2.2, low = 2.22, A = 2.7, bx = [x0, x1 + .5, x1 + 3.1];
  m.solid.prism(rect(x0 - .15, y0 - A - .15, bx[1] + .15, y0 + .1), 0, F - .03, CAFE.brick); m.solid.prism(rect(x0, y0 - A, bx[1], y0 + .1), 0, F, CAFE.tile);
  m.solid.prism(rect(bx[1] + .15, y0 - A + .9, bx[2], y1), 0, .2, CAFE.brick); m.solid.prism(rect(bx[1] + .3, y0 - A + 1.05, bx[2] - .15, y1 - .15), .05, .22, CAFE.soil);
  m.glass.prism(inset(p, .08), 0, G, C.glass, { top: false }); m.lit.prism(inset(p, .05), F + .1, G - .1, col('#ffd9a0'), { top: false });
  const bays = [[0, .43], [2, 3.05], [4.6, 5.7], [7.2, 9]], wall = (a, b, c, d) => m.solid.prism(rect(a, b, c, d), 0, G, CAFE.cream);
  for (const [a, b] of bays) { if (x1 - a > x0 + .2) wall(Math.max(x0, x1 - b), y0, x1 - a, y0 + .12); if (y0 + a < y1 - .2) wall(x1 - .12, y0 + a, x1, Math.min(y1, y0 + b)); }
  wall(x0, y0, x0 + .12, y1); wall(x0, y1 - .12, x1, y1);
  m.solid.ring(p, inset(p, .14), G - .05, T, CAFE.green); m.solid.prism(inset(p, .14), T - .5, T - .4, C.steel);
  for (let x = x1 - .43; x > x0 + .1; x -= 1.17) for (const y of [y0 - .008, y1 + .008]) m.solid.box(x, y, G, T, .035, .02, 0, CAFE.joint);
  for (let y = y0 + .43; y < y1 - .1; y += 1.17) for (const x of [x0 - .008, x1 + .008]) m.solid.box(x, y, G, T, .02, .035, 0, CAFE.joint);
  // the canopy: both sides meet on a slanting line at the corner; f turns a point of the south side into one of the east side
  const sheet = (len, f, turned) => { const q = .3, N = Math.round((len + out) / q); for (let i = 0; i < N; i++) { const a = -len + ((len + out) * i) / N, b = -len + ((len + out) * (i + 1)) / N, t = (u) => { const d = Math.max(0, u); return f(u, d, G - ((G - low) * d) / out); }, e = (u) => f(u, out, low), c = i % 2 ? CAFE.sheet : CAFE.sheetDark, Q = turned ? [e(b), e(a), t(a), t(b)] : [e(a), e(b), t(b), t(a)]; m.solid.quad(...Q, c); m.solid.quad(...[...Q].reverse().map(([x, y, z]) => [x, y - .03, z]), C.steel, [.7, .7, .7, .7]); } };
  sheet(x1 - x0, (u, d, z) => [x1 + u, z, -(y0 - d)]); sheet(y1 - y0, (u, d, z) => [x1 + d, z, -(y0 - u)], true);
  m.solid.prism(rect(x0, y0 - 2, x1 + 2, y0 - 1.9), low - .1, low + .02, CAFE.iron, { bottom: true }); m.solid.prism(rect(x1 + 1.9, y0 - 2, x1 + 2, y1), low - .1, low + .02, CAFE.iron, { bottom: true });
  const post = (x, y) => { m.solid.box(x, y, 0, low, .11, .11, 0, CAFE.iron); m.solid.box(x, y, 0, 1.1, .16, .16, 0, CAFE.wood); m.solid.box(x, y, 0, F + .1, .36, .36, 0, CAFE.foot); };
  for (let x = x1 + .1; x > x0; x -= 2.85) post(x, y0 - 1.95); for (let y = y0 + 1.6; y < y1; y += 2.85) post(x1 + 1.95, y);
  for (const x of [x1 - 1.1, x1 - 2.9, x1 - 4.7]) { m.solid.box(x, y0 - 1, .7, .75, .75, .75, 0, CAFE.iron); m.solid.box(x, y0 - 1, F, .7, .08, .08, 0, CAFE.iron); for (const [u, v] of [[-.62, 0], [.62, 0], [0, -.62], [0, .62]]) { m.solid.box(x + u, y0 - 1 + v, .42, .46, .4, .4, 0, CAFE.iron); m.solid.box(x + u * 1.28, y0 - 1 + v * 1.28, .46, .88, u ? .04 : .38, u ? .38 : .04, 0, CAFE.iron); for (const [s, t] of [[-.16, -.16], [.16, -.16], [.16, .16], [-.16, .16]]) m.solid.box(x + u + s, y0 - 1 + v + t, F, .42, .03, .03, 0, CAFE.iron); } }
  [[1.95, -1, .45, 3.4], [1, -.9, .6, 1.8], [1.95, .3, .45, 2.8], [.9, .6, .65, 1.9], [1.5, 1.9, .7, 1.7], [1.2, 3.3, .75, 1.3], [1.5, 4.7, .8, 1.5], [1.1, 6.2, .75, 1.2]].forEach(([u, v, r, h], i) => bush(m.solid, bx[1] + .3 + u, y0 + v, r, h, i % 2 ? CAFE.bushLight : CAFE.bush));
  return T;
}

const KIT = { step: 4.1, pier: .55, sill: 1.05, lintel: 0 };
const KITS = {
  A: { ...KIT, stilts: true, sill: 1.35, lintel: .5, pier: .9 }, B: { ...KIT, stilts: true, sill: 1.35, lintel: .5, pier: .9 }, E: { ...KIT, step: 2.5, pier: .35 },
  I: { ...KIT, stilts: true, step: 5.2, pier: 3, sill: 1.3, lintel: .5 }, J: { ...KIT, level: (f) => 3.8 * f, step: 6.4, pier: 1.1, sill: 1.5, lintel: .3 }, K: { ...KIT, step: 3.2 },
  F: { ...KIT, level: f => f * 4.4, step: 3.6, pier: .35, sill: 1.15 }, H: { ...KIT, step: 4, sill: 1.1 },
};

function makeBuilding(b) {
  const p = ccw(b.p), parts = [], roofColor = C[b.roof], bb = bounds(p), kit = KITS[b.id] || KIT;
  const part = (floor = -1) => { const o = { floor, solid: new Mesh(), glass: new Mesh(), lit: new Mesh() }; parts.push(o); return o; };
  let top = (kit.level || levelY)(b.floors), letterAt = null;
  const deck = (m, poly, y, color) => { m.prism(inset(poly, .35), y, y + .05, color, { sides: false }); m.ring(poly, inset(poly, .35), y - .02, y + .95, C.trim); };

  if (b.style === 'slab' || b.style === 'barrel') {
    const split = b.id === 'H';
    let m = split ? null : part();
    for (let f = 0; f < b.floors; f++) { if (split) m = part(f); storey(m.solid, m.glass, m.lit, p, f, kit); }
    if (split) m = part(b.floors);
    const s = m.solid;
    if (b.id === 'A') {
      s.ring(p, inset(p, .35), top - .02, top + .5, C.trim);
      for (const r of [[-145.6, -6.1, -112, 6.2], [-112, -6.1, -70, 6.2], [-70, -6.1, -26, 6.2], [-26, -9.1, 9.7, 8.6], [9.9, -9.1, 45.6, 9.4]]) gable(s, r, top + .35, 1.7, roofColor, { over: -.1 });
      letterAt = [1.25, 0, top + 2.3]; top += 2;
    } else if (b.style === 'barrel') {
      const isJ = b.id === 'J', rise = isJ ? 2.5 : 3; if (isJ) top += .1;
      barrel(s, bb, top, rise, roofColor);
      if (b.p2) {
        const q = ccw(b.p2);
        for (let f = 0; f < b.floors; f++) storey(s, m.glass, m.lit, q, f, kit);
        barrel(s, bounds(q), isJ ? top : top - 1.2, isJ ? 1.92 : 2.8, roofColor);
      }
      letterAt = [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, top + rise + .25]; top += rise;
    } else {
      deck(s, p, top, roofColor);
      if (b.id === 'I') {
        for (const [x0, x1] of [[-53.6, -48.7], [-.8, 7.7], [55.9, 60.5]]) { s.prism(rect(x0, 67.4, x1, 77.6), top, top + 3, C.wall); s.prism(rect(x0 - .3, 67.1, x1 + .3, 77.9), top + 3, top + 3.35, C.terrace); }
        m.glass.prism(rect(.8, 64.4, 8.8, 66), G0, top + .4, col('#7fb9c0'), { top: C.trim }); // the glass stair in the middle
        for (let y = G0; y < top; y += FH) s.prism(rect(.6, 64.2, 9, 66), y - .1, y + .12, C.trim);
        for (let x = .8; x <= 9; x += 2) s.prism(rect(x - .09, 64.2, x + .09, 65), G0, top, C.trim);
        letterAt = [30, 71.5, top + .1];
      }
      if (b.id === 'H') { s.box(-154.5, 49.8, top, top + 2.9, 6, 7.5, 0, C.wall, C.trim); for (let x = -148; x < -123; x += 3.6) s.box(x, 49.8, top + .05, top + .16, .22, 11.6, 0, C.shade); letterAt = [-137, 49.8, top + .2]; }
      if (b.id === 'B') { s.box(4, 48.5, top, top + 2.6, 9, 8, 0, C.wall, C.trim); letterAt = [-28, 48.2, top + .1]; }
      if (b.id === 'E') { for (const x of [-108.5, -61]) s.box(x, 50, top, top + 2.5, 6, 7, 0, C.wall, C.trim); letterAt = [-85, 49.9, top + .1]; }
      if (b.id === 'F') {
        const c = [143.2, 36.2], round = circle(...c, 12.9);
        for (let f = 0; f < b.floors + 1; f++) storey(s, m.glass, m.lit, round, f, { ...kit, step: 3 });
        const t = kit.level(b.floors + 1) - .2;
        deck(s, round, t, roofColor); s.ring(circle(...c, 9.4), circle(...c, 8.9), t + 2.5, t + 2.9, C.trim);
        for (let i = 0; i < 14; i++) { const a = (i / 14) * 2 * Math.PI; s.box(c[0] + 9.15 * Math.cos(a), c[1] + 9.15 * Math.sin(a), t, t + 2.5, .35, .35, a, C.trim); s.box(c[0] + 11 * Math.cos(a), c[1] + 11 * Math.sin(a), t + 2.55, t + 2.8, 3.6, .2, a, C.trim); }
        letterAt = [...c, t + .1]; top = t;
      }
    }
    b.height = top;
  } else if (b.style === 'saw') {
    const m = part(), h = 4.2, n = Math.round((bb[2] - bb[0]) / 5.6), w = (bb[2] - bb[0]) / n;
    storey(m.solid, m.glass, m.lit, p, 0, { ...KIT, step: 4.4, pier: .8 });
    m.solid.prism(inset(p, .2), h - .5, h + .1, C.wall);
    for (let i = 0; i < n; i++) gable(m.solid, [bb[0] + i * w, bb[1], bb[0] + (i + 1) * w, bb[3]], h + .1, 1.7, C.rust.clone().lerp(C.terrace, i % 3 === 1 ? .45 : rng() * .18), { over: 0, ribs: 0, across: true });
    letterAt = [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, h + 2]; b.height = h + 1.8;
  } else if (b.style === 'hall') {
    const m = part(), h = 14, s = m.solid;
    m.glass.prism(inset(p, 1.1), 0, h - .4, C.glass, { top: false });
    s.prism(inset(p, .4), 0, 1.1, C.wall); s.prism(inset(p, .3), h - 3.2, h, C.wall, { bottom: true }); s.prism(inset(p, .2), 4.6, 5.1, C.trim, { bottom: true });
    for (let i = 0; i < p.length; i++) { const a = p[i], c = p[(i + 1) % p.length], L = Math.hypot(c[0] - a[0], c[1] - a[1]), t = Math.atan2(c[1] - a[1], c[0] - a[0]), n = Math.max(1, Math.round(L / 3.1));
      for (let k = 0; k < n; k++) { const q = (k + .5) / n; s.box(a[0] + (c[0] - a[0]) * q - Math.sin(t) * .5, a[1] + (c[1] - a[1]) * q + Math.cos(t) * .5, 0, h, .4, 1, t, C.wall);
        if (rng() < .5 && L > 2) { const cx = a[0] + (c[0] - a[0]) * (k / n), cy = a[1] + (c[1] - a[1]) * (k / n), Q = (d, y) => [cx + Math.cos(t) * d - Math.sin(t) * 1.02, y, -(cy + Math.sin(t) * d + Math.cos(t) * 1.02)]; m.lit.quad(Q(-1.2, 1.2), Q(1.2, 1.2), Q(1.2, 4.5), Q(-1.2, 4.5), col('#ffd9a0')); } } }
    // three metal roofs, the middle one higher; each bends from east to west
    const y0 = -10.1, y1 = 30.9;
    for (const [x0, x1, base, rise, k] of [[48, 63.2, h + .2, 1.3, 0], [63, 89.4, h + 1.6, 2.4, 1], [89.2, 103.9, h + .2, 1.3, 2]]) {
      const n = 14, at = (i) => { const t = i / n; return [x0 + (x1 - x0) * t, base + rise * (k === 1 ? 1 - (2 * t - 1) ** 2 : k === 0 ? Math.sin((t * Math.PI) / 2) : Math.cos((t * Math.PI) / 2))]; };
      for (let i = 0; i < n; i++) { const [a, ha] = at(i), [c, hc] = at(i + 1);
        s.quad([a, ha, -y0], [c, hc, -y0], [c, hc, -y1], [a, ha, -y1], C.steel, [1, 1, 1.02, 1.02]);
        s.quad([a, h - .1, -y0], [c, h - .1, -y0], [c, hc, -y0], [a, ha, -y0], C.trim); s.quad([c, h - .1, -y1], [a, h - .1, -y1], [a, ha, -y1], [c, hc, -y1], C.trim);
        const w = .1; s.quad([a - w, ha + .14, -y0], [a + w, ha + .14, -y0], [a + w, ha + .14, -y1], [a - w, ha + .14, -y1], C.steel, [1.12, 1.12, 1.12, 1.12]); }
      for (const [x, i, d] of [[x0, 0, -1], [x1, n, 1]]) { const H = at(i)[1], q = [[x, h - .1, -y0], [x, h - .1, -y1], [x, H, -y1], [x, H, -y0]]; s.quad(...(d > 0 ? q : q.reverse()), C.trim); }
    }
    letterAt = [76.2, 9.6, h + 4.2]; b.height = h + 4;
  } else if (b.style === 'roof') {
    const m = part(), h = b.id[0] === 'M' ? 4.4 : 3.3, food = b.id[0] === 'M', w = bb[2] - bb[0], d = bb[3] - bb[1];
    if (food) { m.solid.prism(inset(p, 2.2), 0, 1.1, C.wall); m.glass.prism(inset(p, 2.4), 1.1, h - .2, C.glass, { top: false }); m.lit.prism(inset(p, 2.36), 1.2, h - .5, col('#ffd9a0'), { top: false }); }
    const across = d > w, n = Math.max(2, Math.round((across ? d : w) / 5));
    for (let i = 0; i <= n; i++) for (const s of [0, 1]) { const t = i / n, x = across ? bb[0] + .4 + s * (w - .8) : bb[0] + .3 + t * (w - .6), y = across ? bb[1] + .3 + t * (d - .6) : bb[1] + .4 + s * (d - .8); m.solid.box(x, y, 0, h, .28, .28, 0, C.trim); }
    gable(m.solid, bb, h, food ? 1.6 : .7, roofColor, { over: b.over ?? .5, ribs: food ? 2 : 3, across, under: !food });
    if (food) letterAt = [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, h + 1.8]; b.height = h + 1.6;
  } else if (b.style === 'natur' || b.style === 'pavilion') {
    const m = part(); b.height = (b.style === 'natur' ? natur : pavilion)(m, p, bb); letterAt = [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, b.height];
    (b.umbrellas || []).forEach(([x, y], i) => umbrella(m.solid, x, y, i * .9));
  } else if (b.style === 'shed') {
    const m = part(); m.solid.prism(p, 0, levelY(b.floors), C.wall); gable(m.solid, bb, levelY(b.floors), 1.1, roofColor, { over: .4 }); b.height = levelY(b.floors) + 1;
  } else if (b.style === 'bridge') {
    const m = part(), y = G0 - .1; m.solid.prism(p, y, y + .4, C.trim, { bottom: true }); m.solid.ring(p, inset(p, .3), y + .4, y + 1.5, C.wall); m.solid.prism(p, y + 3.2, y + 3.55, C.trim, { bottom: true });
    for (let v = bb[1] + 1; v < bb[3]; v += 4.6) for (const x of [bb[0] + .35, bb[2] - .35]) m.solid.box(x, v, 0, y + 3.2, .35, .35, 0, C.wall); b.height = y + 3.5;
  }
  b.parts = parts; b.letterAt = letterAt; b.shape = p;
  return b;
}

// ---------------------------------------------------------------- the sample floor plan of Building H (not surveyed)
export const ROOMS = { x0: -157.4, x1: -121.6, y0: 43.6, y1: 56, hall: 46.4, cuts: [-157.4, -149.2, -141, -132.8, -127.2, -121.6], names: ['04', '03', '02', '01', 'stairs'], door: [-124.4, 42.4], stairs: [-124.4, 51] };
function makeRooms(f) {
  const m = new Mesh(), R = ROOMS, y = levelY(f) + .06, h = 1.5, cap = col('#3b464b'), w = .16;
  const wall = (x0, y0, x1, y1) => m.prism([[Math.min(x0, x1) - w, Math.min(y0, y1) - w], [Math.max(x0, x1) + w, Math.min(y0, y1) - w], [Math.max(x0, x1) + w, Math.max(y0, y1) + w], [Math.min(x0, x1) - w, Math.max(y0, y1) + w]], y, y + h, C.wall, { top: cap });
  m.prism(rect(R.x0, R.y0, R.x1, R.hall), y - .04, y, col('#e9dfcf'));
  for (let i = 0; i < 5; i++) {
    const a = R.cuts[i], b = R.cuts[i + 1], stairs = i === 4;
    m.prism(rect(a, R.hall, b, R.y1), y - .04, y + .01, stairs ? col('#d5d9d6') : col('#fbf8f1'));
    if (i) wall(a, R.hall, a, R.y1);
    if (!stairs) { wall(a, R.hall, b - 1.9, R.hall); wall(b - .5, R.hall, b, R.hall);
      for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) m.box(a + 1.7 + c * 2.3, R.hall + 2.8 + r * 2.1, y + .5, y + .72, 1.7, .65, 0, col('#d9b98c')), m.box(a + 1.7 + c * 2.3, R.hall + 3.6 + r * 2.1, y, y + .45, .5, .5, 0, col('#8c9aa0'));
      m.box((a + b) / 2, R.y1 - .4, y, y + 1.25, 4.4, .12, 0, col('#54707a')); }
    else for (let k = 0; k < 9; k++) m.box((a + b) / 2, R.hall + 1 + k * .85, y, y + .18 * (k + 1), 3.6, .85, 0, col('#c4c9c5'));
  }
  wall(R.x0, R.y0, R.x0, R.y1); wall(R.x1, R.y0, R.x1, R.y1); wall(R.x0, R.y1, R.x1, R.y1);
  if (f === 0) { wall(R.x0, R.y0, R.door[0] - 1.3, R.y0); wall(R.door[0] + 1.3, R.y0, R.x1, R.y0); } else wall(R.x0, R.y0, R.x1, R.y0);
  return m.build();
}
export const roomCentre = (i) => [(ROOMS.cuts[i] + ROOMS.cuts[i + 1]) / 2, (ROOMS.hall + ROOMS.y1) / 2];

// ---------------------------------------------------------------- the ground, painted once on a canvas
const inEntranceGarden = (x, y) => y < -7 && y > -72 && (
  (y > -35 && x > -36 && x < 48) || (y <= -35 && x > -23 && x < 24) ||
  (y < -59 && Math.abs(x + 37) < 7)
);
function paintGround(data, small, treeShade = true) {
  const x0 = -197, x1 = 187, y0 = -97.5, y1 = 97.3, k = small ? 5.3 : 10.6, cv = document.createElement('canvas');
  cv.width = Math.round((x1 - x0) * k); cv.height = Math.round((y1 - y0) * k);
  const g = cv.getContext('2d'), X = (x) => (x - x0) * k, Y = (y) => (y1 - y) * k, D = data.ground;
  const line = (p, close) => { g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); if (close) g.closePath(); };
  const fill = (p, c) => { line(p, true); g.fillStyle = c; g.fill(); };
  const soft = (p, c, r) => { const s = Math.min(r * k, 900); g.lineJoin = 'round'; line(p, true); g.fillStyle = c; g.fill(); g.lineWidth = s; g.strokeStyle = c; g.stroke(); };
  g.fillStyle = PAINT.paving; g.fillRect(0, 0, cv.width, cv.height);
  // paving slabs
  g.strokeStyle = 'rgba(120,100,70,.13)'; g.lineWidth = Math.max(1, k * .07); g.beginPath();
  for (let x = Math.ceil(x0 / 3) * 3; x < x1; x += 3) { g.moveTo(X(x), 0); g.lineTo(X(x), cv.height); } for (let y = Math.ceil(y0 / 3) * 3; y < y1; y += 3) { g.moveTo(0, Y(y)); g.lineTo(cv.width, Y(y)); } g.stroke();
  D.lot.forEach((p) => fill(p, PAINT.lot));
  D.lawn.forEach((p) => soft(p, PAINT.lawn, 1.4)); D.earth.forEach((p) => fill(p, PAINT.earth)); D.pad.forEach((p) => fill(p, '#e3dbcc')); fill(D.court, PAINT.court); fill(D.plaza, '#cfc7ba');
  // lawns get a soft mottle so they do not look like plastic
  for (let i = 0; i < 2600; i++) { const p = D.lawn[(rng() * D.lawn.length) | 0], b = bounds(p), x = b[0] + rng() * (b[2] - b[0]), y = b[1] + rng() * (b[3] - b[1]); if (!inPoly(x, y, p)) continue; g.fillStyle = rng() < .5 ? 'rgba(70,110,40,.10)' : 'rgba(210,220,140,.12)'; g.beginPath(); g.arc(X(x), Y(y), (.5 + rng() * 1.8) * k, 0, 7); g.fill(); }
  // roads and paths
  g.lineCap = 'round'; g.lineJoin = 'round';
  const stroke = (r, w, c) => { line(r.p); g.lineWidth = w * k; g.strokeStyle = c; g.stroke(); };
  const main = (r) => r.k === 'road' && !D.lot.slice(1).some((l) => r.p.filter((q) => inPoly(q[0], q[1], l)).length > r.p.length / 2) && !r.p.every((q) => inPoly(q[0], q[1], D.court));
  data.roads.filter((r) => r.k !== 'road').forEach((r) => stroke(r, 3.1, '#d8c5a6')); data.roads.filter((r) => r.k !== 'road').forEach((r) => stroke(r, 2.5, PAINT.path));
  data.roads.filter(main).forEach((r) => stroke(r, 7, '#f2ece0')); data.roads.filter(main).forEach((r) => stroke(r, 6.1, PAINT.road));
  g.setLineDash([2.4 * k, 3 * k]); g.lineCap = 'butt'; data.roads.filter(main).forEach((r) => stroke(r, .16, 'rgba(255,255,255,.6)')); g.setLineDash([]);
  // parking bays
  g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = .14 * k; g.beginPath();
  for (const [a, b, y, d, , kind] of data.bays) if (kind === 'car') for (let x = a; x <= b + .01; x += 2.6) { g.moveTo(X(x), Y(y - d / 2)); g.lineTo(X(x), Y(y + d / 2)); } g.stroke();
  // football pitch
  const P = bounds(D.pitch), W = P[2] - P[0], cx = (P[0] + P[2]) / 2, cy = (P[1] + P[3]) / 2; fill(D.pitch, PAINT.pitch);
  for (let i = 0; i < 9; i += 2) { g.fillStyle = 'rgba(255,255,255,.07)'; g.fillRect(X(P[0]), Y(P[3]) + (i * (P[3] - P[1]) * k) / 9, W * k, ((P[3] - P[1]) * k) / 9); }
  g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = .2 * k; g.strokeRect(X(P[0] + 1), Y(P[3] - 1), (W - 2) * k, (P[3] - P[1] - 2) * k);
  g.beginPath(); g.moveTo(X(P[0] + 1), Y(cy)); g.lineTo(X(P[2] - 1), Y(cy)); g.moveTo(X(cx + 3.4), Y(cy)); g.arc(X(cx), Y(cy), 3.4 * k, 0, 7); g.stroke();
  for (const y of [P[1] + 1, P[3] - 1]) { const s = y < cy ? 1 : -1; g.strokeRect(X(cx - 5), Y(y + (s > 0 ? 4 : 0)), 10 * k, 4 * k); }
  for (const b of D.badminton) { const q = bounds(b); fill(b, '#7fae94'); g.strokeStyle = '#fff'; g.lineWidth = .1 * k; g.strokeRect(X(q[0] + .2), Y(q[3] - .2), (q[2] - q[0] - .4) * k, (q[3] - q[1] - .4) * k); g.beginPath(); g.moveTo(X((q[0] + q[2]) / 2), Y(q[1])); g.lineTo(X((q[0] + q[2]) / 2), Y(q[3])); g.moveTo(X(q[0]), Y((q[1] + q[3]) / 2)); g.lineTo(X(q[2]), Y((q[1] + q[3]) / 2)); g.stroke(); }
  // treatment basin: three by five tanks
  const Q = bounds(D.basin); fill(D.basin, '#cfcac0'); for (let i = 0; i < 3; i++) for (let j = 0; j < 5; j++) { const w = (Q[2] - Q[0] - 3.6) / 3, h = (Q[3] - Q[1] - 5.6) / 5, x = Q[0] + 1 + i * (w + .8), y = Q[1] + 1 + j * (h + .9); g.fillStyle = '#38685f'; g.fillRect(X(x), Y(y + h), w * k, h * k); g.fillStyle = (i * 7 + j * 3) % 4 ? '#5f9a68' : '#467c74'; g.fillRect(X(x + .25), Y(y + h - .7), (w - .5) * k, (h - .9) * k); }
  // the round garden in front of Building F
  const [ox, oy] = D.garden, disc = (x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(X(x), Y(y), r * k, 0, 7); g.fill(); };
  for (const [i, j] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) { g.fillStyle = PAINT.lawn; const x = ox + i * 4.8, y = oy + j * 8.4; g.beginPath(); g.roundRect(X(x - 3.4), Y(y + 4.2), 6.8 * k, 8.4 * k, 1.2 * k); g.fill(); disc(x, y, 2.3, '#7da356'); disc(x, y, 1.6, '#a9c57f'); }
  disc(ox, oy, 5, PAINT.court); disc(ox, oy, 4.3, '#fff8ea'); disc(ox, oy, 3.7, PAINT.lawn); disc(ox, oy, 2.1, '#fff8ea'); disc(ox, oy, 1.7, '#7da356');
  // contact shade under buildings and trees, baked into the ground
  const shadow = (p, blur, a) => { g.save(); g.shadowColor = `rgba(52,40,66,${a})`; g.shadowBlur = blur * k; g.shadowOffsetX = 9999; g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(X(x) - 9999, Y(y)) : g.moveTo(X(x) - 9999, Y(y)))); g.closePath(); g.fillStyle = '#000'; g.fill(); g.restore(); };
  for (const b of data.buildings) for (const p of [b.p, b.p2].filter(Boolean)) if (b.style !== 'bridge') { shadow(p, 9, .3); shadow(p, 2.6, .34); }
  if (treeShade) for (const [x, y, r] of data.trees) { const s = g.createRadialGradient(X(x), Y(y), 0, X(x), Y(y), r * 1.05 * k); s.addColorStop(0, 'rgba(48,52,40,.3)'); s.addColorStop(1, 'rgba(48,52,40,0)'); g.fillStyle = s; g.fillRect(X(x - r * 1.1), Y(y + r * 1.1), 2.2 * r * k, 2.2 * r * k); }
  return { canvas: cv, box: [x0, y0, x1, y1] };
}
const inPoly = (x, y, p) => { let h = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > y) !== (p[j][1] > y) && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) h = !h; return h; };
function paintCity(data) {
  const k = 2, R = 520, cv = document.createElement('canvas'); cv.width = cv.height = R * 2 * k; const g = cv.getContext('2d'), X = (x) => (x + R) * k, Y = (y) => (R - y) * k;
  g.fillStyle = PAINT.cityGround; g.fillRect(0, 0, cv.width, cv.height); g.lineJoin = g.lineCap = 'round';
  const run = (extra, c, dash) => { g.setLineDash(dash || []); for (const [w, p] of data.streets) { if (dash && w < 11) continue; g.beginPath(); for (let i = 0; i < p.length; i += 2) g[i ? 'lineTo' : 'moveTo'](X(p[i]), Y(p[i + 1])); g.lineWidth = (dash ? .35 : w + extra) * k; g.strokeStyle = c; g.stroke(); } };
  run(2.4, '#ecedea'); run(0, PAINT.cityRoad); run(0, 'rgba(255,255,255,.85)', [6, 9]); g.setLineDash([]);
  return cv;
}

// ---------------------------------------------------------------- trees and vehicles
function treeShape(blobs, detail, bark = C.trunk) {
  const m = new Mesh(), white = col('#ffffff'), trunk = bark;
  for (let i = 0; i < 6; i++) { const a = (i / 6) * 2 * Math.PI, b = ((i + 1) / 6) * 2 * Math.PI, r = .075; m.quad([r * Math.cos(b), 0, r * Math.sin(b)], [r * Math.cos(a), 0, r * Math.sin(a)], [r * .7 * Math.cos(a), .75, r * .7 * Math.sin(a)], [r * .7 * Math.cos(b), .75, r * .7 * Math.sin(b)], trunk); }
  const g = m.build(), P = [...g.attributes.position.array], N = [...g.attributes.normal.array], K = [...g.attributes.color.array];
  for (const [x, y, z, r] of blobs) {
    const s = new THREE.IcosahedronGeometry(1, r > .5 ? detail : 1), a = s.attributes.position;
    for (let i = 0; i < a.count; i++) {
      const v = new V().fromBufferAttribute(a, i).normalize(), wob = 1 + .1 * Math.sin(v.x * 7 + x * 9) * Math.cos(v.z * 6 + z * 5) + .06 * Math.sin(v.y * 11);
      const px = x + v.x * r * wob, py = y + v.y * r * .82 * wob, pz = z + v.z * r * wob;
      P.push(px, py, pz);
      const o = new V(px, (py - .75) * 1.1, pz).normalize().lerp(v, .55).normalize(); N.push(o.x, o.y, o.z);
      const s2 = .56 + .5 * Math.min(1, Math.max(0, (py - .45) / .95)); K.push(white.r * s2, white.g * s2, white.b * (s2 * .95));
    }
  }
  const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); out.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); out.setAttribute('color', new THREE.Float32BufferAttribute(K, 3)); return out;
}
function palmShape() {
  const m = new Mesh(), t = C.trunk, leaf = col('#ffffff');
  for (let k = 0; k < 4; k++) for (let i = 0; i < 6; i++) { const a = (i / 6) * 2 * Math.PI, b = ((i + 1) / 6) * 2 * Math.PI, y = k * .27, r = .06 - k * .008, r2 = .052 - k * .008; m.quad([r * Math.cos(b), y, r * Math.sin(b)], [r * Math.cos(a), y, r * Math.sin(a)], [r2 * Math.cos(a), y + .27, r2 * Math.sin(a)], [r2 * Math.cos(b), y + .27, r2 * Math.sin(b)], t); }
  for (let i = 0; i < 13; i++) {
    const a = (i / 13) * 2 * Math.PI + (i % 2) * .12, up = i % 2 ? .34 : .14, dir = [Math.cos(a), Math.sin(a)], side = [-dir[1], dir[0]], at = (u) => [dir[0] * u, 1.08 + up * Math.sin(u * 2.4) * 1.2 - .62 * u * u, dir[1] * u], n = 5;
    for (let j = 0; j < n; j++) { const u = j / n, v = (j + 1) / n, w = (q) => .15 * Math.sin(Math.min(1, q * 1.15 + .12) * Math.PI) + .01, A = at(u), B = at(v), s = .7 + .35 * u;
      for (const d of [-1, 1]) { const q = [A, [A[0] + side[0] * w(u) * d, A[1] - w(u) * .6, A[2] + side[1] * w(u) * d], [B[0] + side[0] * w(v) * d, B[1] - w(v) * .6, B[2] + side[1] * w(v) * d], B]; m.quad(...(d > 0 ? q.reverse() : q), leaf, [s, s, s, s]); } }
  }
  return m.build();
}
function carShape() {
  const m = new Mesh(), w = col('#ffffff'), g = col('#46555c'), k = col('#2b3033');
  const hull = (x0, x1, y0, y1, half, taper, c, top) => { const p = [[x0, -half], [x1, -half], [x1, half], [x0, half]], q = [[x0 + taper, -half + .12], [x1 - taper, -half + .12], [x1 - taper, half - .12], [x0 + taper, half - .12]]; for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; m.quad([p[i][0], y0, -p[i][1]], [p[j][0], y0, -p[j][1]], [q[j][0], y1, -q[j][1]], [q[i][0], y1, -q[i][1]], c); } m.quad(...q.map(([x, y]) => [x, y1, -y]), top); };
  hull(-2.1, 2.1, .32, .95, .9, .1, w, w); hull(-1.45, .95, .95, 1.5, .8, .42, g, w);
  for (const x of [-1.3, 1.3]) for (const y of [-.82, .82]) m.box(x, y, 0, .62, .64, .22, 0, k);
  return m.build();
}
function motoShape() { const m = new Mesh(), w = col('#ffffff'), k = col('#2b3033'); for (const x of [-.62, .62]) m.box(x, 0, 0, .56, .56, .13, 0, k); m.box(0, 0, .35, .72, 1.05, .28, 0, w); m.box(-.3, 0, .72, .86, .75, .3, 0, k); m.box(.5, 0, .72, 1.05, .12, .62, 0, k); return m.build(); }

// ---------------------------------------------------------------- the scene
export function createModel(canvas, data, { small = false, onView = () => {}, reduced = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, stencil: true, powerPreference: 'high-performance' });
  const ratio = Math.min(devicePixelRatio || 1, small ? 1.75 : 2);
  renderer.setPixelRatio(ratio);
  renderer.toneMapping = THREE.NeutralToneMapping;          // keeps painted colours close to the design tokens
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(FOV, 1, 8, 5000);
  const controls = new OrbitControls(camera, canvas);
  Object.assign(controls, { enableDamping: !reduced, dampingFactor: .09, minDistance: 45, maxDistance: 2200, minPolarAngle: 0, maxPolarAngle: 1.36, screenSpacePanning: false, zoomToCursor: true, rotateSpeed: .7, zoomSpeed: 1.1 });
  // the same gestures as Google Earth: drag or one finger moves, right button (or Ctrl and drag) or two fingers turns and tilts
  controls.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.ROTATE }; controls.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_ROTATE };
  const stay = () => { const t = controls.target, x = Math.max(-215, Math.min(205, t.x)), z = Math.max(-125, Math.min(125, t.z)); if (x !== t.x || z !== t.z || t.y) { camera.position.add(new V(x - t.x, -t.y, z - t.z)); t.set(x, 0, z); } };   // the campus never slides out of sight

  // soft tropical sky dome with sun glow and ground bounce, made here so no picture has to be downloaded
  const skyScene = new THREE.Scene(), skyBall = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying vec3 v;void main(){v=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 v;void main(){vec3 sunD=normalize(vec3(-262.,205.,118.));vec3 hor=vec3(.96,.93,.86),zen=vec3(.34,.58,.90),grd=vec3(.48,.45,.40);vec3 col=v.y>0.?mix(hor,zen,pow(v.y,.52)):mix(hor*.72,grd,min(1.,-v.y*3.2));float sd=max(dot(v,sunD),0.);col+=vec3(1.,.95,.84)*(pow(sd,24.)*.35+pow(sd,180.)*1.2)*smoothstep(-.05,.15,v.y);gl_FragColor=vec4(col,1.);}' }));
  skyScene.add(skyBall); const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(skyScene).texture; pm.dispose();
  const sun = new THREE.DirectionalLight(), hemi = new THREE.HemisphereLight();
  sun.castShadow = true; sun.shadow.mapSize.setScalar(small ? 2048 : 4096); Object.assign(sun.shadow.camera, { left: -235, right: 235, top: 170, bottom: -170, near: 10, far: 800 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .35; sun.shadow.radius = 2.4;
  scene.add(sun, sun.target, hemi);

  // the city fades into the background colour with distance from the campus
  const uSky = { value: new THREE.Color() }, uTint = { value: new THREE.Color('#fff') };
  const fade = (m) => { m.onBeforeCompile = (s) => { s.uniforms.uSky = uSky; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <project_vertex>', '#include <project_vertex>\nvec4 wAt=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nwAt=instanceMatrix*wAt;\n#endif\nvAt=(modelMatrix*wAt).xyz;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;uniform vec3 uSky;').replace('#include <dithering_fragment>', '#include <dithering_fragment>\nfloat away=smoothstep(205.,430.,length(vAt.xz*vec2(1.,1.12)));gl_FragColor.rgb=mix(gl_FragColor.rgb,uSky,.1+.9*away);'); }; return m; };
  const std = (o) => new THREE.MeshStandardMaterial({ roughness: .9, metalness: 0, ...o });
  const leafy = (m) => { const old = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { old.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vLeaf;').replace('#include <begin_vertex>', '#include <begin_vertex>\n#ifdef USE_INSTANCING\nvLeaf=(instanceMatrix*vec4(position,1.)).xyz;\n#else\nvLeaf=(modelMatrix*vec4(position,1.)).xyz;\n#endif'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vLeaf;float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}').replace('#include <color_fragment>', '#include <color_fragment>\nfloat far=1.-smoothstep(.25,1.1,length(fwidth(vLeaf)));float sp=h3(floor(vLeaf*1.7))*.6+h3(floor(vLeaf*3.7+4.))*.4;diffuseColor.rgb*=1.+(sp-.5)*.62*far;'); }; return m; };
  const yellow = (m) => { m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb*=min(1.05,dot(vColor.rgb,vec3(.34,.46,.2))*1.12+.06);'); }; return m; };  // the destination is one colour, roof included
  const M = { solid: std({ vertexColors: true }), glass: std({ vertexColors: true, roughness: .22, metalness: .1, envMapIntensity: 1.6 }), lit: new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }), goalSolid: yellow(std({ vertexColors: true, color: PAINT.goal, emissive: PAINT.goal, emissiveIntensity: .1 })), hoverSolid: std({ vertexColors: true, color: '#dfe5ff' }), rooms: std({ vertexColors: true }), city: fade(std({ vertexColors: true })), cityGround: fade(std({})), cityLeaf: leafy(fade(std({ vertexColors: true }))), leaf: leafy(std({ vertexColors: true, roughness: 1 })), palm: std({ vertexColors: true, side: THREE.DoubleSide, roughness: 1 }), thing: std({ vertexColors: true, roughness: .5 }) };

  const root = { ground: new THREE.Group(), buildings: new THREE.Group(), trees: new THREE.Group(), things: new THREE.Group(), city: new THREE.Group(), letters: new THREE.Group(), blocks: new THREE.Group(), lamps: new THREE.Group(), rooms: new THREE.Group(), route: new THREE.Group() };
  Object.values(root).forEach((g) => scene.add(g)); root.blocks.visible = false;

  // ground
  const paint = paintGround(data, small), tex = new THREE.CanvasTexture(paint.canvas); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const [gx0, gy0, gx1, gy1] = paint.box, sg = new THREE.ShapeGeometry(new THREE.Shape(data.campus.map((q) => new THREE.Vector2(...q)))), sp = sg.attributes.position, su = sg.attributes.uv;
  for (let i = 0; i < sp.count; i++) su.setXY(i, (sp.getX(i) - gx0) / (gx1 - gx0), (sp.getY(i) - gy0) / (gy1 - gy0));
  sg.rotateX(-Math.PI / 2); const groundMat = grain(std({ map: tex })), ground = new THREE.Mesh(sg, groundMat); ground.receiveShadow = true; root.ground.add(ground);
  const frontage = new Mesh(), edge = new Mesh(), campus = ccw(data.campus); edge.prism(campus, -.5, 0, C.trim, { top: false });
  // the campus wall, open at the three entrances
  const gates = data.places.filter((p) => p.kind === 'gate').map((p) => p.p);
  campus.forEach((a, i) => { const b = campus[(i + 1) % campus.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]), t = Math.atan2(b[1] - a[1], b[0] - a[0]), n = Math.max(1, Math.round(L / 3)); for (let k = 0; k < n; k++) { const s = (k + .5) / n, x = a[0] + (b[0] - a[0]) * s, y = a[1] + (b[1] - a[1]) * s; if (gates.some((g) => Math.hypot(g[0] - x, g[1] - y) < 9)) continue; (y < -60 && Math.abs(x) < 39 ? frontage : edge).box(x - Math.sin(t) * .3, y + Math.cos(t) * .3, 0, 1.5, L / n + .02, .22, t, C.trim); } });
  const e = new THREE.Mesh(edge.build(), M.solid); e.castShadow = e.receiveShadow = true; root.ground.add(e);

  const frontWall = new THREE.Mesh(frontage.build(), M.solid);
  frontWall.castShadow = frontWall.receiveShadow = true;
  root.ground.add(frontWall);

  // city
  const ct = new THREE.CanvasTexture(paintCity(data)); ct.colorSpace = THREE.SRGBColorSpace; ct.anisotropy = 4; M.cityGround.map = ct;
  const cg = new THREE.Mesh(new THREE.PlaneGeometry(1040, 1040).rotateX(-Math.PI / 2), M.cityGround); cg.position.y = -.5; root.city.add(cg);
  const grey = new Mesh(), real = new Mesh();
  for (const [h, hex, f] of data.city) { const p = []; for (let i = 0; i < f.length; i += 2) p.push([f[i], f[i + 1]]); const q = ccw(p), roof = col('#' + hex), hsl = {}; roof.getHSL(hsl); roof.setHSL(hsl.h, Math.min(.5, hsl.s), Math.min(.82, .3 + hsl.l * .62)); grey.prism(q, -.5, h, C.cityBlock); real.prism(q, -.5, h, col('#ece6db'), { top: roof }); }
  const cityGeo = grey.build(), greyC = cityGeo.attributes.color, realC = real.build().attributes.color, cityMesh = new THREE.Mesh(cityGeo, M.city); root.city.add(cityMesh);

  // buildings
  const list = data.buildings.map(makeBuilding), meshes = [];
  const blocks = new Mesh();
  for (const b of list) {
    b.group = new THREE.Group(); b.group.userData.b = b;
    for (const part of b.parts) {
      part.group = new THREE.Group(); b.group.add(part.group);
      for (const kind of ['solid', 'glass', 'lit']) if (part[kind].p.length) { const m = new THREE.Mesh(part[kind].build(), M[kind]); m.userData = { b, kind }; if (kind === 'lit') m.visible = false; else { m.castShadow = kind === 'solid'; m.receiveShadow = true; meshes.push(m); } part[`${kind}Mesh`] = m; part.group.add(m); }
    }
    root.buildings.add(b.group);
    for (const p of [b.p, b.p2].filter(Boolean)) blocks.prism(ccw(p), b.style === 'bridge' ? 4 : 0, b.height, C.trim);
    if (b.sign) {      // a name on the edge of the roof, as in the photos; it faces east
      const [x, y, z, t] = b.sign, cv = document.createElement('canvas'); cv.width = 512; cv.height = 160; const g = cv.getContext('2d'); g.textAlign = 'center'; g.fillStyle = '#e9c46a'; g.font = '700 104px Georgia, serif'; g.fillText(t[0], 256, 92); g.fillStyle = '#ffffff'; g.font = '600 46px system-ui, sans-serif'; g.fillText(t[1], 256, 146);
      const T = new THREE.CanvasTexture(cv); T.colorSpace = THREE.SRGBColorSpace; const s = new THREE.Mesh(new THREE.PlaneGeometry(2.56, .8).rotateX(-.3).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ map: T, transparent: true, depthWrite: false })); s.position.set(x, z, -y); s.renderOrder = 3; b.group.add(s);
    }
    if (b.letterAt && b.name) {
      const cv = document.createElement('canvas'); cv.width = cv.height = 256; const g = cv.getContext('2d'); g.font = '700 215px "Kantumruy Pro", system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; const t = b.letter || b.id, mt = g.measureText(t); g.fillStyle = '#ffffff'; g.fillText(t, 128, 128 + (mt.actualBoundingBoxAscent - mt.actualBoundingBoxDescent) / 2);
      const q = bounds(b.p), s = Math.min(13, Math.max(8.5, Math.min(q[2] - q[0], q[3] - q[1]) * .86)), T = new THREE.CanvasTexture(cv); T.colorSpace = THREE.SRGBColorSpace; T.anisotropy = 8;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(s, s).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: T, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 })); m.position.set(b.letterAt[0], b.letterAt[2] + .25, -b.letterAt[1]); m.renderOrder = 4; m.userData.day = ['red', 'rust', 'dark'].includes(b.roof) ? '#ffffff' : '#14262d'; b.letterMesh = m; root.letters.add(m);
    }
  }
  const bm = new THREE.Mesh(blocks.build(), std({ color: '#f2efe8' })); root.blocks.add(bm);

  // trees and vehicles, drawn as instances
  const spread = (geo, mat, items, to, shadow = true) => { const m = new THREE.InstancedMesh(geo, mat, items.length), o = new THREE.Object3D(), c = new THREE.Color(); items.forEach((it, i) => { const { x, y, s, sy, turn, color, h = 0 } = it; o.position.set(x, h, -y); o.scale.set(s, sy || s, s); o.rotation.set(0, turn || 0, 0); o.updateMatrix(); m.setMatrixAt(i, o.matrix); m.setColorAt(i, c.set(color)); }); m.castShadow = shadow; m.receiveShadow = shadow; m.frustumCulled = false; to.add(m); return m; };
  const crownOf = (n, mid, seed) => { const out = [[0, mid, 0, .6]]; for (let i = 0; i < n; i++) { const a = i * 2.4 + seed, r = .34 + .3 * ((i * .618) % 1), y = .78 + .44 * ((i * .382 + seed) % 1); out.push([Math.cos(a) * r, y - r * .12, Math.sin(a) * r, .3 + .13 * ((i * .73 + seed) % 1)]); } return out; };
  const crown = crownOf(small ? 5 : 10, .94, .3), crown2 = crownOf(small ? 5 : 9, 1.02, 1.7);
  const big = [], big2 = [], palms = []; const leafColor = () => PAINT.leaf[(rng() * 4) | 0];
  for (const [x, y, r] of data.trees) {
    const garden = x > -122 && x < 45 && y > 12 && y < 41, front = Math.abs(x) < 18 && y < -28;
    const it = { x, y, turn: rng() * 6.28, s: r * 1.06, sy: (r * 1.25 + 1.6) * (.9 + rng() * .25), color: leafColor() };
    if ((garden || front) && r < 2.9 && rng() < .55) palms.push({ ...it, s: 2.6 + rng() * .8, sy: 4.6 + rng() * 2.4, color: PAINT.palm }); else (rng() < .5 ? big : big2).push(it);
  }
  const treeMats = [M.leaf, M.palm]; // trees never hide the route: see the stencil note at the route
  treeMats.forEach((m) => Object.assign(m, { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc }));
  const t1 = treeShape(crown, small ? 1 : 2), t2 = treeShape(crown2, small ? 1 : 2);
  [spread(t1, M.leaf, big, root.trees), spread(t2, M.leaf, big2, root.trees), spread(palmShape(), M.palm, palms, root.trees)].forEach((m, i) => { m.renderOrder = 3; m.userData.crown = i < 2 ? .34 : 0; });      // crown: where the leaves begin, as a part of the height
  const far = treeShape(crownOf(3, .92, .9), 1, col('#c9c9c4')), cityTrees = data.cityTrees.map(([x, y, r]) => ({ x, y, s: r * .95, sy: r * 1.5, turn: rng() * 6, color: '#ffffff', h: -.5 })), cityLeaf = spread(far, M.cityLeaf, cityTrees, root.city, false);
  const cars = [], motos = [], shades = ['#ffffff', '#f2f2f0', '#d8dbdc', '#5b6468', '#33393c', '#aab3b6', '#e9e4da'];
  for (const [a, b, y, , full, kind] of data.bays) for (let x = a + (kind === 'car' ? 1.3 : .4); x < b; x += kind === 'car' ? 2.6 : .85) if (rng() < full) (kind === 'car' ? cars : motos).push({ x, y: y + (rng() - .5) * .5, s: 1, turn: Math.PI / 2 + (rng() < .5 ? Math.PI : 0) + (rng() - .5) * .08, color: shades[(rng() * shades.length) | 0] });
  for (const [x, a, b] of data.baysNS) for (let y = a; y < b; y += .85) if (rng() < .8 && Math.abs(y - 40.5) > 3) motos.push({ x, y, s: 1, turn: (rng() - .5) * .1, color: ['#33393c', '#b5483f', '#ffffff', '#5b6468', '#3f5f8a'][(rng() * 5) | 0] });
  const parkedCars = spread(carShape(), M.thing, cars, root.things); spread(motoShape(), M.thing, motos, root.things);

  // Remove only the instances the loaded entrance replaces. Preserve all other
  // transforms and colours, including the original vehicle and tree randomisation.
  function replaceForecourt(canopy) {
    leafy(canopy.material);
    frontWall.visible = false;
    function filter(mesh, replaced) {
      const matrix = new THREE.Matrix4(), colour = new THREE.Color();
      let kept = 0;
      for (let i = 0; i < mesh.count; ++i) {
        mesh.getMatrixAt(i, matrix);
        if (replaced(matrix.elements[12], -matrix.elements[14])) continue;
        mesh.getColorAt(i, colour);
        mesh.setMatrixAt(kept, matrix);
        mesh.setColorAt(kept++, colour);
      }
      mesh.count = kept;
      mesh.instanceMatrix.needsUpdate = mesh.instanceColor.needsUpdate = true;
    }
    root.trees.children.forEach(m => filter(m, inEntranceGarden));
    filter(parkedCars, (x, y) => y < -34 && x >= -73 && x < 78);
  }

  // evening: pools of lamp light along the paths
  { const cv = document.createElement('canvas'); cv.width = cv.height = 64; const g = cv.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,214,150,.85)'); r.addColorStop(.35, 'rgba(255,196,120,.34)'); r.addColorStop(1, 'rgba(255,190,110,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64);
    const at = []; for (const w of data.roads) for (let i = 1; i < w.p.length; i++) { const [a, b] = [w.p[i - 1], w.p[i]], L = Math.hypot(b[0] - a[0], b[1] - a[1]); for (let s = 9; s < L; s += 19) { const q = [a[0] + ((b[0] - a[0]) * s) / L, a[1] + ((b[1] - a[1]) * s) / L]; if (!at.some((o) => Math.hypot(o[0] - q[0], o[1] - q[1]) < 12)) at.push(q); } }
    const T = new THREE.CanvasTexture(cv); T.colorSpace = THREE.SRGBColorSpace; const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(27, 27).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: T, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: .42 }), at.length), o = new THREE.Object3D(); at.forEach((q, i) => { o.position.set(q[0], .12, -q[1]); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.frustumCulled = false; root.lamps.add(m); root.lamps.visible = false; }

  // ---- route ribbon. Where it is in front of buildings it marks the stencil, and trees skip those pixels; behind buildings it shows faintly
  const flow = { value: 0 }; const chevron = (() => { const cv = document.createElement('canvas'); cv.width = 128; cv.height = 64; const g = cv.getContext('2d'); g.fillStyle = PAINT.route; g.fillRect(0, 0, 128, 64); g.strokeStyle = 'rgba(255,255,255,.95)'; g.lineWidth = 11; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(48, 16); g.lineTo(66, 32); g.lineTo(48, 48); g.stroke(); const T = new THREE.CanvasTexture(cv); T.wrapS = THREE.RepeatWrapping; T.colorSpace = THREE.SRGBColorSpace; T.anisotropy = 8; return T; })();
  const basic = (o) => new THREE.MeshBasicMaterial({ toneMapped: false, side: THREE.DoubleSide, ...o });
  const mark = { stencilWrite: true, stencilRef: 1, stencilZPass: THREE.ReplaceStencilOp }, skip = { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc };
  const R = { line: basic({ map: chevron, ...mark }), rim: basic({ color: '#ffffff', ...mark }), ghost: basic({ color: PAINT.route, transparent: true, opacity: .34, depthTest: false, depthWrite: false, ...skip }) };
  const ribbon = (p, w, y, long = 7) => { const pos = [], uv = [], idx = []; let s = 0; p.forEach((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l; if (i) s += Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]); const h = q[2] ?? 0; for (const d of [1, -1]) { pos.push(q[0] + nx * w * d, y + h, -(q[1] + ny * w * d)); uv.push(s / long, d > 0 ? 1 : 0); } if (i) { const k = i * 2; idx.push(k - 2, k - 1, k, k, k - 1, k + 1); } }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); return g; };
  const disc = (r, c, o) => { const m = new THREE.Mesh(new THREE.CircleGeometry(r, 40).rotateX(-Math.PI / 2), basic({ color: c, ...o })); m.renderOrder = 2; return m; };
  const you = new THREE.Group(); you.add(disc(2.9, '#ffffff', mark), disc(2.1, PAINT.route, mark)); you.children[1].position.y = .05; const pulse = disc(2.9, PAINT.route, { transparent: true, opacity: .3, depthWrite: false }); you.add(pulse); you.position.y = .7; you.visible = false; scene.add(you);
  let points = null, along = [], total = 0;
  // Add the two grade breaks even when route simplification leaves a single
  // straight segment from the pedestrian gate to the drive.
  const entranceRise = (x, y) => x >= -2.5 && x <= 12.5 && y >= -69
    ? .9 * Math.max(0, Math.min(1, (-y - 51.5) / 12)) : 0;
  function gradedRoute(path) {
    const line = [];
    for (const q of path) {
      const a = line.at(-1);
      if (a && q[1] !== a[1]) {
        for (const y of q[1] > a[1] ? [-63.5, -51.5] : [-51.5, -63.5]) {
          const t = (y - a[1]) / (q[1] - a[1]);
          const x = a[0] + (q[0] - a[0]) * t;
          if (t > 0 && t < 1 && x >= -2.5 && x <= 12.5) line.push([x, y, entranceRise(x, y)]);
        }
      }
      line.push([q[0], q[1], q[2] ?? entranceRise(q[0], q[1])]);
    }
    return line;
  }
  function setRoute(p, inner) {
    if (p) p = gradedRoute(p);
    root.route.traverse((m) => m.geometry && m.geometry.dispose()); root.route.clear(); points = p; you.visible = !!p; wake(9);
    if (!p) return;
    const add = (g, m, o) => { const x = new THREE.Mesh(g, m); x.renderOrder = o; root.route.add(x); return x; };
    add(ribbon(p, 1.75, .55), R.rim, 1.8); add(ribbon(p, 1.2, .62), R.line, 2); add(ribbon(p, 1.2, .62), R.ghost, 5);
    if (inner) { add(ribbon(inner, .52, .1), R.rim, 1.8).userData.inner = 1; add(ribbon(inner, .36, .14), R.line, 2).userData.inner = 1; }
    root.route.children.forEach((m) => { if (m.userData.inner) m.visible = floor !== null; });
    along = [0]; for (let i = 1; i < p.length; i++) along.push(along[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); total = along[along.length - 1];
    you.position.set(p[0][0], .7 + p[0][2], -p[0][1]); if (ex.mode === 'walk') layLine();
  }
  // on foot the route is a narrow line on the floor itself: over steps, ramps and raised paving
  const line = new THREE.Group(); scene.add(line); const flat = (o) => basic({ ...o, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), F = { rim: flat({ color: '#ffffff' }), line: flat({ map: chevron }) };
  function layLine() {
    line.children.forEach((m) => m.geometry.dispose()); line.clear(); if (!points) return;
    const p = []; for (let d = 0; d < total; d += .5) p.push(at(d).p); p.push(at(total).p); const g = p.map((q) => ex.height(q[0], -q[1])), h = (i) => Math.max(...[-1, 0, 1].map((k) => g[Math.max(0, Math.min(g.length - 1, i + k))])); p.forEach((q, i) => { q[2] = h(i); });
    [[.62, .07, F.rim], [.46, .09, F.line]].forEach(([w, y, m], i) => { const x = new THREE.Mesh(ribbon(p, w, y, 2.6), m); x.renderOrder = 1 + i * .1; line.add(x); });
  }
  const at = (d) => { d = Math.max(0, Math.min(total, d)); let i = 1; while (i < along.length - 1 && along[i] < d) i++; const t = (d - along[i - 1]) / (along[i] - along[i - 1] || 1), a = points[i - 1], b = points[i]; return { p: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], dir: Math.atan2(b[1] - a[1], b[0] - a[0]) }; };

  // ---- light
  const bareGround = () => { const T = new THREE.CanvasTexture(paintGround(data, true, false).canvas); T.colorSpace = THREE.SRGBColorSpace; T.anisotropy = 8; return T; };   // for the picture without trees
  let light = 'day';
  function setLight(name) {
    light = name; const L = LIGHTS[name], night = L.lamps > 0;
    scene.background = col(L.sky); uSky.value.set(L.sky).convertLinearToSRGB(); sun.color.set(L.sun); sun.intensity = L.sunPower; sun.position.set(...L.sunAt); hemi.color.set(L.above); hemi.groundColor.set(L.below); hemi.intensity = L.fill; scene.environmentIntensity = L.env;
    root.lamps.visible = night; root.letters.children.forEach((m) => m.material.color.set(night ? '#ffffff' : m.userData.day)); M.city.color.set(L.tint); M.cityGround.color.set(L.tint); cityTint(); ex.night(night); list.forEach((b) => b.parts.forEach((p) => { if (p.litMesh) p.litMesh.visible = night; })); you.children[0].material.color.set('#ffffff');
    renderer.shadowMap.needsUpdate = true; draw();
  }
  let cityReal = false; const cityTint = () => M.cityLeaf.color.set(cityReal ? '#8fa574' : PAINT.cityLeaf).multiply(col(LIGHTS[light].tint));
  function setCity(realColours) { cityReal = realColours; cityGeo.setAttribute('color', cityReal ? realC : greyC); cityTint(); draw(); }

  function setLabels(v) { root.letters.visible = v; draw(); }          // the letters on the roofs

  // ---- choosing a building, opening a floor
  let goal = null, hover = null, floor = null; const H = list.find((b) => b.id === 'H');
  const skin = (b) => b.parts.forEach((p) => { if (p.solidMesh) p.solidMesh.material = b === goal && !['natur', 'pavilion'].includes(b.style) && !(b === H && floor !== null) ? M.goalSolid : b === hover ? M.hoverSolid : M.solid; });
  function setGoal(b) { const old = goal; goal = b || null; if (old) skin(old); if (goal) skin(goal); draw(); }
  function setHover(b) { if (b === hover) return; const old = hover; hover = b; if (old) skin(old); if (hover) skin(hover); draw(); }
  const roomMeshes = [0, 1, 2, 3].map((f) => { const m = new THREE.Mesh(makeRooms(f), M.rooms); m.castShadow = m.receiveShadow = true; m.visible = false; root.rooms.add(m); return m; });
  const goalRoom = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), basic({ color: PAINT.goal, transparent: true, opacity: .8, depthWrite: false })); goalRoom.visible = false; root.rooms.add(goalRoom);
  function setFloor(f, room = -1) {
    floor = f; H.parts.forEach((p) => { p.group.visible = f === null || p.floor < f; }); roomMeshes.forEach((m, i) => { m.visible = i === f; }); H.letterMesh.visible = f === null; skin(H);
    goalRoom.visible = f !== null && room >= 0; if (goalRoom.visible) { const a = ROOMS.cuts[room], b = ROOMS.cuts[room + 1]; goalRoom.scale.set(b - a - .34, 1, ROOMS.y1 - ROOMS.hall - .34); goalRoom.position.set((a + b) / 2, levelY(f) + .1, -(ROOMS.hall + ROOMS.y1) / 2); }
    root.route.children.forEach((m) => { if (m.userData.inner) m.visible = f !== null; }); renderer.shadowMap.needsUpdate = true; draw();
  }

  // ---- camera
  let w = 1, h = 1, pad = { l: 0, r: 0, t: 0, b: 0 }, tween = null;
  const dirOf = (az, tilt) => new V(Math.sin(tilt) * Math.sin(az), Math.cos(tilt), Math.sin(tilt) * Math.cos(az));
  function frame(pts, az, tilt, margin = 1.06, above = 0, beside = 0) {   // the closest view from this angle that shows every point in the free part of the screen, with so many pixels left empty at the top and on the right
    const ty = Math.tan((FOV * Math.PI) / 360), fw = Math.max(.2, (w - pad.l - pad.r - beside) / w), fh = Math.max(.2, (h - pad.t - pad.b - above) / h), dir = dirOf(az, Math.max(.001, tilt));
    const up = new V(0, 1, 0), right = new V().crossVectors(up, dir).normalize(), top = new V().crossVectors(dir, right), c = new V(); pts.forEach((p) => c.add(p)); c.divideScalar(pts.length);
    let d = 100;
    for (let k = 0; k < 14; k++) { d = 0; for (const p of pts) { const v = p.clone().sub(c), z = v.dot(dir); d = Math.max(d, (Math.abs(v.dot(right)) * margin) / (ty * camera.aspect * fw) + z, (Math.abs(v.dot(top)) * margin) / (ty * fh) + z); }
      let a = 1e9, b = -1e9, e2 = 1e9, f2 = -1e9; for (const p of pts) { const v = p.clone().sub(c), z = d - v.dot(dir), X = v.dot(right) / z, Y = v.dot(top) / z; a = Math.min(a, X); b = Math.max(b, X); e2 = Math.min(e2, Y); f2 = Math.max(f2, Y); } c.addScaledVector(right, ((a + b) / 2) * d).addScaledVector(top, ((e2 + f2) / 2) * d); }
    return { target: c.addScaledVector(top, (above / h) * ty * d).addScaledVector(right, (beside / h) * ty * d), d, az, tilt: Math.max(.001, tilt) };
  }
  const onGround = (v) => { const s = v.target.y / Math.cos(v.tilt); v.target.addScaledVector(dirOf(v.az, v.tilt), -s); v.d += s; return v; };      // the same picture, turning around a point on the ground: stay() would move any other point there, and the picture with it
  // where a point (metres, height) will be on the screen once the camera stands at view v
  function seenFrom(v, q, z) {
    const dir = dirOf(v.az, v.tilt), right = new V().crossVectors(new V(0, 1, 0), dir).normalize(), top = new V().crossVectors(dir, right), p = new V(q[0], z, -q[1]).sub(v.target), k = h / 2 / Math.tan((FOV * Math.PI) / 360) / (v.d - p.dot(dir));
    return [(w + pad.l - pad.r) / 2 + p.dot(right) * k, (h + pad.t - pad.b) / 2 - p.dot(top) * k];
  }
  const now = () => { const o = camera.position.clone().sub(controls.target), d = o.length(); return { target: controls.target.clone(), d, az: Math.atan2(o.x, o.z), tilt: Math.acos(Math.min(1, o.y / d)) }; };
  const place = (v) => { controls.target.copy(v.target); camera.position.copy(v.target).addScaledVector(dirOf(v.az, v.tilt), v.d); camera.lookAt(v.target); };
  const ease = (t) => (t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
  function fly(to, ms = 950, then) { if (ex.mode) { const p = to.target.clone().addScaledVector(dirOf(to.az, to.tilt), to.d); ex.exit({ x: p.x, y: p.y, z: p.z, yaw: to.az, pitch: to.tilt - Math.PI / 2 }, ms && 1300, () => { place(to); controls.update(); then && then(); }); return; } if (reduced || !ms) { place(to); controls.update(); draw(); then && then(); return; } const from = now(); let da = to.az - from.az; da = ((da + Math.PI * 3) % (Math.PI * 2)) - Math.PI; tween = { from, to, da, t0: performance.now(), ms, then }; wake(.1); }
  const corners = (p, hh = 0) => { const [a, b, c, d] = bounds(p); return [a, c].flatMap((x) => [b, d].flatMap((y) => [new V(x, 0, -y), new V(x, hh, -y)])); };
  const upright = () => (w - pad.l - pad.r) / (h - pad.t - pad.b) < 1.2;      // a phone held upright looks along the campus from the east entrance
  const views = {
    campus: () => frame(corners([[-197, -92], [187, 97]], 8), upright() ? 1.36 : .2, upright() ? .62 : .86, 1.02), top: () => frame(corners([[-197, -97], [187, 97]]), upright() ? Math.PI / 2 : 0, .001, 1.03),
    building: (b) => frame([...corners(b.p, b.height + 5), ...(points ? [new V(points[points.length - 1][0], 0, -points[points.length - 1][1])] : [])], upright() ? .9 : -.42, .95, 1.5), floor: (f) => frame(corners([[ROOMS.x0 - 1, 42], [ROOMS.x1 + 1, 57]], levelY(f)).map((v) => v.setY(levelY(f))), upright() ? 1.25 : -.16, upright() ? .5 : .66, 1.12),
    // name: { p, z, fits(x, y) } of the destination's label. If a button would cover it, the view leaves just enough room above or beside the route
    route: (name) => {
      const clear = (...f) => { const v = onGround(frame(...f)); if (name) for (let n = 0; n < 160; n += 8) for (const room of n ? [[n, 0], [0, n], [n, n / 2], [n / 2, n], [n, n]] : [[0, 0]]) { const u = n ? onGround(frame(...f, ...room)) : v; if (u.d < v.d * 1.5 && name.fits(...seenFrom(u, name.p, name.z))) return u; } return v; };      // never so far away that the route gets hard to read
      // A's long west wing would shrink the short entrance walk to a few pixels.
      if (goal?.id === 'A' && Math.abs(points[0][0]) < 2 && points[0][1] < -65) {
        return clear([...corners([[-17, -9], [20, 6]], 20), ...corners([[-12, -72], [15, -35]], 6)], .04, .84, 1.17);
      }
      return clear([...points.map((q) => new V(q[0], 0, -q[1])), ...(goal ? corners(goal.p, goal.height) : [])], upright() ? 1.36 : .16, upright() ? .6 : .82, 1.16);
    },
    spot: (p) => onGround(frame(corners([[p[0] - 30, p[1] - 30], [p[0] + 30, p[1] + 30]], 4), upright() ? 1.36 : .16, upright() ? .6 : .82)),      // one place from close by, when there is nowhere to walk
    leg: (a, b) => { const m = Math.atan2(b[1] - a[1], b[0] - a[0]); return frame([a, b, [(a[0] + b[0]) / 2 + 12, (a[1] + b[1]) / 2], [(a[0] + b[0]) / 2 - 12, (a[1] + b[1]) / 2]].map((q) => new V(q[0], 0, -q[1])), m - Math.PI / 2, .84, 1.45); },
  };

  // ---- on foot and as a drone (explore.js), and turning slowly around one point
  const ex = makeExplore({ scene, camera, controls, canvas, data, list, uSky, reduced, small, draw: () => draw(), onManual: () => halt(), onTone: (v) => { renderer.toneMappingExposure = v; }, onMode: (m) => {
    const foot = m === 'walk'; root.route.visible = !foot; line.visible = foot; you.scale.setScalar(foot ? 1e-4 : 1); if (foot) layLine();      // at eye level the route lies on the ground, and trees may stand in front of it
  }, solids: () => { const meshes = [], trunks = new Set(root.trees.children); const add = (o) => o.traverse((m) => { if (m.isMesh && m.layers.test(camera.layers) && !trunks.has(m) && m !== ground && !m.userData.flat) { let v = true; for (let q = m; q && v; q = q.parent) v = q.visible; if (v) meshes.push(m); } }); for (const g of scene.children) if (![root.city, root.trees, root.letters, root.lamps, root.route, root.blocks, root.rooms, you, line, ex.sky].includes(g)) add(g); return [meshes, root.trees.children, gates]; } });
  const circle = (b) => { const v = now(), pts = b && [...corners(b.p, b.height)]; if (!b) return { ...v, target: new V(Math.max(-190, Math.min(180, v.target.x)), 0, Math.max(-92, Math.min(92, v.target.z))), d: Math.max(120, v.d), tilt: Math.max(.86, Math.min(1.2, v.tilt)) }; let best = null; for (let i = 0; i < 6; i++) { const f = frame(pts, (i * Math.PI) / 6, 1, 1.25); if (!best || f.d > best.d) best = f; } const c = bounds(b.p); return { target: new V((c[0] + c[2]) / 2, 0, -(c[1] + c[3]) / 2), d: best.d, az: v.az, tilt: 1 }; };
  function spin(on, b) { if (!on) { controls.autoRotate = false; return; } controls.autoRotateSpeed = .8; controls.autoRotate = true; fly(circle(b)); }
  const halt = () => { if (walking) { const f = walking.end; walking = null; f && f(false); } };
  // the stick and the keys move the map too: along the ground, faster from higher up
  function slide(dt) { const v = now(), k = v.d * .6 * dt * (ex.drive.fast ? 2 : 1), l = Math.max(1, Math.hypot(ex.drive.x, ex.drive.y)), x = (ex.drive.x / l) * k, y = (ex.drive.y / l) * k; v.az += ex.drive.turn * 1.1 * dt; v.target.x += Math.cos(v.az) * x - Math.sin(v.az) * y; v.target.z += -Math.sin(v.az) * x - Math.cos(v.az) * y; if (ex.drive.up) v.d = Math.max(controls.minDistance, Math.min(controls.maxDistance, v.d * (1 + ex.drive.up * dt * .9))); place(v); stay(); }

  // ---- drawing only when something changes
  let queued = false, until = 0, walking = null, last = 0, quarter = 0; const hooks = [];
  const face = (az) => { const q = Math.round(az / (Math.PI / 2)); if (q !== quarter) { quarter = q; root.letters.children.forEach((m) => { m.rotation.y = q * Math.PI / 2; }); } };   // roof letters turn to stay readable
  const draw = () => { if (!queued) { queued = true; requestAnimationFrame(tick); } };
  const wake = (s) => { until = Math.max(until, performance.now() + s * 1000); draw(); };
  function tick(t) {
    queued = false; const dt = Math.max(0, Math.min(.05, (t - last) / 1000)); last = t; let more = false;
    if (ex.mode) {
      if (walking && !ex.gliding) { walking.d += dt * walking.speed; const a = at(walking.d), b = at(walking.d + 5); ex.follow(a.p, b.p, dt); walking.on(walking.d, total); if (walking.d >= total) { const f = walking.end; walking = null; f && f(true); } more = true; }
      else more = ex.tick(dt) || !!walking;
    }
    else if (tween) { const k = Math.min(1, (performance.now() - tween.t0) / tween.ms), q = ease(k), { from, to, da } = tween; place({ target: from.target.clone().lerp(to.target, q), d: from.d * (to.d / from.d) ** q, az: from.az + da * q, tilt: from.tilt + (to.tilt - from.tilt) * q }); if (k >= 1) { const f = tween.then; tween = null; controls.update(); f && f(); } more = true; }
    else if (walking) { walking.d += dt * walking.speed; const a = at(walking.d), ahead = at(walking.d + 14); let turn = Math.atan2(ahead.p[1] - a.p[1], ahead.p[0] - a.p[0]) - Math.PI / 2; if (walking.d + 14 >= total) turn = walking.az; let da = ((turn - walking.az + Math.PI * 3) % (Math.PI * 2)) - Math.PI; walking.az += da * Math.min(1, dt * 1.7); you.position.set(a.p[0], .7 + entranceRise(...a.p), -a.p[1]); place({ target: new V(a.p[0], 2, -a.p[1]), d: small ? 105 : 92, az: walking.az, tilt: 1.02 }); walking.on(walking.d, total); if (walking.d >= total) { const f = walking.end; walking = null; f && f(true); } more = true; }
    else { if (ex.busy) { slide(dt); more = true; } more = controls.update(dt) || controls.autoRotate || more; }
    if ((performance.now() < until || walking) && !reduced) { more = true; chevron.offset.x -= dt * (ex.mode === 'walk' ? .5 : 1.1); const k = (t % 1800) / 1800; pulse.scale.setScalar(1 + k * 1.6); pulse.material.opacity = .32 * (1 - k); }
    const az = ex.mode ? ex.pose.yaw : Math.atan2(camera.position.x - controls.target.x, camera.position.z - controls.target.z); face(az);
    renderer.render(scene, camera); hooks.forEach((f) => f(az)); if (more) draw();
  }
  controls.addEventListener('change', () => { if (!tween && !walking && !ex.mode) stay(); draw(); }); controls.addEventListener('start', () => { tween = null; halt(); });
  function resize(W2, H2, p) { w = Math.max(1, W2); h = Math.max(1, H2); pad = { ...pad, ...p }; renderer.setSize(w, h, false); camera.aspect = w / h; camera.setViewOffset(w, h, -(pad.l - pad.r) / 2, (pad.b - pad.t) / 2, w, h); camera.updateProjectionMatrix(); draw(); }

  // ---- screen position of a point, and what is under the pointer
  const tmp = new V(), ray = new THREE.Raycaster(); ray.layers.enable(1);
  const project = (x, y, z = 0) => { tmp.set(x, z, -y).project(camera); return { x: ((tmp.x + 1) / 2) * w, y: ((1 - tmp.y) / 2) * h, ok: tmp.z < 1 }; };
  const pick = (px, py) => { ray.setFromCamera(new THREE.Vector2((px / w) * 2 - 1, 1 - (py / h) * 2), camera); const hit = ray.intersectObjects(meshes.filter((m) => m.parent.visible), false)[0]; return hit && hit.object.userData.b.name ? hit.object.userData.b : null; };

  // ---- still pictures for the design pages, taken with the same renderer
  function still(target, view, set) {
    const keep = { v: now(), w, h, pad: { ...pad }, light, floor, goal }, W = target.clientWidth, H2 = target.clientHeight, k = Math.min(2, devicePixelRatio || 1.5);
    resize(W, H2, { l: 0, r: 0, t: 0, b: 0 }); const undo = set ? set({ root, M, sun, hemi, groundMat, bareGround, renderer, meshes, setLight, setFloor, setGoal, you }) : null; const seen = view(views, frame, corners); place(seen); face(seen.az); camera.updateMatrixWorld(); const shown = you.visible; if (!points) you.visible = false; renderer.render(scene, camera);
    target.width = W * k; target.height = H2 * k; target.getContext('2d').drawImage(renderer.domElement, 0, 0, target.width, target.height); you.visible = shown; undo && undo(); resize(keep.w, keep.h, keep.pad); place(keep.v); face(keep.v.az); renderer.shadowMap.needsUpdate = true; renderer.render(scene, camera); draw();
  }
  setLight('day');
  return {
    list, H, views, replaceForecourt, setRoute, setLight, setCity, setLabels, setGoal, setHover, setFloor, fly, resize, project, pick, draw, wake, still, onDraw: (f) => hooks.push(f), levelY, renderer,
    zoom: (k) => { const v = now(); v.d = Math.max(controls.minDistance, Math.min(controls.maxDistance, v.d * k)); fly(v, 260); }, north: () => { const v = now(); v.az = -NORTH; fly(v, 500); }, look: now,
    rest: () => { until = 0; }, walk: (on, end) => { if (ex.mode) { const b = at(6).p; ex.go(ex.stand(points[0], b, true), 'walk', 1100); walking = { d: 0, speed: 6.5, on, end }; } else walking = { d: 0, speed: 26, az: at(0).dir - Math.PI / 2, on, end }; draw(); }, stop: halt,
    // the four ways to look: null (the map), walk, drone. at and to: where a walk starts and which way it faces
    get mode() { return ex.mode; }, drive: ex.drive, moved: () => { tween = null; halt(); draw(); }, spin, get spinning() { return controls.autoRotate; }, compass: () => ex.north(-NORTH), at: () => [ex.pose.x, -ex.pose.z], changed: () => { ex.forget(); if (ex.mode === 'walk') layLine(); }, explore: ex,
    // without a place, the walk starts at the first free spot of the route
    foot: (a, b, exact) => { halt(); if (!a) { let d = Math.min(5, total / 3); while (d < Math.min(20, total) && !ex.roomy(at(d).p[0], -at(d).p[1])) d += .5; a = at(d).p; b = at(d + 7).p; } tween = null; controls.autoRotate = false; ex.enter('walk', ex.stand(a, b, exact)); },
    drone: (a, b) => { halt(); tween = null; controls.autoRotate = false; if (a) { const yaw = Math.atan2(a[0] - b[0], b[1] - a[1]); ex.enter('drone', ex.hover(a[0] + Math.sin(yaw) * 34, -a[1] + Math.cos(yaw) * 34, yaw, 26)); return; } const v = now(); if (ex.mode) { ex.enter('drone', ex.hover(ex.pose.x + Math.sin(v.az) * 26, ex.pose.z + Math.cos(v.az) * 26, v.az, 30)); return; } const d = Math.max(60, Math.min(190, v.d * .5)); ex.enter('drone', { ...ex.hover(v.target.x + Math.sin(v.az) * d * .86, v.target.z + Math.cos(v.az) * d * .86, v.az, d * .5), pitch: -.42 }); },
    land: (ms) => { const p = ex.pose, k = ex.mode === 'drone' ? p.y / Math.tan(Math.max(.25, -p.pitch)) : 10; fly({ target: new V(Math.max(-190, Math.min(180, p.x - Math.sin(p.yaw) * Math.min(k, 120))), 0, Math.max(-92, Math.min(92, p.z - Math.cos(p.yaw) * Math.min(k, 120)))), d: 260, az: p.yaw, tilt: .9 }, ms); },
    get walking() { return !!walking; }, info: () => renderer.info.render, controls,
  };
}
