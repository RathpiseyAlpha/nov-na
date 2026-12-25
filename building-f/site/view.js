import * as THREE from 'three';
import { createModel } from './campus/model.js';
import { icon } from './campus/icons.js';
import { addBuilding } from './building.js';

const $ = (id) => document.getElementById(id), fail = (m) => { $('wait').innerHTML = `<b>The 3D view did not open</b><span>${m}</span>`; };
const phone = () => innerWidth < 768, reduced = matchMedia('(prefers-reduced-motion: reduce)').matches, small = phone() || (navigator.hardwareConcurrency || 8) <= 4;
$('in').innerHTML = icon('plus'); $('out').innerHTML = icon('minus'); $('close').innerHTML = icon('x');

try {
  const data = await fetch('campus/data/campus.json').then((r) => { if (!r.ok) throw new Error('The campus data did not load. Reload the page.'); return r.json(); });
  await Promise.race([document.fonts.load('700 40px "Kantumruy Pro"', 'A'), new Promise((r) => setTimeout(r, 2500))]);
  const model = createModel($('map'), data, { small, reduced });
  model.controls.minDistance = 24;
  let light = matchMedia('(prefers-color-scheme: dark)').matches ? 'evening' : 'day', goal = false;
  const F = await addBuilding(model, 'F', 'f/', { small, light });

  // each view: what to look at, and from where. Distances are for a wide screen; an upright phone stands further back
  const V = { front: [136, 33, 158, -1.0, .95], east: [145, 35, 150, 1.12, .95], roof: [143, 37, 84, 1.62, .66], campus: null };
  const go = (name, ms = 950) => {
    if (!V[name]) return model.fly(model.views.campus(), ms);
    const [x, y, d, az, tilt] = V[name], wide = Math.min(1.75, (innerWidth - (phone() ? 0 : 364)) / Math.max(1, innerHeight - (phone() ? 260 : 60)));
    model.fly({ target: new THREE.Vector3(x, 0, -y), d: d * Math.max(1, 1.22 / wide), az, tilt }, ms);
  };
  const size = () => { const s = $('panel').offsetHeight; document.documentElement.style.setProperty('--sheet', s + 'px'); model.resize($('app').clientWidth, $('app').clientHeight, phone() ? { l: 0, r: 0, t: 40, b: s } : { l: 364, r: 0, t: 0, b: 0 }); };

  const setLight = async (n) => {
    light = n; document.documentElement.dataset.theme = n === 'evening' ? 'dark' : 'light';
    $('light').innerHTML = icon(n === 'evening' ? 'sun' : 'moon') + `<span>${n === 'evening' ? 'Day' : 'Evening'}</span>`; $('light').setAttribute('aria-label', n === 'evening' ? 'Day light' : 'Evening light');
    model.setLight(n); await F.setLight(n);
  };
  const setGoal = (v) => { goal = v; $('goal').setAttribute('aria-pressed', v); F.setGoal(v); };
  const pick = (v) => { F.show(v); $('new').setAttribute('aria-pressed', v); $('old').setAttribute('aria-pressed', !v); $('nums').style.visibility = v ? '' : 'hidden'; };
  $('goal').innerHTML = icon('pin') + '<span>As destination</span>';
  $('light').onclick = () => setLight(light === 'day' ? 'evening' : 'day'); $('goal').onclick = () => setGoal(!goal);
  $('new').onclick = () => pick(true); $('old').onclick = () => pick(false);
  $('in').onclick = () => model.zoom(.72); $('out').onclick = () => model.zoom(1.4);
  document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => go(b.dataset.view); });
  $('more').onclick = () => $('about').showModal(); $('close').onclick = () => $('about').close();
  $('about').onclick = (e) => { if (e.target === $('about')) $('about').close(); };
  $('map').addEventListener('contextmenu', (e) => e.preventDefault());
  $('nums').innerHTML = `<span><b>${Math.round(F.info.triangles / 1000)},000</b>triangles</span><span><b>${F.info.calls}</b>drawing steps</span><span><b id="mb">…</b>to download</span>`;
  const mb = () => { const s = performance.getEntriesByType('resource').filter((r) => /\/f\/[^/]+\.(glb|webp)/.test(r.name)).reduce((a, r) => a + (r.encodedBodySize || 0), 0); $('mb').textContent = s ? (s / 1048576).toFixed(1) + ' MB' : '—'; };
  addEventListener('resize', size); new ResizeObserver(size).observe($('panel')); size(); await setLight(light); go('front', 0); mb();
  window.viewer = { model, F, go, setLight, setGoal, pick };
  $('wait').classList.add('gone'); document.documentElement.dataset.ready = '1';
} catch (e) { console.error(e); fail(e.message || 'Reload the page, or try another browser.'); }
