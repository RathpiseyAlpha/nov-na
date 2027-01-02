"""Build A, B, G, I and J (with F beside them) in one Blender scene and calculate their light.

  blender -b --factory-startup -P bake.py -- make  <work folder>
  blender -b <work>/campus.blend -P bake.py -- light <work folder> day|evening <samples> <what>      what: a, b, g, i, j or ground; b-small: only the small parts
  blender -b <work>/campus.blend -P bake.py -- look  <work folder> day|evening [name ...]            rendered pictures, to judge the light
"""
import bpy, importlib, json, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); F_DIR = os.path.join(HERE, '..', 'building-f'); sys.path[:0] = [HERE, F_DIR]
from kit import lin
mode, WORK, *rest = sys.argv[sys.argv.index('--') + 1:]
IDS = ('a', 'g', 'i', 'b', 'j', 'e')
GROUND, GPX = (-166., -28., 170., 98.), (3072, 1152)      # the ground that gets one light picture for all buildings: x0, y0, x1, y1
MATTE = ('plain', 'tile', 'ledge', 'metal', 'louvre', 'lattice', 'sign', 'board', 'plaque', 'mosaic', 'grille', 'sign-b')
UNIT = dict(tile=6.4, ledge=4.0, metal=2.0, louvre=1., lattice=1., sign=1., board=1., plaque=1., mosaic=1., grille=1., **{'sign-b': 1.})      # metres covered by one picture; 1: the model already counts in pictures
data = json.load(open(os.path.join(HERE, '..', 'design', 'data', 'campus.json'), encoding='utf-8'))
# heights of the simple neighbours, in metres (E now has its own detailed Blender model!)
HIGH = dict(C=6, D=6, H=14, K=16, M=5, M2=5, x1=8, x3=4.5)
ROOFS = dict(x2=(4., 7.3), x4=(3.3, 3.8), x5=(3.3, 3.8), x6=(3.3, 3.8), x7=(3.3, 3.8), x8=(3.3, 3.8))      # roofs on posts: light gets under them


def pack(rects, size):
    """shelf packing of (w, h) metres into a square picture; returns pixels per metre and places"""
    order = sorted(range(len(rects)), key=lambda i: -rects[i][1])
    def run(k):
        x = y = sh = 0; at = [None] * len(rects)
        for i in order:
            w, h = max(2, rects[i][0] * k) + 4, max(2, rects[i][1] * k) + 4
            if x + w > size: x, y, sh = 0, y + sh, 0
            if y + h > size or w > size: return None
            at[i] = (x + 2, y + 2); x += w; sh = max(sh, h)
        return at
    lo, hi = 1., 200.
    for _ in range(30):
        m = (lo + hi) / 2
        if run(m): lo = m
        else: hi = m
    return lo, run(lo)


def add(name, V, F, coll, mats, midx=None, smooth=None):
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F)
    for k in mats: m.materials.append(k)
    if midx is not None: m.polygons.foreach_set('material_index', midx)
    o = bpy.data.objects.new(name, m); coll.objects.link(o)
    if smooth:
        m.polygons.foreach_set('use_smooth', [True] * len(F)); m.set_sharp_from_angle(angle=math.radians(smooth))
    return o


def material(name, color=None, tex=None, rough=.9, attr='Col'):
    k = bpy.data.materials.new(name); k.use_nodes = True; t = k.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0 if tex or not color else .5
    if color: b.inputs['Base Color'].default_value = (*color, 1); return k
    a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = attr; out = a.outputs['Color']
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(tex, check_existing=True); u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'Surface'; t.links.new(u.outputs[0], i.inputs[0])
        x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs['Factor'].default_value = 1
        t.links.new(out, x.inputs[6]); t.links.new(i.outputs[0], x.inputs[7]); out = x.outputs[2]
    t.links.new(out, b.inputs['Base Color']); return k


def colours(o, name, C): o.data.color_attributes.new(name, 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(C, np.float32).ravel())
def loose(fs):
    V, F, CO = [], [], []
    for f in fs: F.append(list(range(len(V), len(V) + len(f['p'])))); V += f['p']; CO += [(*c, 1) for c in f['c']]
    return V, F, CO
def joined(fs):
    V, idx, F = [], {}, []
    for f in fs:
        q = []
        for p in f['p']:
            r = tuple(round(float(c), 3) for c in p)
            if r not in idx: idx[r] = len(V); V.append(p)
            q.append(idx[r])
        F.append(q if len(set(q)) == len(q) else None)
    return V, F


def building(i, sc, lamp):
    so, glass, info = importlib.import_module(i).build(); B = bpy.data.collections.new('Building ' + i.upper()); sc.collection.children.link(B); size = info['size']
    fs = [f for f in so.faces if f['m'] in MATTE + ('metal2',)]
    for f in fs:
        if f['m'] == 'metal2': f['m'] = 'metal'; f['u0'] = [(v, u) for u, v in f['u0']]        # sheets that run the other way
    CUT, key = 42.0, {}
    for f in fs: f['k'] = key.setdefault((f['i'], int(np.mean([u[0] for u in f['u1']]) // CUT)), len(key))
    box = np.array([[1e9, 1e9, -1e9, -1e9]] * len(key))
    for f in fs:
        u = np.array(f['u1']); b = box[f['k']]; b[:2] = np.minimum(b[:2], u.min(0)); b[2:] = np.maximum(b[2:], u.max(0))
    wh = box[:, 2:] - box[:, :2]; turn = wh[:, 1] > wh[:, 0]; rects = [(h, w) if t else (w, h) for (w, h), t in zip(wh, turn)]
    ppm, at = pack(rects, size); print('OUT', i, 'light picture', size, 'px, pixels per metre', round(ppm, 1), 'filled', round(sum(w * h for w, h in rects) * ppm ** 2 / size ** 2, 2), 'islands', len(key))
    V, F = joined(fs); fs = [f for f, q in zip(fs, F) if q]; F = [q for q in F if q]; U0, U1, CO = [], [], []
    for f in fs:
        k = f['k']; b = box[k]; w, h = rects[k]; s = UNIT.get(f['m'], 4.)
        for (u, v), t, c in zip(f['u1'], f['u0'], f['c']):
            a, d = u - b[0], v - b[1]
            if turn[k]: a, d = d, b[2] - u
            a, d = a / max(w, 1e-6) * max(2, w * ppm), d / max(h, 1e-6) * max(2, h * ppm)
            U1.append(((at[k][0] + a) / size, 1 - (at[k][1] + d) / size)); U0.append((t[0] / s, t[1] / s)); CO.append((*c, 1))
    mats = [material(f'{i}-plain')] + [material(f'{i}-{n}', tex=os.path.join(HERE, 'surfaces', n + '.webp')) for n in MATTE[1:]]
    o = add(i + '-matte', V, F, B, mats, [MATTE.index(f['m']) for f in fs], 32); m = o.data
    m.uv_layers.new(name='Surface').data.foreach_set('uv', np.array(U0).ravel()); m.uv_layers.new(name='Light').data.foreach_set('uv', np.array(U1).ravel()); colours(o, 'Col', CO); o['size'] = size
    V, F, CO = loose([f for f in so.faces if f['m'] == 'small']); o = add(i + '-small', V, F, B, [material(i + '-small')]); colours(o, 'Col', CO)
    probe = [f for f in so.faces if f['m'] == 'small']
    if any('at' in f for f in probe):                             # the light of each corner is measured somewhere else: one tiny triangle there, which throws no shadow
        V = []
        for f in probe:
            p = [Vector(c) for c in f['p']]; n = Vector(f['n']) if 'n' in f else (p[1] - p[0]).cross(p[-1] - p[0]).normalized()
            if n.length < .5: n = Vector((0, 0, 1))
            a = n.orthogonal().normalized() * .004; b = n.cross(a)
            for p in f.get('at') or [c + n * .001 for c in p]: p = Vector(p); V += [p, p + a, p + b]
        o = add(i + '-small-at', V, np.arange(len(V)).reshape(-1, 3).tolist(), B, [material(i + '-small-at', (.8, .8, .8))])
        for k in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(o, 'visible_' + k, False)      # Blender skips an object that nothing can see, so the camera may
    for n in ('day', 'evening'): o.data.color_attributes.new(n, 'FLOAT_COLOR', 'CORNER')
    st = [f for f in so.faces if f['m'] == 'steel']
    if st: V, F = joined(st); add(i + '-steel', V, [f for f in F if f], B, [material(i + '-steel', lin('#c9cfd2'), rough=.35)], smooth=40)
    panes(i, glass, B, i == 'g')
    L = bpy.data.collections.new('Lamps ' + i); bpy.data.collections['Evening lamps'].children.link(L)
    for x, y, z, p in info['lamps']: lamp(x, y, z, p, coll=L)
    tri = lambda n: sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons) if n in bpy.data.objects else 0
    if 'people' in info:                                       # people for the scale: the map lights them, they throw no calculated shadow
        p = info['people']; p.name = i + '-people'; p.hide_render = True; B.objects.link(p)
    sc[i + ' letter'] = info['letter']; print('OUT', i, 'triangles', {n: tri(f'{i}-{n}') for n in ('matte', 'small', 'steel', 'glass', 'glass-lit')})


def panes(i, glass, coll, hall=False):
    rng = np.random.default_rng(3)
    for name, lit in (('glass', 0), ('glass-lit', 1)):                # about four rooms in ten are lit in the evening
        V, F, CO = [], [], []
        for g in glass:
            g.setdefault('on', int(g['kind'] == 'hall' or rng.random() < (.6 if hall else .42)))
            if g['on'] != lit: continue
            q = g.get('quad') or [(*g['a'], g['z0']), (*g['b'], g['z0']), (*g['b'], g['z1']), (*g['a'], g['z1'])]; F.append(list(range(len(V), len(V) + 4))); V += q; s = .55 + .9 * rng.random(); s = g['s'] * (.7 + .4 * s) if 's' in g else s; CO += [(s, s, s, 1)] * 4
        k = material(f'{i}-{name}', (.035, .045, .05), rough=.08); b = k.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*lin('#ffcf8f'), 1); b.inputs['Emission Strength'].default_value = 0
        if F: colours(add(f'{i}-{name}', V, F, coll, [k]), 'Col', CO)


def make():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; W = bpy.data.collections.new('Around'); sc.collection.children.link(W)
    lamps = bpy.data.collections.new('Evening lamps'); sc.collection.children.link(lamps)
    def lamp(x, y, z, power, r=.12, c='#ffd3a0', coll=lamps):
        l = bpy.data.lights.new('lamp', 'POINT'); l.energy = power; l.shadow_soft_size = r; l.color = lin(c); o = bpy.data.objects.new('lamp', l); o.location = (x, y, z); coll.objects.link(o)
    for i in IDS: building(i, sc, lamp)
    # ---- Building F, only as a neighbour; its own light stays as it is
    import model as M
    so, glass = M.build(); V, F, CO = loose([f for f in so.faces if f['m'] != 'glass']); warm = lin('#c98f72')
    k = 0
    for f in so.faces:
        for _ in f['p']:
            if f['m'] in ('tile', 'tile2'): CO[k] = (*warm, 1)
            k += 1
    colours(add('f-all', V, F, W, [material('f-all')]), 'Col', CO)
    for g in glass:
        if g['kind'] == 'roof': g['on'] = 0
    panes('f', glass, W)
    for k in range(4):
        z = (k + 1) * M.FL - .6
        for x in np.arange(M.W_N + 2.5, M.W_ST, 5): lamp(x, M.N0 + 1.1, z, 26)
        for y in [*np.arange(M.CY + 20.5, M.N0, 5.2), *np.arange(9., M.CY - 18, 5.2)]: lamp(M.W_ST + 1.1, y, z, 26)
        if k < 3:
            for x in np.arange(M.W_S + 2.5, M.W_ST + 1, 5): lamp(x, M.S1 - 1.1, z, 26)
    for a in (-20, -7, 7, 20): lamp(M.BX - (M.BAY - 1.3) * math.cos(math.radians(a)), M.CY + (M.BAY - 1.3) * math.sin(math.radians(a)), M.FL - .7, 55)
    for x, y in ((112.5, 60), (112.5, 36), (112.5, 12), (128, 24), (128, 50), (162.5, 36), (157, 8), (157, 64)): lamp(x, y, 4.6, 80, .25)
    # street lamps along the paths, as on the live map: warm pools of light between the buildings
    for x, y in [(x, 40.5) for x in range(-104, 104, 24)] + [(x, -24.5) for x in range(-150, 160, 26)] + [(x, 62) for x in range(-44, 60, 24)] + [(-60, 27.5), (0, 24)]: lamp(x, y, 4.6, 70, .25)
    for x, y in ((-17.8, 27.5), (-17.8, 33.5), (-104.4, 27.1), (-100.4, 31.2)): lamp(x, y, 2.05, 22, .2)      # the cafés
    for y in (14, 27, 40, 53, 66): lamp(-117.4, y, 3.1, 28, .25)      # under the roof of the walkway from A to J
    # ---- ground
    gm = material('ground', tex=os.path.join(F_DIR, 'ground-colours.png')); x0, y0, x1, y1 = GROUND
    def ground(name, V, F, z):
        o = add(name, [(x, y, z) for x, y, _ in V], F, W, [gm]); L = [V[i] for f in F for i in f]
        o.data.uv_layers.new(name='Surface').data.foreach_set('uv', np.array([((p[0] + 197) / 384, (p[1] + 97.5) / 194.8) for p in L]).ravel())
        o.data.uv_layers.new(name='Light').data.foreach_set('uv', np.array([((p[0] - x0) / (x1 - x0), (p[1] - y0) / (y1 - y0)) for p in L]).ravel()); colours(o, 'Col', np.ones((len(L), 4)))
    ground('ground-patch', [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [[0, 1, 2, 3]], 0.)
    ground('ground-campus', [(-197, -97.5, 0), (187, -97.5, 0), (187, 97.3, 0), (-197, 97.3, 0)], [[0, 1, 2, 3]], -.03)
    add('ground-city', [(-600, -600, -.5), (700, -600, -.5), (700, 700, -.5), (-600, 700, -.5)], [[0, 1, 2, 3]], W, [material('city', lin('#cfd0cb'))])
    # ---- simple neighbours
    def prism(name, p, z, h, c):
        A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])); p = p if A > 0 else p[::-1]; n = len(p)
        add(name, [(x, y, z) for x, y in p] + [(x, y, h) for x, y in p], [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n, 2 * n)), list(range(n))[::-1]], W, [material(name, lin(c))])
    for b in data['buildings']:
        z, h = ROOFS.get(b['id'], (0, HIGH.get(b['id'])))
        if h:
            for n, p in enumerate([b['p']] + ([b['p2']] if 'p2' in b else [])): prism(f"near {b['id']}{n}", p, z, h, '#f1eee8')
        if b['style'] in ('natur', 'pavilion'):      # the two cafés: walls, a roof that reaches over them, and the umbrellas
            (x0, y0), (x1, y1) = b['p'][0], b['p'][2]; box = lambda a, c, d, e: [[a, c], [d, c], [d, e], [a, e]]
            if b['style'] == 'natur': prism('near natur walls', box(x0 + 1, y0 + 1, x1 - 3.2, y1 - 1), 0, 2.6, '#8d8378'); prism('near natur roof', b['p'], 2.6, 3.3, '#8e3431')
            else: prism('near pavilion', b['p'], 0, 3.7, '#a9bdac'); prism('near pavilion canopy', box(x0, y0 - 2.2, x1 + 2.2, y1), 2.3, 2.45, '#bfc6c8')
            for n, (x, y) in enumerate(b.get('umbrellas', [])): prism(f'near umbrella {n}', [[x + 1.2 * math.cos(k * math.pi / 4), y + 1.2 * math.sin(k * math.pi / 4)] for k in range(8)], 2.1, 2.3, '#9fb0d2')
    # ---- trees, cars and motorcycles where the campus map puts them
    leaf = material('leaf', lin('#718a52')); rng = np.random.default_rng(11); base = {}
    import bmesh
    for sub in (1, 2):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); base[sub] = (np.array([v.co for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces])); bm.free()
    V, F, n = [], [], 0
    for x, y, r in data['trees']:
        s, h = r * 1.06, r * 1.25 + 1.6; a0 = rng.random() * 6.28; v0, f0 = base[2]
        for i in range(-1, 9):
            a, d = a0 + i * 2.4, 0 if i < 0 else .34 + .3 * ((i * .618) % 1); z = .96 if i < 0 else .78 + .44 * ((i * .382 + .3) % 1) - d * .12; q = .6 if i < 0 else .3 + .13 * ((i * .73 + .3) % 1)
            V.append(v0 * (q * s, q * s, q * h) + (x + math.cos(a) * d * s, y + math.sin(a) * d * s, z * h)); F.append(f0 + n); n += len(v0)
        c = [math.pi / 3 * k for k in range(6)]; V.append(np.array([(x + math.cos(k) * w * s, y + math.sin(k) * w * s, z) for z, w in ((0, .09), (h * .8, .06)) for k in c])); F.append(np.array([t for k in range(6) for t in ((n + k, n + (k + 1) % 6, n + 6 + k), (n + (k + 1) % 6, n + 6 + (k + 1) % 6, n + 6 + k))])); n += 12
    add('trees', np.concatenate(V).tolist(), np.concatenate(F).tolist(), W, [leaf])
    V = []
    for k in json.load(open(os.path.join(HERE, 'vehicles.json'))).values():
        g = np.array(k['geo']).reshape(-1, 3)
        for x, y, t in k['at']: c, s = math.cos(t), math.sin(t); V.append(np.stack([g[:, 0] * c - g[:, 1] * s + x, g[:, 0] * s + g[:, 1] * c + y, g[:, 2]], 1))
    V = np.concatenate(V); add('vehicles', V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist(), W, [material('vehicles', lin('#4b5256'))])
    sun = bpy.data.lights.new('sun', 'SUN'); sc.collection.objects.link(bpy.data.objects.new('sun', sun)); sc.world = bpy.data.worlds.new('sky'); sc.world.use_nodes = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'campus.blend'), compress=True)


def setup(name, samples):
    """Nishita-enriched sky, sun and lamps calibrated to Building F and the live campus map."""
    import lookdev
    sc = bpy.context.scene
    lookdev.configure_cycles(sc, samples=samples, adaptive=False, max_bounces=6,
                             diffuse_bounces=4, glossy_bounces=3, clamp_indirect=6.0, denoise=False)
    night = name == 'evening'; s = bpy.data.objects['sun']; d = (-262, -118, 205) if not night else (-240, -60, 170)
    s.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); s.data.energy = 3.05 if not night else .6; s.data.color = lin('#fff5e6' if not night else '#9dbbe0'); s.data.angle = math.radians(1.4 if not night else 6)
    # Normalize Nishita sky radiance to match NovNa's calibrated sky dome energy while keeping realistic zenith-to-horizon color
    w = sc.world; w.use_nodes = True; wt = w.node_tree; bg = lookdev.find_node(wt, 'BACKGROUND')
    sky = wt.nodes.get('NovNa_Sky') or wt.nodes.new('ShaderNodeTexSky'); sky.name = 'NovNa_Sky'; sky.sky_type = 'NISHITA'; sky.sun_disc = False
    v = Vector(d).normalized(); sky.sun_elevation = math.radians(1.4 if night else 38.0); sky.sun_rotation = math.atan2(-v.x, -v.y); sky.air_density = 1.25; sky.dust_density = 2.0
    norm = wt.nodes.get('NovNa_SkyNorm') or wt.nodes.new('ShaderNodeVectorMath'); norm.name = 'NovNa_SkyNorm'; norm.operation = 'SCALE'
    norm.inputs['Scale'].default_value = 0.24 if night else 0.21
    sm = wt.nodes.get('NovNa_SkyMix') or wt.nodes.new('ShaderNodeMix'); sm.name = 'NovNa_SkyMix'; sm.data_type = 'RGBA'
    sm.inputs[0].default_value = .35 if not night else .65
    sm.inputs[7].default_value = (*lin('#dfeaff' if not night else '#5d8794'), 1)
    wt.links.new(sky.outputs[0], norm.inputs[0]); wt.links.new(norm.outputs[0], sm.inputs[6]); wt.links.new(sm.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = (2.35 if not night else .84) / math.pi
    bpy.data.collections['Evening lamps'].hide_render = not night
    for k in bpy.data.materials:
        if k.name.endswith('glass-lit'):
            bs = lookdev.find_bsdf(k)
            if bs: bs.inputs['Emission Strength'].default_value = 2.6 if night else 0
    return sc


def light(name, samples, what):
    sc = setup(name, samples); t0 = time.time(); O = bpy.data.objects
    def go(o, kind='IMAGE_TEXTURES', uv='Light', bake_type='DIFFUSE'):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        if uv: o.data.uv_layers.active = o.data.uv_layers[uv]
        if bake_type == 'NORMAL':
            bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', target=kind, margin=4, margin_type='EXTEND', use_clear=True, uv_layer=uv)
        else:
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target=kind, margin=4, margin_type='EXTEND', use_clear=True, uv_layer=uv)
        print('OUT', name, bake_type, o.name, round(time.time() - t0, 1), 's')
    only = what.endswith('-small'); what = what.replace('-small', '')
    o = O['ground-patch' if what == 'ground' else what + '-matte']; w, h = GPX if what == 'ground' else (o['size'],) * 2
    img = None if only else bpy.data.images.new('light', w, h, alpha=False, float_buffer=True)
    for k in () if only else (s.material for s in o.material_slots): t = k.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i
    if not only:
        go(o); a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); np.save(os.path.join(WORK, f'{o.name}-{name}.npy'), a.reshape(h, w, 4)[::-1, :, :3].astype(np.float16))
        # Also bake a 1-sample object-space normal map once per mesh so denoise.py preserves sharp corners
        nf = os.path.join(WORK, f'{o.name}-normal.npy')
        if not os.path.exists(nf):
            prev_s = sc.cycles.samples; sc.cycles.samples = 1
            go(o, bake_type='NORMAL')
            img.pixels.foreach_get(a); na = a.reshape(h, w, 4)[::-1, :, :3] * 2.0 - 1.0
            np.save(nf, na.astype(np.float16)); sc.cycles.samples = prev_s
    if what != 'ground':
        at = O.get(what + '-small-at'); o = at or O[what + '-small']; sc.cycles.samples = max(256, samples); ca = o.data.color_attributes; ca.active_color = ca[name]; ca.render_color_index = [c.name for c in ca].index(name); go(o, 'VERTEX_COLORS', '')
        a = np.empty(len(ca[name].data) * 4, np.float32); ca[name].data.foreach_get('color', a); np.save(os.path.join(WORK, f'{what}-small-{name}.npy'), a.reshape(-1, 4)[::3 if at else 1, :3])


VIEWS = dict(a4=((3, -30, 1.7), (-2, -8, 6), 26), b=((-22, 22, 1.7), (4, 44, 5), 24), b2=((-50, 61.6, 3), (10, 57, 5), 20), b3=((60, -2, 46), (-6, 52, 6), 32), j=((-50, 8, 34), (-88, 68, 14), 30), j2=((-112, 60.5, 2), (-90, 66, 5), 22), g3=((52, -46, 9), (76, -4, 8), 26), g4=((88, -32, 1.7), (75, -6, 8), 20), a=((62, -72, 22), (-8, -2, 7), 28), a2=((-176, -13, 1.7), (-128, -1, 8.5), 24), a3=((6, -31, 1.7), (4, 0, 7), 20), g=((146, 74, 24), (80, 14, 9), 28), g2=((112, 38, 1.7), (84, 26, 8), 20), i=((-88, 20, 34), (0, 70, 10), 30), i2=((40, 58.5, 3), (-20, 70, 11), 20), all=((200, -120, 120), (20, 20, 0), 32))
def look(name, *views):
    import lookdev
    sc = setup(name, 96); night = name == 'evening'
    for o in bpy.data.objects: o.hide_render = o.hide_render or o.name.endswith('-small-at')
    lookdev.configure_cycles(sc, samples=96, adaptive=True, threshold=0.012, max_bounces=8, denoise=True)
    lookdev.set_agx(sc, look='AgX - Medium High Contrast', exposure=0.25 if night else -0.25)
    for m in bpy.data.materials:
        n = m.name.split('-', 1)[-1]
        if n in ('plain', 'small', 'tile', 'ledge', 'metal', 'louvre', 'lattice', 'sign', 'board', 'plaque', 'mosaic', 'grille', 'sign-b'):
            lookdev.polish_architectural_material(m, n)
        elif n == 'steel': lookdev.polish_steel(m)
        elif n == 'glass':
            lookdev.polish_glass(m, lit=False)
            if m.name.startswith('e-'):
                bs = lookdev.find_bsdf(m)
                if bs: lookdev.set_input(bs, 'Base Color', (0.012, 0.068, 0.045, 1.0))  # emerald/jade glass (Photo 3)
        elif n == 'glass-lit':
            lookdev.polish_glass(m, lit=True); lookdev.set_glass_emission(m, 2.3 if night else 0.0)
            if m.name.startswith('e-'):
                bs = lookdev.find_bsdf(m)
                if bs: lookdev.set_input(bs, 'Base Color', (0.012, 0.068, 0.045, 1.0))
        elif m.name == 'leaf': lookdev.polish_foliage(m)
    lookdev.setup_bloom_compositor(sc, strength=0.12 if night else 0.0, threshold=1.25, size=0.65)
    for v in views or VIEWS:
        p, t, f = VIEWS[v]; c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); c.location = p; c.rotation_euler = (Vector(p) - Vector(t)).to_track_quat('Z', 'Y').to_euler(); c.data.lens = f; c.data.clip_end = 2000; sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = 1100, 700; sc.render.filepath = os.path.join(WORK, f'look-{name}-{v}.png'); bpy.ops.render.render(write_still=True)


if mode == 'make': make()
elif mode == 'light': light(rest[0], int(rest[1]), rest[2])
elif mode == 'look': look(*rest)
