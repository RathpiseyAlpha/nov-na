"""Write app/places/itc/<a|b|g|i|j>/building.glb: small numbers (KHR_mesh_quantization) and the light of the small parts for day and evening.
  blender -b <work>/campus.blend -P export.py -- <work folder> <a|b|g|i|j>"""
import bpy, gzip, json, math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WORK, ID = sys.argv[sys.argv.index('--') + 1:][:2]
SCALE = dict(day=1.5, evening=2.0)                 # light stored as 0..1 times this; the same numbers as in app/engine/building.js
bin_, views, acc, meshes, nodes, mats, MATN = bytearray(), [], [], [], [], [], {}
FL, US, UB, SS, UI, SB = 5126, 5123, 5121, 5122, 5125, 5120
ctype = {US: np.uint16, UB: np.uint8, SS: np.int16, UI: np.uint32, FL: np.float32, SB: np.int8}
O = bpy.data.objects; B = np.concatenate([np.array(O[f'{ID}-{n}'].bound_box) for n in ('matte', 'small')]); lo, hi = B.min(0), B.max(0); mid = (lo + hi) / 2
C0, HALF = np.array([mid[0], mid[2], -mid[1]]).round(1), float(math.ceil((hi - lo).max() / 2 + 1))      # middle and half size of the box all numbers are stored in


def put(a, comp, kind, norm=False, target=34962):
    a = np.ascontiguousarray(a, ctype[comp]); global bin_
    while len(bin_) % 4: bin_ += b'\0'
    stride = a.nbytes // len(a); assert target == 34963 or stride % 4 == 0
    views.append(dict(buffer=0, byteOffset=len(bin_), byteLength=a.nbytes, target=target, **({'byteStride': stride} if target == 34962 else {})))
    d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=kind)
    if norm: d['normalized'] = True
    bin_ += a.tobytes(); acc.append(d); return len(acc) - 1


def write(name, tri_corner, pos, attrs):
    """tri_corner: corner index for every triangle corner; attrs: name -> (array per corner, comp, kind, norm)"""
    key = np.concatenate([np.round(pos * 500).astype(np.int64)] + [np.round(a.astype(np.float64) * (65535 if c == US else 1)).astype(np.int64).reshape(len(a), -1) for a, c, *_ in attrs.values()], 1)
    used = np.unique(tri_corner); _, first, inv = np.unique(key[used], axis=0, return_index=True, return_inverse=True); m = np.zeros(len(pos), np.int64); m[used] = inv.ravel(); keep = used[first]; I = m[tri_corner]
    a, b, c = I.reshape(-1, 3).T; I = I.reshape(-1, 3)[(a != b) & (b != c) & (a != c)]
    seen = np.full(len(keep), -1); order = []                       # order of first use, kinder to the graphics card and to compression
    for v in I.ravel():
        if seen[v] < 0: seen[v] = len(order); order.append(v)
    I, keep = seen[I], keep[np.array(order)]; P = np.zeros((len(keep), 4)); P[:, :3] = np.round((pos[keep] - C0) / HALF * 32767); assert np.abs(P).max() <= 32767
    A = dict(POSITION=put(P, SS, 'VEC3', True)); acc[-1]['min'], acc[-1]['max'] = [float(v) for v in P[:, :3].min(0)], [float(v) for v in P[:, :3].max(0)]
    for n, (v, comp, kind, norm) in attrs.items(): v = v[keep]; A[n] = put(np.round(np.clip(v, 0, 1) * 65535) if comp == US else v, comp, kind, norm)
    if name not in MATN: MATN[name] = len(mats); mats.append(dict(name=name, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.9)))
    meshes.append(dict(name=name, primitives=[dict(attributes=A, indices=put(I.ravel(), US if len(keep) < 65536 else UI, 'SCALAR', target=34963), material=MATN[name])]))
    nodes.append(dict(name=name, mesh=len(meshes) - 1, translation=C0.tolist(), scale=[HALF] * 3)); print('OUT', ID, name, 'triangles', len(I), 'points', len(keep))


def corners(m):
    n = len(m.loops); vi = np.empty(n, np.int32); m.loops.foreach_get('vertex_index', vi); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    m.calc_loop_triangles(); t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('loops', t); mi = np.empty(len(m.loop_triangles), np.int32); m.loop_triangles.foreach_get('material_index', mi)
    return np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1), t, mi
def col(m, n): a = np.empty(len(m.color_attributes[n].data) * 4, np.float32); m.color_attributes[n].data.foreach_get('color', a); return a.reshape(-1, 4)[:, :3]
def uv(m, n): a = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[n].data.foreach_get('uv', a); return a.reshape(-1, 2)
def bytes_(a): return np.concatenate([np.round(np.clip(a, 0, 1) ** .5 * 255), np.full((len(a), 1), 255)], 1)        # stored as a square root, so dark tones keep their steps
def normals(m): a = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get('vector', a); a = a.reshape(-1, 3); a = np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); return np.concatenate([np.round(a * 127), np.zeros((len(a), 1))], 1)


m = O[ID + '-matte'].data; P, T, M = corners(m); L = uv(m, 'Light'); L = np.stack([L[:, 0], 1 - L[:, 1]], 1); S = uv(m, 'Surface'); c = bytes_(col(m, 'Col'))
for i, k in enumerate(m.materials):
    n = k.name.split('-', 1)[1]; t = T.reshape(-1, 3)[M == i].ravel(); at = dict(COLOR_0=(c, UB, 'VEC4', True), TEXCOORD_1=(L, US, 'VEC2', True)); w = 1
    if not len(t): continue
    if n != 'plain': s = S - np.floor(S[t].min(0) + 1e-6); w = max(1., float(np.ceil(s[t].max() - 1e-6))); at['TEXCOORD_0'] = (s / w, US, 'VEC2', True)
    write(n, t, P, at); nodes[-1]['extras'] = dict(repeat=w)
m = O[ID + '-small'].data; P, T, _ = corners(m); base = col(m, 'Col')
write('small', T, P, {'_' + n.upper(): (bytes_(base * np.load(os.path.join(WORK, f'{ID}-small-{n}.npy')) / SCALE[n]), UB, 'VEC4', True) for n in ('day', 'evening')})
if ID + '-steel' in O: m = O[ID + '-steel'].data; P, T, _ = corners(m); write('steel', T, P, dict(NORMAL=(normals(m), SB, 'VEC3', True)))
if ID + '-people' in O: m = O[ID + '-people'].data; P, T, _ = corners(m); write('people', T, P, dict(NORMAL=(normals(m), SB, 'VEC3', True), COLOR_0=(np.concatenate([np.round(np.clip(col(m, 'Col'), 0, 1) * 255), np.full((len(P), 1), 255)], 1), UB, 'VEC4', True)))
for n in ('glass', 'glass-lit'):
    if f'{ID}-{n}' in O: m = O[f'{ID}-{n}'].data; P, T, _ = corners(m); write(n, T, P, dict(NORMAL=(normals(m), SB, 'VEC3', True), COLOR_0=(bytes_(col(m, 'Col') / 2), UB, 'VEC4', True)))
while len(bin_) % 4: bin_ += b'\0'
doc = dict(asset=dict(version='2.0', generator='NovNa buildings/export.py'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(bin_))])
j = json.dumps(doc, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); d = os.path.join(HERE, '..', 'app', 'places', 'itc', ID); os.makedirs(d, exist_ok=True); out = os.path.join(d, 'building.glb')
with open(out, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(bin_)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(bin_), 0x004E4942) + bin_)
print('OUT', ID, 'file', os.path.getsize(out) // 1024, 'KB, zipped', len(gzip.compress(open(out, 'rb').read())) // 1024, 'KB, letter height', bpy.context.scene[ID + ' letter'])
