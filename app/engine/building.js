// Puts Blender buildings into the live campus map in place of the simple ones.
// Light was calculated in Blender and is stored in pictures (walls, roofs, ground) and in the corner colours (small parts),
// so nothing here is lit twice: only glass and steel react to the live view.
import * as THREE from 'three';
import { grain } from './explore.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const SCALE = { day: 1.5, evening: 2.0 };            // the same numbers as in buildings/ and building-f/: export.py and lightpics.py
const YARD = { day: .87, evening: .95 };                // the live ground is a little darker than calculated light; this joins the two
const GOAL = new THREE.Color('#ffb800');
const SUN_DIR = { day: new THREE.Vector3(-262, 205, 118).normalize(), evening: new THREE.Vector3(-240, 170, 60).normalize() };

const picture = (url, light, linear = false) => new THREE.TextureLoader().loadAsync(url).then((t) => { t.colorSpace = linear ? THREE.NoColorSpace : THREE.SRGBColorSpace; if (light) { t.flipY = false; t.anisotropy = 4; } else { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; } return t; });

// every surface picture (tiles, slats, metal) and its normal map is loaded once and used by all buildings
const surfaces = new Map(), surface = (url, linear = false) => { const k = url + (linear ? '|L' : ''); if (!surfaces.has(k)) surfaces.set(k, picture(url, false, linear)); return surfaces.get(k); };
const SURFACES = ['tile', 'ledge', 'metal', 'louvre', 'lattice', 'sign', 'board', 'plaque', 'mosaic', 'grille', 'sign-b'];
const SURFACE_PBR = {
  tile: { relief: .18, spec: .18 },
  metal: { relief: .22, spec: .28 },
  ledge: { relief: .11, spec: .07 },
  louvre: { relief: .26, spec: .09 },
  lattice: { relief: .22, spec: .07 },
  grille: { relief: .24, spec: .22 },
};

// physically inspired tropical sky + cloud/horizon + sun halo panorama for crisp glass and steel reflections
const skies = new Map();
function sky(renderer, night) {
  const key = night ? 'night' : 'day', known = skies.get(renderer) || {}; if (known[key]) return known[key]; skies.set(renderer, known);
  const W = 1024, H = 512, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'), a = g.createLinearGradient(0, 0, 0, H);
  (night
    ? [[0, '#06131c'], [.24, '#0f2836'], [.41, '#264b5a'], [.475, '#686b64'], [.495, '#3b3c3a'], [.51, '#15221e'], [.66, '#141e1c'], [1, '#091010']]
    : [[0, '#4f82ba'], [.22, '#7ba4cf'], [.39, '#bdd2e4'], [.47, '#f1efe7'], [.498, '#9aa88c'], [.54, '#b8b2a3'], [.72, '#9a9387'], [1, '#7a746a']]
  ).forEach(([p, k]) => a.addColorStop(p, k));
  g.fillStyle = a; g.fillRect(0, 0, W, H);
  // Directional sun / twilight glow matched to the scene sun azimuth
  const sx = night ? W * .22 : W * .19, sy = night ? H * .46 : H * .29, sr = night ? 170 : 155;
  const sunG = g.createRadialGradient(sx, sy, 2, sx, sy, sr);
  if (night) { sunG.addColorStop(0, 'rgba(255,186,122,.42)'); sunG.addColorStop(.35, 'rgba(180,145,120,.16)'); sunG.addColorStop(1, 'rgba(120,140,160,0)'); }
  else { sunG.addColorStop(0, 'rgba(255,252,238,.98)'); sunG.addColorStop(.14, 'rgba(255,244,218,.68)'); sunG.addColorStop(.45, 'rgba(255,238,205,.18)'); sunG.addColorStop(1, 'rgba(255,238,205,0)'); }
  g.fillStyle = sunG; g.fillRect(0, 0, W, H);
  // Soft layered clouds (day) or faint horizon mist bands (evening)
  for (let i = 0; i < 34; i++) {
    const cx = ((i * 97 + 41) % W), cy = H * (.16 + ((i * 37) % 100) / 370), rx = 42 + (i * 29) % 88, ry = 7 + (i * 11) % 14;
    const cg = g.createRadialGradient(cx, cy, 2, cx, cy, rx);
    cg.addColorStop(0, night ? 'rgba(95,128,142,.12)' : 'rgba(255,253,248,.34)'); cg.addColorStop(1, 'rgba(255,255,255,0)');
    g.save(); g.translate(cx, cy); g.scale(1, ry / rx); g.fillStyle = cg; g.beginPath(); g.arc(0, 0, rx, 0, 7); g.fill(); g.restore();
  }
  // Distant cityscape + layered tropical tree canopy silhouette along the horizon
  g.fillStyle = night ? '#111c20' : '#c6c9c2';
  for (let x = 0; x < W; x += 22) { const bh = 4 + 14 * Math.abs(Math.sin(x * .73) * Math.cos(x * .19)); g.fillRect(x, H * .5 - bh, 17, bh + 2); }
  if (night) {
    g.fillStyle = 'rgba(255,204,132,.55)';
    for (let x = 3; x < W; x += 11) if (Math.sin(x * 3.1) > .15) g.fillRect(x, H * .5 - 3 - ((x * 7) % 10), 2, 2);
  }
  for (const [col, dy, amp] of (night ? [['#0d1915', 2, 16], ['#14241e', 5, 11]] : [['#5b7245', 2, 18], ['#728955', 5, 12]])) {
    g.fillStyle = col;
    for (let x = 0; x < W; x += 14) { const h = 7 + amp * Math.abs(Math.sin(x * 1.3 + dy) * Math.cos(x * .27)); g.beginPath(); g.ellipse(x, H * .5 + dy, 18, h, 0, 0, 7); g.fill(); }
  }
  const t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace;
  const pm = new THREE.PMREMGenerator(renderer), e = pm.fromEquirectangular(t).texture; pm.dispose(); t.dispose(); known[key] = e; return e;
}

// place: the folder of the place. m0: its record in place.json: building, path, file, letter (height of the roof letter), height, glass (colour)
export async function addBuilding(model, place, m0, { small = false, light: first = 'day' } = {}) {
  const id = m0.building, base = place + m0.path, old = model.list.find((b) => b.id === id), scene = old.group.parent.parent, letter = old.letterMesh, renderer = model.renderer;
  const tag = small ? '-small' : '';
  const [glb, walls] = await Promise.all([new GLTFLoader().loadAsync(base + (m0.file || 'building.glb')), picture(`${base}light-${first}${tag}.webp`, true)]);
  walls.channel = 1;
  const used = SURFACES.filter((k) => glb.scene.children.some((n) => n.name === k));
  const [maps, nmaps] = await Promise.all([
    Promise.all(used.map(async (k) => [k, (await surface(`${place}surfaces/${k}.webp`)).clone()])).then(Object.fromEntries),
    Promise.all(used.filter((k) => SURFACE_PBR[k]).map(async (k) => [k, (await surface(`${place}surfaces/${k}-n.webp`, true)).clone()])).then(Object.fromEntries),
  ]);
  const pics = { [first]: walls }, env = { [first]: sky(renderer, first !== 'day') }, goal = { value: 0 }, glow = { value: 0 };
  const sunDir = { value: SUN_DIR[first].clone() }, uNight = { value: first === 'day' ? 0 : 1 };
  const patch = (m, rooted, surfaceKey = null) => {
    const pbr = surfaceKey && nmaps[surfaceKey] ? SURFACE_PBR[surfaceKey] : null;
    m.onBeforeCompile = (s) => {
      s.uniforms.uGoal = goal; s.uniforms.uGlow = glow; s.uniforms.uYellow = { value: GOAL };
      s.uniforms.uSunDir = sunDir; s.uniforms.uNight = uNight;
      if (pbr) {
        s.uniforms.uNMap = { value: nmaps[surfaceKey] };
        s.uniforms.uRelief = { value: pbr.relief };
        s.uniforms.uSpec = { value: pbr.spec };
      }
      if (rooted) s.vertexShader = s.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb*=vColor.rgb;');      // colours are stored as square roots
      if (pbr || rooted === 'glass-lit') {
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vNovPos;').replace('#include <project_vertex>', '#include <project_vertex>\nvNovPos=(modelMatrix*vec4(transformed,1.0)).xyz;');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vNovPos;');
      }
      const extraU = pbr ? '\nuniform sampler2D uNMap;uniform float uRelief,uSpec;uniform vec3 uSunDir;uniform float uNight;' : '';
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uGoal,uGlow;uniform vec3 uYellow;' + extraU);
      if (rooted === 'glass-lit') {
        // Procedural room-interior variation (Kelvin temp, ceiling falloff, subtle blinds) when evening windows emit
        s.fragmentShader = s.fragmentShader.replace(
          '#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\n{vec3 cell=floor(vNovPos/vec3(4.2,4.1,4.2));float h1=fract(sin(dot(cell,vec3(127.1,311.7,74.7)))*43758.5453);vec3 kWarm=vec3(1.0,.68,.38),kMid=vec3(1.0,.90,.72),kCool=vec3(.88,.95,1.06);vec3 kCol=h1<.55?mix(kWarm,kMid,h1/.55):mix(kMid,kCool,(h1-.55)/.45);float fy=fract(vNovPos.y/4.1);float vgrad=mix(.46,1.16,smoothstep(.08,.86,fy));float blind=mix(.88,1.0,.5+.5*sin(vNovPos.y*30.0));float rb=mix(.58,1.26,fract(h1*17.3));totalEmissiveRadiance*=kCol*vgrad*blind*rb;}'
        );
      }
      if (pbr) {
        // Zero-mean normal-map relief + Fresnel grazing sky/sun sheen without double-lighting baked diffuse GI
        s.fragmentShader = s.fragmentShader.replace(
          '#include <opaque_fragment>',
          '{vec3 pX=dFdx(vNovPos),pY=dFdy(vNovPos);vec2 uvX=dFdx(vMapUv),uvY=dFdy(vMapUv);vec3 N=normalize(cross(pX,pY));vec3 dp2p=cross(pY,N),dp1p=cross(N,pX);vec3 T=dp2p*uvX.x+dp1p*uvY.x,B=dp2p*uvX.y+dp1p*uvY.y;float im=inversesqrt(max(dot(T,T),dot(B,B))+1e-8);vec3 nm=texture2D(uNMap,vMapUv).xyz*2.0-1.0;vec3 Np=normalize(T*(nm.x*im)+B*(nm.y*im)+N*nm.z);float df=1.0-smoothstep(120.0,420.0,length(cameraPosition-vNovPos));vec3 V=normalize(cameraPosition-vNovPos);float ndl0=max(dot(N,uSunDir),0.0),ndl1=max(dot(Np,uSunDir),0.0);outgoingLight*=1.0+clamp((ndl1-ndl0)*uRelief*2.2,-.20,.20)*df;float fres=pow(1.0-max(dot(Np,V),0.0),4.0);vec3 H=normalize(uSunDir+V);float sp=pow(max(dot(Np,H),0.0),36.0)*smoothstep(.05,.35,ndl0);vec3 skyC=mix(vec3(.78,.88,.98),vec3(.14,.26,.34),uNight);vec3 sunC=mix(vec3(1.0,.94,.84),vec3(.45,.62,.84),uNight);outgoingLight+=(skyC*fres*.30+sunC*sp*.42)*uSpec*(1.0-uGoal)*df;}\n#include <opaque_fragment>'
        );
      }
      const isGlass = rooted === 'glass' || rooted === 'glass-lit';
      s.fragmentShader = s.fragmentShader
        .replace('#include <opaque_fragment>', isGlass ? '#include <opaque_fragment>' : '#include <opaque_fragment>\ngl_FragColor.rgb+=uYellow*uGoal*uGlow;')
        .replace('#include <color_fragment>', '#include <color_fragment>\n' + (isGlass ? '' : rooted === 'lit' ? 'float li=max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b));diffuseColor.rgb=mix(diffuseColor.rgb,uYellow*li*1.05,uGoal);' : 'diffuseColor.rgb=mix(diffuseColor.rgb,uYellow*(.55+.5*dot(diffuseColor.rgb,vec3(.34,.46,.2))),uGoal);'));
    };
    m.customProgramCacheKey = () => 'F2_' + rooted + (pbr ? '_' + surfaceKey : '');
    return m;
  };

  const group = new THREE.Group(), M = {}, parts = {}; let info = { triangles: 0, calls: 0 };
  for (const node of [...glb.scene.children]) {
    const k = node.name, g = node.geometry; let m;
    if (k === 'small') { g.setAttribute('color', g.attributes._day); m = patch(new THREE.MeshBasicMaterial({ vertexColors: true }), 'lit'); }
    else if (k === 'people') { m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82 }); node.position.y += .05; }
    else if (k === 'steel') m = new THREE.MeshStandardMaterial({ color: '#d5dadc', metalness: .92, roughness: .26, envMap: env[first], envMapIntensity: 1.3 });
    else if (k.startsWith('glass')) {
      const gKind = k === 'glass-lit' ? 'glass-lit' : 'glass';
      m = patch(new THREE.MeshStandardMaterial({ color: k === 'glass-roof' ? '#587c76' : m0.glass || '#203a38', vertexColors: true, metalness: 0, roughness: .055, envMap: env[first], envMapIntensity: k === 'glass-roof' ? 1.25 : 1.75, side: THREE.DoubleSide }), gKind);
    } else {
      m = patch(new THREE.MeshBasicMaterial({ vertexColors: true, lightMap: walls, lightMapIntensity: Math.PI * SCALE[first] }), 'wall', maps[k] ? k : null);
      if (maps[k]) { m.map = maps[k]; m.map.repeat.setScalar(node.userData.repeat || 1); }
      if (nmaps[k]) nmaps[k].repeat.setScalar(node.userData.repeat || 1);
    }
    m.name = k; M[k] = m; node.material = m; node.castShadow = !k.startsWith('glass'); node.receiveShadow = false; parts[k] = node; group.add(node);
    info.triangles += (g.index ? g.index.count : g.attributes.position.count) / 3; info.calls++;
  }

  scene.add(group);

  const yOld = letter ? letter.position.y : 0, hOld = old.height; let on = true, light = first;
  const redraw = () => { renderer.shadowMap.needsUpdate = true; model.draw(); };
  function show(v) { on = v; group.visible = v; old.group.traverse((o) => o.layers.set(v ? 1 : 0));       // still found by a tap, no longer drawn
    if (letter) letter.position.y = v && m0.letter ? m0.letter : yOld; old.height = v && m0.height ? m0.height : hOld; redraw(); }
  async function setLight(name) {
    light = name;
    if (!pics[name]) { const p = await picture(`${base}light-${name}${tag}.webp`, true); p.channel = 1; pics[name] = p; env[name] = sky(renderer, name !== 'day'); if (light !== name) return; }
    const w = pics[name], night = name !== 'day'; glow.value = night ? .17 : 0;
    sunDir.value.copy(SUN_DIR[night ? 'evening' : 'day']); uNight.value = night ? 1 : 0;
    for (const k of ['plain', ...SURFACES]) if (M[k]) { M[k].lightMap = w; M[k].lightMapIntensity = Math.PI * SCALE[name]; }
    M.small.color.setScalar(SCALE[name]); parts.small.geometry.setAttribute('color', parts.small.geometry.attributes[night ? '_evening' : '_day']);
    for (const k of ['glass', 'glass-lit', 'glass-roof', 'steel']) if (M[k]) M[k].envMap = env[name];
    const lit = M['glass-lit']; if (lit) { lit.emissive.set(night ? '#ffc984' : '#000000'); lit.emissiveIntensity = night ? 1.15 : 0; } redraw();
  }
  function setGoal(v) { goal.value = v ? 1 : 0; redraw(); }          // only the paint: the map itself knows the destination
  show(true); await setLight(first);
  return { show, setLight, setGoal, info, group, parts, M, get on() { return on; } };
}

// The ground between the finished buildings: the campus picture with calculated light, fading out into the live ground at its edges.
// g: the record in place.json: path and box (x0, y0, x1, y1). edge: the outline of the campus
export async function addGround(model, place, g, edge, { small = false, light: first = 'day' } = {}) {
  const tag = small ? '-small' : '', load = (n) => picture(`${place}${g.path}ground-${n}${tag}.webp`, true).then((t) => { t.channel = 1; return t; }), pics = { [first]: await load(first) };
  const scene = model.list[0].group.parent.parent, src = scene.children.flatMap((c) => c.children || []).find((c) => c.isMesh && c.material.map && c.geometry.type === 'ShapeGeometry');
  const [x0, y0, x1, y1] = g.box, nx = Math.round((x1 - x0) / 3.5), ny = Math.round((y1 - y0) / 3.5), pos = [], uv = [], uv1 = [], co = [], ix = [];
  const inEdge = (x, y) => { let hit = false, d = 1e9; edge.forEach(([ax, ay], i) => { const [bx, by] = edge[(i + 1) % edge.length], L = (bx - ax) ** 2 + (by - ay) ** 2, t = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L)); d = Math.min(d, Math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))); if ((ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit; }); return hit ? d : 0; };
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
    const x = x0 + ((x1 - x0) * i) / nx, y = y0 + ((y1 - y0) * j) / ny, a = Math.min(1, Math.min(x - x0, x1 - x, y - y0, y1 - y, inEdge(x, y)) / 7);
    pos.push(x, .05, -y); uv.push((x + 197) / 384, (y + 97.5) / 194.8); uv1.push(i / nx, 1 - j / ny); co.push(1, 1, 1, a * a * (3 - 2 * a)); if (i < nx && j < ny) { const k = j * (nx + 1) + i; ix.push(k, k + 1, k + nx + 2, k, k + nx + 2, k + nx + 1); }
  }
  const geo = new THREE.BufferGeometry(); for (const [n, a, s] of [['position', pos, 3], ['uv', uv, 2], ['uv1', uv1, 2], ['color', co, 4]]) geo.setAttribute(n, new THREE.Float32BufferAttribute(a, s)); geo.setIndex(ix);
  const gm = grain(new THREE.MeshBasicMaterial({ map: src.material.map, lightMap: pics[first], lightMapIntensity: Math.PI * SCALE[first] * YARD[first], vertexColors: true, transparent: true, depthWrite: false }));
  const mesh = new THREE.Mesh(geo, gm); mesh.renderOrder = -1; mesh.userData.flat = true; scene.add(mesh); let light = first; model.draw();
  async function setLight(name) { light = name; if (!pics[name]) { pics[name] = await load(name); if (light !== name) return; } gm.lightMap = pics[name]; gm.lightMapIntensity = Math.PI * SCALE[name] * YARD[name]; model.draw(); }
  return { setLight, setGoal() {}, show(v) { mesh.visible = v; model.draw(); }, mesh };
}

// What stands in front of the main building: gate, monument, garden, trees and parked cars (../main-entrance). The map lights it.
// The simple trees, cars and wall there stay until everything has loaded. f: the record in place.json
export async function addFront(model, place, f, { light: first = 'day' } = {}) {
  const { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js');
  const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(place + f.path), parts = {};
  scene.traverse((o) => { if (o.isMesh) { parts[o.material.name] = o; o.castShadow = o.receiveShadow = true; } });
  for (const k of ['signs', 'crest', 'grounds', 'canopy', 'people']) if (!parts[k]) throw new Error('missing part ' + k);
  const leaves = parts.canopy; leaves.renderOrder = 3;                      // trees never hide the route: see the stencil note in model.js
  Object.assign(leaves.material, { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc });
  model.list[0].group.parent.add(scene); model.replaceForecourt(leaves);
  function setLight(name) { parts.signs.material.emissive.setScalar(name === 'evening' ? .045 : 0); model.renderer.shadowMap.needsUpdate = true; model.draw(); }
  setLight(first);
  return { setLight, setGoal() {}, show(v) { scene.visible = v; model.draw(); } };
}
