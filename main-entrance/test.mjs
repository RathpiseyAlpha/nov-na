// Run with Node 22 or newer from the repository root.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { makePaths } from '../app/engine/path.js';

const dir = new URL('../app/places/itc/', import.meta.url);
const read = name => JSON.parse(readFileSync(new URL(name, dir), 'utf8'));
const data = read('campus.json');
const place = read('place.json');
const entry = place.models.find(m => m.building === 'A');
const glb = readFileSync(new URL(place.front.path, dir));
assert.equal(glb.toString('ascii', 0, 4), 'glTF');
assert.equal(glb.readUInt32LE(8), glb.length);
const document = JSON.parse(glb.toString('utf8', 20, 20 + glb.readUInt32LE(12)));
const names = new Set(document.materials.map(m => m.name));
for (const name of ['signs', 'crest', 'canopy', 'grounds', 'people']) {
  assert.ok(names.has(name), name);
}
// Building A has its own model with calculated light. The entrance must not bring a second one.
for (const name of ['hall', 'windows', 'lit']) assert.ok(!names.has(name), name + ' belongs to Building A');
assert.equal(readFileSync(new URL(entry.path + 'building.glb', dir)).toString('ascii', 0, 4), 'glTF');
assert.ok(document.images[0].bufferView !== undefined);
const paths = makePaths(data);
let count = 0;
for (const start of data.places.filter(p => p.kind === 'gate')) {
  for (const building of data.buildings.filter(b => b.name)) {
    const route = paths.route(start.p, { shape: building.p, building });
    assert.ok(route && route.metres > 0, start.id + ' to ' + building.id);
    count++;
    if (building.id !== 'A') continue;
    assert.deepEqual(route.points.at(-1), [3.05, -9.9]);
    if (start.id === 'main') {
      assert.ok(route.metres >= 55 && route.metres <= 60);
      for (const [x, y] of route.points) {
        if (y < -35.5) assert.ok(x > -2.2 && x < 1.45, 'route leaves paved walk');
      }
    }
  }
}
console.log('Verified embedded crest, entrance materials and', count, 'routes.');
