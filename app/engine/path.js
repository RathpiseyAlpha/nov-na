// Finds a walking route on the campus and puts it into words.
// The ground is cut into 1 m squares. Paths and roads are cheap to walk on, open ground costs more, buildings are closed.

const X0 = -200, Y0 = -100, W = 392, H = 200;
const CLOSED = 0;

const inside = (x, y, p) => {
  let hit = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [ax, ay] = p[i], [bx, by] = p[j];
    if ((ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit;
  }
  return hit;
};
const toSegment = (x, y, [ax, ay], [bx, by]) => {
  const L = (bx - ax) ** 2 + (by - ay) ** 2;
  const t = L ? Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L)) : 0;
  return Math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay));
};
const toPolygon = (x, y, p) => (inside(x, y, p) ? 0 : Math.min(...p.map((a, i) => toSegment(x, y, a, p[(i + 1) % p.length]))));

export function makePaths(data) {
  const cost = new Float32Array(W * H);
  const at = (x, y) => Math.floor(y - Y0) * W + Math.floor(x - X0);
  const each = (p, fn, pad = 0) => {
    const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
    for (let y = Math.max(Y0, Math.floor(Math.min(...ys) - pad)) + .5; y < Math.min(Y0 + H, Math.max(...ys) + pad); y++)
      for (let x = Math.max(X0, Math.floor(Math.min(...xs) - pad)) + .5; x < Math.min(X0 + W, Math.max(...xs) + pad); x++) fn(x, y);
  };
  const fill = (p, c) => each(p, (x, y) => { if (inside(x, y, p)) cost[at(x, y)] = c; });
  const G = data.ground;
  fill(data.campus, 2.2);
  G.lawn.forEach((p) => fill(p, 7));
  G.lot.forEach((p) => fill(p, 1.7));
  [G.court, ...G.pad, G.plaza].forEach((p) => fill(p, 1.4));
  [G.pitch, G.basin].forEach((p) => fill(p, CLOSED));
  for (const r of data.roads) for (let i = 1; i < r.p.length; i++) {
    const a = r.p[i - 1], b = r.p[i];
    each([a, b], (x, y) => { if (toSegment(x, y, a, b) < (r.k === 'road' ? 2.2 : 1.2) && inside(x, y, data.campus)) cost[at(x, y)] = 1; }, 3);
  }
  for (const b of data.buildings) if (b.style !== 'bridge') [b.p, b.p2].filter(Boolean).forEach((p) => fill(p, CLOSED));
  for (const o of data.open || []) fill(o.p, 1.2);      // open ground floors (with the id of the building) and paved lanes

  const nearestFree = (x, y) => {
    let best = null, bd = 1e9;
    for (let r = 1; r < 40 && !best; r += 3)
      for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) {
        const X = Math.floor(x) + .5 + i, Y = Math.floor(y) + .5 + j, d = Math.hypot(X - x, Y - y);
        if (X > X0 && X < X0 + W && Y > Y0 && Y < Y0 + H && cost[at(X, Y)] > 0 && d < bd) { bd = d; best = [X, Y]; }
      }
    return best;
  };

  // Dijkstra from the start; stops at the first goal square it reaches
  function walk(from, goals) {
    const start = nearestFree(...from);
    const done = new Uint8Array(W * H), dist = new Float32Array(W * H).fill(1e9), back = new Int32Array(W * H).fill(-1);
    const heap = [[0, at(...start)]];
    dist[heap[0][1]] = 0;
    const push = (n) => { heap.push(n); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => {
      const top = heap[0], last = heap.pop();
      if (heap.length) { heap[0] = last; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[i][0] <= heap[c][0]) break; [heap[i], heap[c]] = [heap[c], heap[i]]; i = c; } }
      return top;
    };
    while (heap.length) {
      const [d, c] = pop();
      if (done[c]) continue;
      done[c] = 1;
      if (goals.has(c)) {
        const out = [];
        for (let k = c; k !== -1; k = back[k]) out.push([X0 + (k % W) + .5, Y0 + Math.floor(k / W) + .5]);
        return out.reverse();
      }
      const cx = c % W, cy = (c / W) | 0;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        if (!i && !j) continue;
        const nx = cx + i, ny = cy + j, n = ny * W + nx;
        if (nx < 0 || ny < 0 || nx >= W || ny >= H || !cost[n] || done[n]) continue;
        if (i && j && (!cost[cy * W + nx] || !cost[ny * W + cx])) continue;
        const nd = d + (i && j ? 1.4142 : 1) * (cost[n] + cost[c]) / 2;
        if (nd < dist[n]) { dist[n] = nd; back[n] = c; push([nd, n]); }
      }
    }
    return null;
  }

  const simplify = (p, eps) => {
    if (p.length < 3) return p;
    const a = p[0], b = p[p.length - 1];
    let far = 0, k = 0;
    for (let i = 1; i < p.length - 1; i++) { const d = toSegment(...p[i], a, b); if (d > far) { far = d; k = i; } }
    return far > eps ? [...simplify(p.slice(0, k + 1), eps).slice(0, -1), ...simplify(p.slice(k), eps)] : [a, b];
  };
  const length = (p) => p.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), 0);
  const round = (p) => {   // soft corners, at most 4 m
    const out = [p[0]];
    for (let i = 1; i < p.length - 1; i++) {
      const cut = (a, b) => { const L = Math.hypot(a[0] - b[0], a[1] - b[1]), t = Math.min(.45, 4 / L); return [b[0] + (a[0] - b[0]) * t, b[1] + (a[1] - b[1]) * t]; };
      const s = cut(p[i - 1], p[i]), e = cut(p[i + 1], p[i]);
      for (let t = 0; t <= 1.001; t += .2) out.push([0, 1].map((k) => (1 - t) ** 2 * s[k] + 2 * t * (1 - t) * p[i][k] + t * t * e[k]));
    }
    return [...out, p[p.length - 1]];
  };

  function route(from, dest) {
    const goals = new Set();
    const door = dest.door || dest.building?.door;
    if (door) { const q = nearestFree(...door); goals.add(at(...q)); }
    else if (dest.shape) each(dest.shape, (x, y) => { if (cost[at(x, y)] > 0 && toPolygon(x, y, dest.shape) < 1.8) goals.add(at(x, y)); }, 3);
    else goals.add(at(...nearestFree(...dest.p)));
    const raw = walk(from, goals);
    if (!raw) return null;
    raw[0] = from;
    if (door) raw.push(door);
    // smooth as much as possible without cutting through a closed square
    const clear = (p) => p.every((b, i) => {
      if (!i) return true;
      const a = p[i - 1], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) * 2);
      for (let k = 0; k <= n; k++) if (!cost[at(a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n)] && i < p.length - 1) return false;
      return true;
    });
    const line = [1.1, .7, .4, 0].map((e) => round(simplify(raw, e))).find(clear) || raw;
    return { points: line, corners: simplify(raw, 5), metres: Math.round(length(line)) };
  }

  // Corners → legs: which way to turn, how far to go, and the building you turn at
  function legs(r, dest) {
    const c = r.corners, out = [];
    for (let i = 1; i < c.length; i++) {
      const m = Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]);
      let turn = 'straight';
      if (i > 1) {
        const a = Math.atan2(c[i - 1][1] - c[i - 2][1], c[i - 1][0] - c[i - 2][0]), b = Math.atan2(c[i][1] - c[i - 1][1], c[i][0] - c[i - 1][0]);
        let d = ((b - a) * 180) / Math.PI; d = ((d + 540) % 360) - 180;
        turn = d > 28 ? 'left' : d < -28 ? 'right' : 'straight';
      }
      const under = m > 6 && (data.open || []).find((o) => o.id && o.id !== (dest.building && dest.building.id) && [.1, .2, .3, .4, .5, .6, .7, .8, .9].filter((k) => inside(c[i - 1][0] + (c[i][0] - c[i - 1][0]) * k, c[i - 1][1] + (c[i][1] - c[i - 1][1]) * k, o.p)).length > 1);
      const through = under ? data.buildings.find((b) => b.id === under.id) : null;
      const last = out[out.length - 1];
      if (last && turn === 'straight') { last.m += m; last.to = c[i]; last.through = last.through || through; continue; }
      const near = data.buildings.filter((b) => b.name && b !== dest.building).map((b) => [toPolygon(...c[i - 1], b.p), b]).sort((a, b) => a[0] - b[0])[0];
      out.push({ turn, m, from: c[i - 1], to: c[i], near: i > 1 && near[0] < 26 ? near[1] : null, through });
    }
    return out;
  }
  return { route, legs, round, cost, W, H, X0, Y0 };
}
