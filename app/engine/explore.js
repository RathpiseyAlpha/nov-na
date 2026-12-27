// Moving through the place by yourself: on foot at eye level, or as a drone.
// The map camera (model.js) looks at a point on the ground; here the camera is a person or a drone with its own position and direction.
// Scene coordinates: x east, y up, z south. yaw is the same angle as the map's az, so the compass and the roof letters keep working.
import * as THREE from 'three';

export const EYE = 1.65;
const LENS = { walk: { fov: 62, near: .15, tone: 1.32 }, drone: { fov: 52, near: .8, tone: 1.08 } }, MAP = { fov: 26, near: 8, tone: 1 };
const STEP = .45, BODY = .28;                                  // the highest step a person takes, and half the width of a person
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), turnTo = (a, b) => ((((b - a + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI;
const inside = (x, z, p) => { let h = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((-p[i][1] > z) !== (-p[j][1] > z) && x < ((p[j][0] - p[i][0]) * (z + p[i][1])) / (p[i][1] - p[j][1]) + p[i][0]) h = !h; return h; };

// ---- where a person can stand, read from the drawn models themselves: floors, steps, walls, pillars, trunks and cars, in squares of 25 cm
const X0 = -200, Z0 = -100, K = 4, NX = 392 * K, NZ = 200 * K;
function readGround(meshes, trunks, gates) {
  const floor = new Float32Array(NX * NZ), wall = new Uint8Array(NX * NZ), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), M = new THREE.Matrix4(), I = new THREE.Matrix4();
  const cell = (x, z) => { const i = Math.floor((x - X0) * K), j = Math.floor((z - Z0) * K); return i < 0 || j < 0 || i >= NX || j >= NZ ? -1 : j * NX + i; };
  const each = (fn) => { for (const m of meshes) {
    const g = m.geometry, p = g.attributes.position, ix = g.index, n = ix ? ix.count : p.count, at = (v, k) => v.fromBufferAttribute(p, ix ? ix.getX(k) : k).applyMatrix4(M); m.updateWorldMatrix(true, false);
    for (let q = 0; q < (m.isInstancedMesh ? m.count : 1); q++) { M.copy(m.matrixWorld); if (m.isInstancedMesh) { m.getMatrixAt(q, I); M.multiply(I); } for (let k = 0; k < n; k += 3) { at(a, k); if (a.y > 9) { at(b, k + 1); if (b.y > 9) { at(c, k + 2); if (c.y > 9) continue; } else at(c, k + 2); } else { at(b, k + 1); at(c, k + 2); } if (Math.min(a.y, b.y, c.y) < 3 && Math.max(a.y, b.y, c.y) > .02) fn(); } }
  } };
  const up = () => { const ux = b.x - a.x, uy = b.y - a.y, uz = b.z - a.z, vx = c.x - a.x, vy = c.y - a.y, vz = c.z - a.z, nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; return Math.abs(ny) / (Math.hypot(nx, ny, nz) || 1); };
  each(() => {                                                 // first the floors and the steps
    if (Math.max(a.y, b.y, c.y) > 1.4 || up() < .7) return;
    const D = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z); if (Math.abs(D) < 1e-6) return;
    const x0 = Math.floor((Math.min(a.x, b.x, c.x) - X0) * K), x1 = Math.floor((Math.max(a.x, b.x, c.x) - X0) * K), z0 = Math.floor((Math.min(a.z, b.z, c.z) - Z0) * K), z1 = Math.floor((Math.max(a.z, b.z, c.z) - Z0) * K);
    for (let j = Math.max(0, z0); j <= Math.min(NZ - 1, z1); j++) for (let i = Math.max(0, x0); i <= Math.min(NX - 1, x1); i++) {
      const x = X0 + (i + .5) / K, z = Z0 + (j + .5) / K, u = ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / D, v = ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / D, w = 1 - u - v;
      if (u < 0 || v < 0 || w < 0) continue; const y = u * a.y + v * b.y + w * c.y, k = j * NX + i; if (y > floor[k]) floor[k] = y;
    }
  });
  const E = [a, b, c, a];
  each(() => {                                                 // then everything that stands between knee and head
    if (up() > .7) return; let e = 0, L = 0; for (let i = 0; i < 3; i++) { const l = Math.hypot(E[i + 1].x - E[i].x, E[i + 1].z - E[i].z); if (l > L) { L = l; e = i; } }
    const p = E[e], q = E[e + 1], dx = q.x - p.x, dz = q.z - p.z, n = Math.max(1, Math.ceil(L * K * 1.6)), along = (v) => (L ? ((v.x - p.x) * dx + (v.z - p.z) * dz) / (L * L) : 0), T = [along(a), along(b), along(c)]; T.push(T[0]);
    for (let s = 0; s <= n; s++) {
      const t = s / n; let lo = 1e9, hi = -1e9;
      for (let i = 0; i < 3; i++) { const t0 = T[i], t1 = T[i + 1]; if (t < Math.min(t0, t1) - 1e-6 || t > Math.max(t0, t1) + 1e-6) continue; const span = t1 - t0; if (Math.abs(span) < 1e-9) { lo = Math.min(lo, E[i].y, E[i + 1].y); hi = Math.max(hi, E[i].y, E[i + 1].y); } else { const y = E[i].y + ((t - t0) / span) * (E[i + 1].y - E[i].y); lo = Math.min(lo, y); hi = Math.max(hi, y); } }
      const k = cell(p.x + dx * t, p.z + dz * t); if (k >= 0 && hi > floor[k] + STEP && lo < floor[k] + 1.75) wall[k] = 1;
    }
  });
  for (const m of trunks) for (let i = 0; i < m.count; i++) { m.getMatrixAt(i, I); const e = I.elements, r = m.userData.crown && e[5] * m.userData.crown < 1.95 ? e[0] * .5 : .12;      // a trunk, or a whole small tree when its leaves hang at head height
    for (let z = -r; z <= r; z += .12) for (let x = -r; x <= r; x += .12) if (x * x + z * z <= r * r) { const k = cell(e[12] + x, e[14] + z); if (k >= 0) wall[k] = 1; } }
  const reach = new Uint8Array(NX * NZ), todo = gates.map(([x, y]) => cell(x, -y)).filter((k) => k >= 0), shut = (k) => wall[k] || wall[k - 1] || wall[k + 1] || wall[k - NX] || wall[k + NX]; todo.forEach((k) => { reach[k] = 1; });      // everything a person can walk to from an entrance: not the closed inside of a building
  while (todo.length) { const k = todo.pop(), i = k % NX; for (const n of [i ? k - 1 : -1, i < NX - 1 ? k + 1 : -1, k - NX, k + NX]) if (n >= 0 && n < NX * NZ && !reach[n] && !shut(n) && Math.abs(floor[n] - floor[k]) <= STEP) { reach[n] = 1; todo.push(n); } }
  return { floor, wall, cell, reach };
}

// ---- grass and paving are one picture for the whole place: close by, a fine grain keeps them from looking like plastic. From the map's height it is gone
export function grain(m) {
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGr;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGr=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGr;float gH(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}float gN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(gH(i),gH(i+vec2(1,0)),f.x),mix(gH(i+vec2(0,1)),gH(i+vec2(1,1)),f.x),f.y);}')
      .replace('#include <map_fragment>', '#include <map_fragment>\n{float w=length(fwidth(vGr.xz)),lawn=smoothstep(.0,.12,diffuseColor.g-max(diffuseColor.r,diffuseColor.b));vec2 q=vGr.xz;float a=(gN(q*7.)-.5)*(1.-smoothstep(.05,.16,w)),b=(gN(q*31.+9.)-.5)*(1.-smoothstep(.012,.045,w)),c=(gN(q*.9+3.)-.5)*(1.-smoothstep(.2,.8,w));diffuseColor.rgb*=1.+(a*.34+b*.42+c*.2)*mix(.34,1.,lawn);}');
  };
  return m;
}

// ---- how high the drone has to fly: the roofs of the campus and of the city around it, in squares of 1 m
const RX = -300, RZ = -220, RW = 600, RH = 440;
function readRoofs(list, city) {
  const top = new Float32Array(RW * RH), fill = (p, h) => { const xs = p.map((q) => q[0]), zs = p.map((q) => -q[1]); for (let j = Math.max(0, Math.floor(Math.min(...zs) - RZ)); j < Math.min(RH, Math.max(...zs) - RZ + 1); j++) for (let i = Math.max(0, Math.floor(Math.min(...xs) - RX)); i < Math.min(RW, Math.max(...xs) - RX + 1); i++) if (inside(RX + i + .5, RZ + j + .5, p)) top[j * RW + i] = Math.max(top[j * RW + i], h); };
  for (const b of list) for (const p of [b.p, b.p2].filter(Boolean)) fill(p, b.height);
  for (const [h, , f] of city) { const p = []; for (let i = 0; i < f.length; i += 2) p.push([f[i], f[i + 1]]); fill(p, h); }
  return (x, z) => top[clamp(Math.floor(z - RZ), 0, RH - 1) * RW + clamp(Math.floor(x - RX), 0, RW - 1)];
}

// ---- the sky above the horizon. At the horizon it has exactly the colour into which the city fades
function makeSky(uSky) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(2500, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { uSky, uNight: { value: 0 } }, vertexShader: 'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec3 v;uniform vec3 uSky;uniform float uNight;
    float h(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
    float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+7.;a*=.5;}return s;}
    void main(){vec3 d=normalize(v);float y=max(0.,d.y);vec3 sun=normalize(vec3(-262.,205.,118.));
      vec3 top=mix(vec3(.36,.60,.86),vec3(.022,.066,.098),uNight),low=mix(vec3(.70,.82,.92),vec3(.075,.18,.215),uNight);
      vec3 c=mix(uSky,mix(low,top,smoothstep(.10,.85,y)),smoothstep(0.,.20,y));
      float g=max(dot(d,sun),0.);c+=(1.-uNight)*vec3(1.,.95,.84)*(pow(g,14.)*.10+pow(g,240.)*.55);
      vec2 q=d.xz/(y+.16);float k=smoothstep(.50,.80,fbm(q*1.15+3.))*smoothstep(.04,.24,y);
      c=mix(c,mix(vec3(.985,.985,.975),vec3(.11,.21,.24),uNight),k*mix(.80,.45,uNight));
      vec2 s=floor(q*150.);c+=uNight*step(.9985,h(s))*smoothstep(.15,.5,y)*(1.-k)*.5;
      gl_FragColor=vec4(c,1.);}` }));
  m.renderOrder = -100; m.frustumCulled = false; m.visible = false; return m;
}

// scene parts it needs from model.js; hooks: draw, onManual (a person took over), onLens
export function makeExplore({ scene, camera, controls, canvas, data, list, uSky, solids, reduced, small, draw, onManual, onMode, onTone }) {
  const pose = { x: 0, y: EYE, z: 0, yaw: 0, pitch: 0 }, vel = { x: 0, y: 0, z: 0, turn: 0 }, drive = { x: 0, y: 0, up: 0, turn: 0, fast: false };
  const sky = makeSky(uSky); scene.add(sky);
  let mode = null, glide = null, ground = null, roof = null, push = 0, tone = 1;
  const get = () => ground || (ground = readGround(...solids())), getRoof = () => roof || (roof = readRoofs(list, data.city));
  const lens = (fov, near, tone) => { onTone(tone); camera.fov = fov; camera.near = near; camera.updateProjectionMatrix(); };
  const show = () => { camera.rotation.set(pose.pitch, pose.yaw, 0, 'YXZ'); camera.position.set(pose.x, pose.y, pose.z); sky.position.copy(camera.position); const f = Math.cos(pose.pitch) * 20; controls.target.set(pose.x - Math.sin(pose.yaw) * f, pose.y + Math.sin(pose.pitch) * 20, pose.z - Math.cos(pose.yaw) * f); };

  // on foot
  const height = (x, z) => { const g = get(), k = g.cell(x, z); return k < 0 ? 0 : g.floor[k]; };
  const RING = [[0, 0], ...Array.from({ length: 8 }, (_, i) => [Math.cos(i * Math.PI / 4) * BODY, Math.sin(i * Math.PI / 4) * BODY])];
  const free = (x, z, from) => { const g = get(); return inside(x, z, data.campus) && RING.every(([i, j]) => { const k = g.cell(x + i, z + j); return k >= 0 && !g.wall[k] && g.floor[k] - from <= STEP; }); };
  const roomy = (x, z) => { const g = get(), h = height(x, z); if (!inside(x, z, data.campus)) return false; for (let r = .4; r <= 1.2; r += .4) for (let i = 0; i < 12; i++) { const k = g.cell(x + Math.cos(i * .5236) * r, z + Math.sin(i * .5236) * r); if (k < 0 || g.wall[k] || g.floor[k] - h > STEP) return false; } return true; };       // a start with some space around it
  const nearest = (x, z) => { for (let r = 0; r < 45; r += .5) { const n = r ? Math.ceil(r * 8) : 1; for (let i = 0; i < n; i++) { const X = x + Math.cos((i / n) * 6.283) * r, Z = z + Math.sin((i / n) * 6.283) * r; if (get().reach[get().cell(X, Z)] && free(X, Z, height(X, Z)) && (r > 14 || roomy(X, Z))) return [X, Z]; } } return [x, z]; };
  // in the air
  const LIM = { x0: -270, x1: 260, z0: -185, z1: 185, y0: 2, y1: 320 };
  const over = (x, z) => { let h = 0; const r = getRoof(); for (const i of [-1.6, 0, 1.6]) for (const j of [-1.6, 0, 1.6]) h = Math.max(h, r(x + i, z + j)); return h ? h + 1.6 : 0; };

  function go(to, m, ms, then) {                               // from where the camera is now to a new place, direction and lens
    const e = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ'), from = { x: camera.position.x, y: camera.position.y, z: camera.position.z, yaw: e.y, pitch: e.x, fov: camera.fov, tone };
    const done = () => { glide = null; Object.assign(pose, { x: to.x, y: to.y, z: to.z, yaw: to.yaw, pitch: to.pitch }); const L = m ? LENS[m] : MAP; tone = L.tone; lens(L.fov, L.near, tone); show(); if (!m) leave(); then && then(); draw(); };
    push = 0; Object.assign(vel, { x: 0, y: 0, z: 0, turn: 0 }); if (reduced || !ms) return done();
    glide = { from, to: { ...to, fov: m ? LENS[m].fov : MAP.fov, tone: m ? LENS[m].tone : MAP.tone }, da: turnTo(from.yaw, to.yaw), t0: performance.now(), ms, near: Math.min(1, camera.near), done }; lens(camera.fov, glide.near, tone); draw();
  }
  function leave() { mode = null; sky.visible = false; controls.enabled = true; onMode(null); }
  function enter(m, to, ms = 1300) { const was = mode; mode = m; controls.enabled = false; sky.visible = true; if (was !== m) onMode(m); go(to, m, ms); }

  // the places to start from
  const stand = ([x, y], [tx, ty], exact = false) => { const [X, Z] = exact ? [x, -y] : nearest(x, -y); return { x: X, y: height(X, Z) + EYE, z: Z, yaw: Math.atan2(X - tx, Z + ty), pitch: .03 }; };
  const hover = (x, z, yaw, h = 46) => { const y = Math.max(h, over(x, z) + 6); return { x: clamp(x, LIM.x0, LIM.x1), y, z: clamp(z, LIM.z0, LIM.z1), yaw, pitch: -.36 }; };

  function tick(dt) {
    if (glide) {
      const g = glide, k = Math.min(1, (performance.now() - g.t0) / g.ms), q = k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2, mix = (a, b) => a + (b - a) * q; if (k >= 1) { g.done(); return true; }
      Object.assign(pose, { x: mix(g.from.x, g.to.x), y: mix(g.from.y, g.to.y), z: mix(g.from.z, g.to.z), yaw: g.from.yaw + g.da * q, pitch: mix(g.from.pitch, g.to.pitch) }); tone = mix(g.from.tone, g.to.tone); lens(mix(g.from.fov, g.to.fov), g.near, tone); show(); return true;
    }
    const air = mode === 'drone', speed = (air ? 9 + pose.y * .32 : 3.4) * (drive.fast ? 2.6 : 1), len = Math.max(1, Math.hypot(drive.x, drive.y)), sx = Math.sin(pose.yaw), cx = Math.cos(pose.yaw), ease = Math.min(1, dt * (air ? 3.2 : 9));
    const kick = push * Math.min(1, dt * 7); push -= kick; if (Math.abs(push) < .01) push = 0;
    vel.x += ((drive.x / len) * speed - vel.x) * ease; vel.z += ((drive.y / len) * speed - vel.z) * ease; vel.y += (drive.up * (6 + pose.y * .3) * (drive.fast ? 2 : 1) - vel.y) * ease; vel.turn += (drive.turn * 1.5 - vel.turn) * Math.min(1, dt * 9);
    pose.yaw += vel.turn * dt; const f = vel.z * dt + kick, s = vel.x * dt, dx = cx * s - sx * f, dz = -sx * s - cx * f;
    if (air) {
      const y = clamp(pose.y + vel.y * dt, LIM.y0, LIM.y1), ok = (x, z, h) => h >= over(x, z), X = clamp(pose.x + dx, LIM.x0, LIM.x1), Z = clamp(pose.z + dz, LIM.z0, LIM.z1), stuck = !ok(pose.x, pose.z, pose.y);
      if (stuck || ok(pose.x, pose.z, y)) pose.y = y; else vel.y = 0;
      if (stuck || ok(X, Z, pose.y)) { pose.x = X; pose.z = Z; } else if (ok(X, pose.z, pose.y)) pose.x = X; else if (ok(pose.x, Z, pose.y)) pose.z = Z;
    } else {
      const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / .12)), can = (x, z, h) => free(x, z, Math.min(h, height(x, z)));      // up or down one step at a time, never off a ledge
      if ((dx || dz) && !free(pose.x, pose.z, height(pose.x, pose.z))) [pose.x, pose.z] = nearest(pose.x, pose.z);      // the route may end in a doorway: step out of it first
      for (let i = 0; i < n; i++) { const h = height(pose.x, pose.z), X = pose.x + dx / n, Z = pose.z + dz / n; if (can(X, Z, h)) { pose.x = X; pose.z = Z; } else if (can(X, pose.z, h)) pose.x = X; else if (can(pose.x, Z, h)) pose.z = Z; else break; }
      pose.y += (height(pose.x, pose.z) + EYE - pose.y) * Math.min(1, dt * 9);                    // steps are taken softly
    }
    show(); return !!(drive.x || drive.y || drive.up || drive.turn || push) || Math.hypot(vel.x, vel.y, vel.z) > .02 || Math.abs(vel.turn) > .003 || (!air && Math.abs(height(pose.x, pose.z) + EYE - pose.y) > .004);
  }
  // along the route at eye level; a: where to be, b: where to look
  function follow(a, b, dt) { pose.x = a[0]; pose.z = -a[1]; pose.y += (height(pose.x, pose.z) + EYE - pose.y) * Math.min(1, dt * 7); if (Math.hypot(b[0] - a[0], b[1] - a[1]) > .3) pose.yaw += turnTo(pose.yaw, Math.atan2(a[0] - b[0], b[1] - a[1])) * Math.min(1, dt * 2.6); pose.pitch += (.03 - pose.pitch) * Math.min(1, dt * 2); show(); }

  // drag to look around: the picture follows the finger. One pointer looks, so the other hand can move
  let look = null;
  canvas.addEventListener('pointerdown', (e) => { if (!mode || look || e.button > 2) return; look = { id: e.pointerId, x: e.clientX, y: e.clientY, far: 0 }; try { canvas.setPointerCapture(e.pointerId); } catch { /* the pointer is already gone */ } });
  canvas.addEventListener('pointermove', (e) => { if (!mode || !look || e.pointerId !== look.id || glide) return; const k = ((camera.fov * Math.PI) / 180 / canvas.clientHeight) * 1.35, dx = e.clientX - look.x, dy = e.clientY - look.y; look.x = e.clientX; look.y = e.clientY; look.far += Math.abs(dx) + Math.abs(dy); if (look.far > 5) onManual(); pose.yaw += dx * k; pose.pitch = clamp(pose.pitch + dy * k, mode === 'walk' ? -1.2 : -1.5, mode === 'walk' ? 1.2 : .6); draw(); });
  const lose = (e) => { if (look && e.pointerId === look.id) look = null; }; canvas.addEventListener('pointerup', lose); canvas.addEventListener('pointercancel', lose); canvas.addEventListener('lostpointercapture', lose);
  canvas.addEventListener('wheel', (e) => { if (!mode || glide) return; e.preventDefault(); onManual(); push = clamp(push - Math.sign(e.deltaY) * Math.min(100, Math.abs(e.deltaY)) * (mode === 'walk' ? .02 : .06 + pose.y * .002), -40, 40); draw(); }, { passive: false });

  return {
    pose, drive, sky, roomy, tick, enter, go, stand, hover, follow, nearest, free, height, over,
    get mode() { return mode; }, get gliding() { return !!glide; }, get busy() { return !!(drive.x || drive.y || drive.up || drive.turn); },
    exit: (to, ms, then) => go(to, null, ms, then), north: (yaw) => { const p = { ...pose, yaw }; go(p, mode, 450); }, forget: () => { ground = roof = null; }, night: (v) => { sky.material.uniforms.uNight.value = v ? 1 : 0; },
  };
}
