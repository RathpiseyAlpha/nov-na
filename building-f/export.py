"""Write site/f/building-f.glb: small numbers (KHR_mesh_quantization) and the light of the small parts for day and evening.
  blender -b <work>/building-f.blend -P export.py -- <work folder>"""
import bpy, json, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = sys.argv[sys.argv.index('--') + 1]
sys.path.insert(0, HERE)
import model
SCALE = dict(day=1.5, evening=2.0)                 # light stored as 0..1 times this
bin_, views, acc, meshes, nodes, mats = bytearray(), [], [], [], [], []
MATN = {}
FL, US, UB, SS, UI = 5126, 5123, 5121, 5122, 5125
ctype = {US: np.uint16, UB: np.uint8, SS: np.int16, UI: np.uint32, FL: np.float32}


def put(a, comp, kind, norm=False, target=34962, mm=False):
    a = np.ascontiguousarray(a, ctype[comp]); global bin_
    while len(bin_) % 4: bin_ += b'\0'
    stride = a.nbytes // len(a); assert target == 34963 or stride % 4 == 0
    views.append(dict(buffer=0, byteOffset=len(bin_), byteLength=a.nbytes, target=target, **({'byteStride': stride} if target == 34962 else {})))
    d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=kind)
    if norm: d['normalized'] = True
    if mm: d['min'], d['max'] = a[:, :3].min(0).tolist(), a[:, :3].max(0).tolist()
    bin_ += a.tobytes(); acc.append(d); return len(acc) - 1


C0 = np.array([135., 8., -35.]); HALF = 50.         # middle and half size of the box all numbers are stored in
def write(name, tri_corner, pos, attrs, mat):
    """tri_corner: corner index for every triangle corner; attrs: name -> (array per corner, comp, kind, norm)"""
    key = np.concatenate([np.round(pos * 500).astype(np.int64)] + [np.round(a.astype(np.float64) * (65535 if c == US else 1)).astype(np.int64).reshape(len(a), -1) for a, c, *_ in attrs.values()], 1)
    used = np.unique(tri_corner); _, first, inv = np.unique(key[used], axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); m = np.zeros(len(pos), np.int64); m[used] = inv; keep = used[first]; I = m[tri_corner]
    a, b, c = I.reshape(-1, 3).T; ok = (a != b) & (b != c) & (a != c); I = I.reshape(-1, 3)[ok]
    # order of first use, kinder to the graphics card and to compression
    seen = np.full(len(keep), -1); order = []
    for v in I.ravel():
        if seen[v] < 0: seen[v] = len(order); order.append(v)
    I, keep = seen[I], keep[np.array(order)]; P = np.zeros((len(keep), 4)); P[:, :3] = np.round((pos[keep] - C0) / HALF * 32767)
    A = dict(POSITION=put(P, SS, 'VEC3', True, mm=True)); acc[-1]['min'], acc[-1]['max'] = [float(v) for v in P[:, :3].min(0)], [float(v) for v in P[:, :3].max(0)]
    for n, (v, comp, kind, norm) in attrs.items():
        v = v[keep]; q = np.round(np.clip(v, 0, 1) * 65535) if comp == US else v; A[n] = put(q, comp, kind, norm)
    if mat not in MATN: MATN[mat] = len(mats); mats.append(dict(name=mat, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.9)))
    meshes.append(dict(name=name, primitives=[dict(attributes=A, indices=put(I.ravel(), US if len(keep) < 65536 else UI, 'SCALAR', target=34963), material=MATN[mat])]))
    nodes.append(dict(name=name, mesh=len(meshes) - 1, translation=C0.tolist(), scale=[HALF] * 3)); print('OUT', name, 'triangles', len(I), 'points', len(keep))


def corners(m):
    n = len(m.loops); vi = np.empty(n, np.int32); m.loops.foreach_get('vertex_index', vi); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    m.calc_loop_triangles(); t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('loops', t); mi = np.empty(len(m.loop_triangles), np.int32); m.loop_triangles.foreach_get('material_index', mi)
    return np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1), t, mi
def col(m, n): a = np.empty(len(m.color_attributes[n].data) * 4, np.float32); m.color_attributes[n].data.foreach_get('color', a); return a.reshape(-1, 4)[:, :3]
def uv(m, n): a = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[n].data.foreach_get('uv', a); return a.reshape(-1, 2)
def four(a): return np.concatenate([a, np.full((len(a), 1), 255)], 1)
def bytes_(a): return four(np.round(np.clip(a, 0, 1) ** .5 * 255))        # stored as a square root, so dark tones keep their steps
def normals(m): a = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get('vector', a); a = a.reshape(-1, 3); a = np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); return np.concatenate([np.round(a * 127), np.zeros((len(a), 1))], 1)


O = bpy.data.objects
m = O['matte'].data; P, T, M = corners(m); L = uv(m, 'Light'); L = np.stack([L[:, 0], 1 - L[:, 1]], 1); S = uv(m, 'Surface'); c = bytes_(col(m, 'Col'))
for i, k in enumerate(m.materials):
    t = T.reshape(-1, 3)[M == i].ravel(); at = dict(COLOR_0=(c, UB, 'VEC4', True), TEXCOORD_1=(L, US, 'VEC2', True))
    if k.name != 'plain':
        s = S - np.floor(S[t].min(0)); w = float(np.ceil(s[t].max())); at['TEXCOORD_0'] = (s / w, US, 'VEC2', True); mats_extra = w
    else: mats_extra = 1
    write(k.name, t, P, at, k.name); nodes[-1]['extras'] = dict(repeat=mats_extra)
m = O['small'].data; P, T, _ = corners(m); base = col(m, 'Col'); at = {}
for n in ('day', 'evening'):
    f = os.path.join(WORK, f'small-{n}.npy'); at['_' + n.upper()] = (bytes_(base * np.load(f) / SCALE[n]), UB, 'VEC4', True)
write('small', T, P, at, 'small')
ctype[5120] = np.int8
m = O['steel'].data; P, T, _ = corners(m); write('steel', T, P, dict(NORMAL=(normals(m), 5120, 'VEC3', True)), 'steel')
if 'people' in O:
    m = O['people'].data
    P, T, _ = corners(m)
    colors = four(np.round(np.clip(col(m, 'Col'), 0, 1) * 255))
    write('people', T, P, dict(NORMAL=(normals(m), 5120, 'VEC3', True),
                               COLOR_0=(colors, UB, 'VEC4', True)), 'people')
for n in ('glass', 'glass-lit', 'glass-roof'):
    m = O[n].data; P, T, _ = corners(m); write(n, T, P, dict(NORMAL=(normals(m), 5120, 'VEC3', True), COLOR_0=(bytes_(col(m, 'Col') / 2), UB, 'VEC4', True)), n)
while len(bin_) % 4: bin_ += b'\0'
doc = dict(asset=dict(version='2.0', generator='campus-guide building-f/export.py'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=list(range(len(nodes))), extras=dict(roofDeckM=model.TOP, floorSpacingM=model.FL))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(bin_))])
j = json.dumps(doc, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
out = os.path.join(HERE, 'site', 'f', 'building-f.glb')
with open(out, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(bin_)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(bin_), 0x004E4942) + bin_)
import gzip; print('OUT file', os.path.getsize(out), 'zipped', len(gzip.compress(open(out, 'rb').read())))
