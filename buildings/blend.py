"""Takes a finished building from its own Blender file (../building-b, ../building-j) and gives it to bake.py, so that it gets the same calculated light
as A, G and I. The shapes and colours stay as they are in that file. Only faces that nobody can see are left out, and the ribs of the blue roofs
become a surface picture. The parts run into each other there (a slat ends inside a pier), so the light of a small part is not measured in its corners but
at the nearest place that is outside every other part ('at').  Runs inside Blender."""
import math, os, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from parts import Soup, tone
HERE = os.path.dirname(os.path.abspath(__file__))
DIRS = [Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)) for k in range(14) for z, a in (((k + .5) / 14, k * 2.39996),)]
NEAR = 8.                                              # a face is seen when a line from it reaches this far


STEPS = (0, .015, .05, .12, .25, .5, .75, .88, .95, .985, 1)
SPOTS = np.array([(u, v) for u in STEPS for v in STEPS])


def read(file):
    path = os.path.join(HERE, '..', file); known = set(bpy.data.collections), set(bpy.data.objects)
    with bpy.data.libraries.load(path) as (a, b):
        b.collections = [c for c in a.collections if c.startswith('02')]; b.objects = [o for o in a.objects if o == 'people']
    coll = next(c for c in bpy.data.collections if c not in known[0] and c.name.startswith('02'))
    return coll, next(o for o in bpy.data.objects if o not in known[1] and o.name.startswith('people'))


def load(file, lit):
    """lit(x, z): is the window at this place of the building lit in the evening?"""
    coll, people = read(file); objects = [o for o in coll.objects if not o.name.endswith('rib')]
    M = objects[0].matrix_basis.copy() if objects[0].parent is None else objects[0].matrix_world.copy()
    from mathutils import Matrix
    M = Matrix.LocRotScale(objects[0].location, objects[0].rotation_euler, None)
    V, F = [], []
    for o in objects:
        n = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(V, F); stat = dict(seen=0, hidden=0); so, glass = Soup(), []

    def seen(q, n):
        """does any of nine points of this piece see further than NEAR?"""
        a = n.orthogonal().normalized(); b = n.cross(a)
        for u, v in ((.5, .5), (.1, .1), (.9, .9), (.1, .9), (.9, .1), (.5, .08), (.5, .92), (.08, .5), (.92, .5)):
            p = q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v) + n * .004
            for d in DIRS:
                if tree.ray_cast(p, a * d.x + b * d.y + n * d.z, NEAR)[0] is None: return True
        return False

    box = [np.array([v.co[:] for v in o.data.vertices]).reshape(-1, 8, 3) for o in objects if not o.name.startswith('Vault')]; box = np.concatenate(box); LO, HI = box.min(1) - .003, box.max(1) + .003      # 3 mm: less than the 4 mm a place stands off its own face

    def free(q, n):
        """for each corner of this piece the nearest place outside every other part, or None when there is none"""
        c = np.array([p[:] for p in q]) + np.array(n[:]) * .004; u, v = SPOTS[:, :1], SPOTS[:, 1:]; P = (c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[3] * (1 - u) + c[2] * u) * v
        near = np.all((LO < P.max(0)) & (HI > P.min(0)), 1); ok = ~np.any(np.all((P[:, None] > LO[near]) & (P[:, None] < HI[near]), 2), 1)
        if not ok.any(): return None
        P = P[ok]; return [tuple(M @ Vector(P[np.argmin(((P - k) ** 2).sum(1))])) for k in c]

    def cut(q, w, h):
        for j in range(h):
            for i in range(w):
                at = lambda u, v: q[0].lerp(q[1], u / w).lerp(q[3].lerp(q[2], u / w), v / h)
                yield i, j, [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
    out = lambda q: [tuple(M @ p) for p in q]
    roofs = {}
    for o in objects:
        name = o.data.materials[0].name.split('.')[0]; col = tuple(o.data.materials[0].diffuse_color[:3]); vault = o.name.startswith('Vault'); me = o.data
        for k, f in enumerate(me.polygons):
            q = [me.vertices[i].co.copy() for i in f.vertices]; n = f.normal.copy(); w, h = (q[1] - q[0]).length, (q[3] - q[0]).length
            if n.z < -.9 and max(p.z for p in q) < .05: continue
            if 'glass' in name:
                if abs(n.z) > .5 or w * h < .12: continue
                lo = [min(me.vertices[i].co[c] for i in range(k // 6 * 8, k // 6 * 8 + 8)) for c in range(3)]; hi = [max(me.vertices[i].co[c] for i in range(k // 6 * 8, k // 6 * 8 + 8)) for c in range(3)]
                for _, _, t in cut(q, max(1, round(w / 4.1)), 1):
                    if seen(t, n): glass.append(dict(quad=out(t), kind='room', on=int(hi[0] - lo[0] < 5 and lit((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2)), s=dict(zip(('glass', 'sky glass', 'shaded glass'), (.85, 1.35, .6)))[name]))
                continue
            if vault and name == 'blue' and n.z > .2 and max(w, h) > 4:
                roofs.setdefault((round(min(p.x for p in q), 1), round(max(p.x for p in q), 1), sum(p.y for p in q) / 4 > 6.9), []).append((q, col)); continue
            if min(w, h) >= .75 and w * h >= 1.5:                                          # a wall or a roof: its light goes into the picture
                nw, nh = max(1, math.ceil(w / 4.2)), max(1, math.ceil(h / 4.2)); P = [t for t in cut(q, nw, nh) if seen(t[2], n)]; stat['hidden'] += nw * nh - len(P); stat['seen'] += len(P)
                if P:
                    i0, i1, j0, j1 = min(t[0] for t in P), max(t[0] for t in P) + 1, min(t[1] for t in P), max(t[1] for t in P) + 1; isl = so.island()
                    for i, j, t in P:
                        u = [((x - i0) * w / nw, (y - j0) * h / nh) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; so.face(out(t), u, isl, u, 'plain', [tone(col, p, .04) for p in t])
                continue
            s = 2.1 if min(w, h) > .5 else 4.1                                             # a small part: its light is kept in its corners
            for _, _, t in cut(q, max(1, math.ceil(w / s - .05)), max(1, math.ceil(h / s - .05))):
                at = seen(t, n) and free(t, n); ok = bool(at); stat['seen' if ok else 'hidden'] += 1
                if ok: so.face(out(t), mat='small', col=col); so.faces[-1]['at'] = at; so.faces[-1]['n'] = tuple(M.to_3x3() @ n)
    for R in roofs.values():                                                               # the blue sheets, with the ribs of the metal picture running down them
        isl, s = so.island(), 0.; R.sort(key=lambda r: min(p.y for p in r[0]))
        for q, col in R:
            L = [p for p in q]; y0, y1 = min(p.y for p in L), max(p.y for p in L); x0, x1 = min(p.x for p in L), max(p.x for p in L)
            z = lambda y: next(p.z for p in L if abs(p.y - y) < 1e-5); d = math.hypot(y1 - y0, z(y1) - z(y0)); m = math.ceil((x1 - x0) / 4.2)
            for i in range(m):
                a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m; t = [Vector((a, y0, z(y0))), Vector((b, y0, z(y0))), Vector((b, y1, z(y1))), Vector((a, y1, z(y1)))]
                u = [(a - x0, s), (b - x0, s), (b - x0, s + d), (a - x0, s + d)]; so.face(out(t), u, isl, u, 'metal', [tuple(min(1, c * 1.3) for c in col)] * 4)
            s += d
    print('OUT', file, stat, 'glass', len(glass), 'roofs', {k: len(v) for k, v in roofs.items()})
    return so, glass, people, M


def extra(so, file, section):
    """adds the boxes of one section of a Blender file to a building as small parts; of slats the side towards the wall and the ends are left out"""
    known = set(bpy.data.objects)
    with bpy.data.libraries.load(os.path.join(HERE, '..', file)) as (a, b): b.objects = [o for o in a.objects if o.startswith(section + ' ')]
    for o in [o for o in bpy.data.objects if o not in known and o.type == 'MESH' and o.name.startswith(section + ' ')]:
        me = o.data; col = tuple(me.materials[0].diffuse_color[:3]); slat = o.name.split('.')[0].endswith('slat')
        for f in me.polygons:
            n = f.normal
            if slat and (n.y > .5 or abs(n.x) > .5): continue
            q = [me.vertices[i].co.copy() for i in f.vertices]; c = sum(q, Vector()) / 4
            so.face([tuple(p) for p in q], mat='small', col=col); so.faces[-1]['at'] = [tuple(p.lerp(c, .4) + n * .004) for p in q]; so.faces[-1]['n'] = tuple(n)
