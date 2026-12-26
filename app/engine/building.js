// Puts a Blender building into the live campus map in place of the simple one.
// B and J use live light and instanced parts. F uses baked light maps and vertex colours.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const SCALE = { day: 1.5, evening: 2.0 };            // the same numbers as in export.py and lightpics.py
const GROUND = [104, -18, 166, 100];                 // the patch of ground with its own light picture: x0, y0, x1, y1
const YARD = { day: .87, evening: .95 };                // the live ground is a little darker than calculated light; this joins the two
const GOAL = new THREE.Color('#ffb800');

const picture = (url, light) => new THREE.TextureLoader().loadAsync(url).then((t) => { t.colorSpace = THREE.SRGBColorSpace; if (light) { t.flipY = false; t.anisotropy = 4; } else { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; } return t; });

// a simple sky with a tree line, only for reflections in glass and steel
function sky(renderer, night) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 256; const g = c.getContext('2d'), a = g.createLinearGradient(0, 0, 0, 256);
  (night ? [[0, '#0b1f2a'], [.38, '#1d4350'], [.485, '#5b6f6d'], [.5, '#15231f'], [.6, '#1a2422'], [1, '#0c1414']] : [[0, '#86abcf'], [.3, '#b6cbdd'], [.47, '#eef2f1'], [.5, '#8a9a80'], [.56, '#b9b4a6'], [1, '#8d877b']]).forEach(([p, k]) => a.addColorStop(p, k));
  g.fillStyle = a; g.fillRect(0, 0, 512, 256); g.fillStyle = night ? '#101d18' : '#6f8455';
  for (let x = 0; x < 512; x += 9) { const h = 6 + 9 * Math.abs(Math.sin(x * 1.7) * Math.cos(x * .31)); g.beginPath(); g.ellipse(x, 129, 11, h, 0, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace;
  const pm = new THREE.PMREMGenerator(renderer), e = pm.fromEquirectangular(t).texture; pm.dispose(); t.dispose(); return e;
}

// B and J share the campus sun and shadows. Window lights and the route highlight
// are independent so changing time of day keeps the selected destination.
async function addInstancedBuilding(model, id, base, first) {
  const old = model.list.find(b => b.id === id);
  const { scene } = await new GLTFLoader().loadAsync(base + 'building-' + id.toLowerCase() + '.glb');
  const solid = scene.getObjectByName('structure'), lit = scene.getObjectByName('lit');
  const glass = scene.getObjectByName('glass'), people = scene.getObjectByName('people');
  if (![solid, glass, lit].every(m => m?.instanceColor) || !people) throw new Error('Incomplete model for Building ' + id);
  solid.material = new THREE.MeshStandardMaterial({ roughness: .84 });
  glass.material = new THREE.MeshStandardMaterial({ roughness: .23, metalness: .15 });
  lit.material = glass.material.clone();
  people.material = new THREE.MeshStandardMaterial({ vertexColors: true });
  solid.receiveShadow = solid.castShadow = people.castShadow = people.receiveShadow = true;
  model.renderer.shadowMap.needsUpdate = true;
  const roof = scene.userData.crestM ?? scene.userData.roofEdgeM;
  const shells = [solid];
  if (id === 'J') {
    const vault = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .54 });
    for (const name of ['vault', 'frontRib', 'rearRib']) {
      const mesh = scene.getObjectByName(name);
      mesh.material = vault;
      mesh.receiveShadow = mesh.castShadow = true;
      if (name === 'vault') shells.push(mesh);
    }
  }
  old.height = roof;
  if (old.letterMesh) old.letterMesh.position.y = roof + .26;
  // Leave the simple mesh available for map picking.
  old.group.traverse(o => o.layers.set(1));
  old.group.parent.add(scene);
  let selected = false, night = first === 'evening';
  function update() {
    for (const mesh of shells) {
      mesh.material.color.set(selected ? '#ffb800' : '#ffffff');
      mesh.material.emissive.set(selected ? '#ffb800' : '#000000');
      mesh.material.emissiveIntensity = night ? .32 : .12;
    }
    lit.material.emissive.set(night ? '#ffcf91' : '#000000');
    lit.material.emissiveIntensity = .88;
    model.draw();
  }
  update();
  return {
    setLight(name) { night = name === 'evening'; update(); },
    setGoal(value) { selected = value; update(); },
  };
}

// Load the complete entrance before hiding any of the simple campus geometry.
async function addEntrance(model, base, first) {
  const { MeshoptDecoder } = await import('three/addons/libs/meshopt_decoder.module.js');
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const { scene } = await loader.loadAsync(base + 'entrance.glb');
  const parts = new Map();
  scene.traverse(o => {
    if (!o.isMesh) return;
    parts.set(o.material.name, o);
    o.castShadow = o.receiveShadow = true;
  });
  for (const key of ['hall', 'lit', 'windows', 'signs', 'crest', 'grounds', 'canopy', 'people']) {
    if (!parts.has(key)) throw new Error('Missing entrance part ' + key);
  }
  const hall = parts.get('hall'), canopy = parts.get('canopy');
  // Match the map's tree stencil so the blue line stays visible through foliage.
  canopy.renderOrder = 3;
  Object.assign(canopy.material, { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc });
  const old = model.list.find(b => b.id === 'A');
  old.group.traverse(o => o.layers.set(1));
  old.group.parent.add(scene);
  old.height = 16.6;
  old.letterMesh.position.y = old.height + .26;
  model.replaceForecourt(canopy);
  model.renderer.shadowMap.needsUpdate = true;
  function setLight(name) {
    const night = name === 'evening';
    parts.get('lit').material.emissive.set(night ? '#ffca82' : '#000000');
    parts.get('lit').material.emissiveIntensity = .76;
    parts.get('signs').material.emissive.setScalar(night ? .045 : 0);
    model.draw();
  }
  function setGoal(value) {
    // Keep the gate, crest, planting and vehicles in their original colours.
    hall.material.color.set(value ? '#ffb800' : '#ffffff');
    hall.material.emissive.set(value ? '#703700' : '#000000');
    model.draw();
  }
  setLight(first);
  return { setLight, setGoal };
}

export async function addBuilding(model, id, base, { small = false, light: first = 'day' } = {}) {
  if (id === 'A') return addEntrance(model, base, first);
  if (id === 'B' || id === 'J') return addInstancedBuilding(model, id, base, first);
  const old = model.list.find((b) => b.id === id), scene = old.group.parent.parent, letter = old.letterMesh, renderer = model.renderer;
  const tag = small ? '-small' : '';
  const [glb, tile, ledge, metal, walls, yard] = await Promise.all([new GLTFLoader().loadAsync(base + 'building-f.glb'), picture(base + 'tile.webp'), picture(base + 'ledge.webp'), picture(base + 'metal.webp'), picture(`${base}light-${first}${tag}.webp`, true), picture(`${base}ground-${first}.webp`, true)]);
  walls.channel = yard.channel = 1;
  const maps = { tile, ledge, metal }, pics = { [first]: [walls, yard] }, env = { [first]: sky(renderer, first !== 'day') }, goal = { value: 0 }, glow = { value: 0 };
  const patch = (m, rooted) => { m.onBeforeCompile = (s) => {
    s.uniforms.uGoal = goal; s.uniforms.uGlow = glow; s.uniforms.uYellow = { value: GOAL };
    if (rooted) s.vertexShader = s.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb*=vColor.rgb;');      // colours are stored as square roots
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uGoal,uGlow;uniform vec3 uYellow;').replace('#include <opaque_fragment>', rooted === 'glass' ? '#include <opaque_fragment>' : '#include <opaque_fragment>\ngl_FragColor.rgb+=uYellow*uGoal*uGlow;').replace('#include <color_fragment>', '#include <color_fragment>\n' + (rooted === 'lit' ? 'float li=max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b));diffuseColor.rgb=mix(diffuseColor.rgb,uYellow*li*1.05,uGoal);' : 'diffuseColor.rgb=mix(diffuseColor.rgb,uYellow*(.55+.5*dot(diffuseColor.rgb,vec3(.34,.46,.2))),uGoal);'));
  }; m.customProgramCacheKey = () => 'F' + rooted; return m; };

  const group = new THREE.Group(), M = {}, parts = {}; let info = { triangles: 0, calls: 0 };
  for (const node of [...glb.scene.children]) {
    const k = node.name, g = node.geometry; let m;
    if (k === 'small') { g.setAttribute('color', g.attributes._day); m = patch(new THREE.MeshBasicMaterial({ vertexColors: true }), 'lit'); }
    else if (k === 'people') { m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82 }); node.position.y += .05; }
    else if (k === 'steel') m = new THREE.MeshStandardMaterial({ color: '#d5dadc', metalness: .92, roughness: .3, envMap: env[first], envMapIntensity: 1.15 });
    else if (k.startsWith('glass')) { m = patch(new THREE.MeshStandardMaterial({ color: k === 'glass-roof' ? '#6d8c86' : '#26413f', vertexColors: true, metalness: 0, roughness: .07, envMap: env[first], envMapIntensity: k === 'glass-roof' ? 1.1 : 1.5, side: THREE.DoubleSide }), 'glass'); m.onBeforeCompile = ((f) => (s) => { f(s); s.fragmentShader = s.fragmentShader.replace(/diffuseColor\.rgb=mix\([^;]*;/, ''); })(m.onBeforeCompile); }
    else { m = patch(new THREE.MeshBasicMaterial({ vertexColors: true, lightMap: walls, lightMapIntensity: Math.PI * SCALE[first] }), 'wall'); if (maps[k]) { m.map = maps[k]; m.map.repeat.setScalar(node.userData.repeat || 1); } }
    m.name = k; M[k] = m; node.material = m; node.castShadow = !k.startsWith('glass'); node.receiveShadow = false; parts[k] = node; group.add(node);
    info.triangles += (g.index ? g.index.count : g.attributes.position.count) / 3; info.calls++;
  }

  // the ground around it: the campus picture, with calculated light, fading out into the live ground
  const src = scene.children.flatMap((c) => c.children || []).find((c) => c.isMesh && c.material.map && c.geometry.type === 'ShapeGeometry'), [x0, y0, x1, y1] = GROUND, nx = 24, ny = 44, pos = [], uv = [], uv1 = [], co = [], ix = [];
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
    const x = x0 + ((x1 - x0) * i) / nx, y = y0 + ((y1 - y0) * j) / ny, e = Math.min(x - x0, x1 - x, y - y0, y1 - y), a = Math.min(1, e / 7);
    pos.push(x, .05, -y); uv.push((x + 197) / 384, (y + 97.5) / 194.8); uv1.push(i / nx, 1 - j / ny); co.push(1, 1, 1, a * a * (3 - 2 * a)); if (i < nx && j < ny) { const k = j * (nx + 1) + i; ix.push(k, k + 1, k + nx + 2, k, k + nx + 2, k + nx + 1); }
  }
  const gg = new THREE.BufferGeometry(); for (const [n, a, s] of [['position', pos, 3], ['uv', uv, 2], ['uv1', uv1, 2], ['color', co, 4]]) gg.setAttribute(n, new THREE.Float32BufferAttribute(a, s)); gg.setIndex(ix);
  const gm = new THREE.MeshBasicMaterial({ map: src.material.map, lightMap: yard, lightMapIntensity: Math.PI * SCALE[first] * YARD[first], vertexColors: true, transparent: true, depthWrite: false });
  const ground = new THREE.Mesh(gg, gm); ground.renderOrder = -1; group.add(ground); info.calls++;
  scene.add(group);

  const oldHeight = old.height, roof = glb.scene.userData.roofDeckM ?? oldHeight;
  const yOld = letter ? letter.position.y : 0; let on = true, light = first;
  const redraw = () => { renderer.shadowMap.needsUpdate = true; model.draw(); };
  function show(v) { on = v; group.visible = v; old.group.traverse((o) => o.layers.set(v ? 1 : 0));       // still found by a tap, no longer drawn
    old.height = v ? roof : oldHeight;
    if (letter) letter.position.y = v ? roof + .36 : yOld; redraw(); }
  async function setLight(name) {
    light = name;
    if (!pics[name]) { const p = await Promise.all([picture(`${base}light-${name}${tag}.webp`, true), picture(`${base}ground-${name}.webp`, true)]); p.forEach((t) => { t.channel = 1; }); pics[name] = p; env[name] = sky(renderer, name !== 'day'); if (light !== name) return; }
    const [w, g] = pics[name], night = name !== 'day'; glow.value = night ? .17 : 0;
    for (const k of ['plain', 'tile', 'ledge', 'metal']) if (M[k]) { M[k].lightMap = w; M[k].lightMapIntensity = Math.PI * SCALE[name]; }
    gm.lightMap = g; gm.lightMapIntensity = Math.PI * SCALE[name] * YARD[name]; M.small.color.setScalar(SCALE[name]); parts.small.geometry.setAttribute('color', parts.small.geometry.attributes[night ? '_evening' : '_day']);
    for (const k of ['glass', 'glass-lit', 'glass-roof', 'steel']) M[k].envMap = env[name];
    const lit = M['glass-lit']; lit.emissive.set(night ? '#ffc27a' : '#000000'); lit.emissiveIntensity = night ? .95 : 0; redraw();
  }
  function setGoal(v) { goal.value = v ? 1 : 0; redraw(); }          // only the paint: the map itself knows the destination
  show(true); await setLight(first);
  return { show, setLight, setGoal, info, group, parts, M, get on() { return on; } };
}
