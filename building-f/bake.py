"""Build Building F in Blender, calculate its light, and write the files for the web.

  blender -b --factory-startup -P bake.py -- make  <work folder> [light picture size]
  blender -b <work>/building-f.blend -P bake.py -- light <work folder> day|evening <samples>
  blender -b <work>/building-f.blend -P bake.py -- look  <work folder> day|evening      a rendered picture, to judge the light
"""
import bpy, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kit import lin, noise
mode, WORK, *rest = sys.argv[sys.argv.index('--') + 1:]
GROUND = (104.0, -18.0, 166.0, 100.0)            # the patch of ground that gets its own light picture
MATTE = ('plain', 'tile', 'ledge', 'metal')
UNIT = dict(tile=6.4, ledge=4.0, metal=2.0)       # metres covered by one texture picture
data = json.load(open(os.path.join(HERE, '..', 'design', 'data', 'campus.json'), encoding='utf-8'))


def pack(rects, size):
    """shelf packing of (w, h) metres into a square picture; returns pixels per metre and places"""
    order = sorted(range(len(rects)), key=lambda i: -rects[i][1])
    def run(k):
        x = y = sh = 0; at = [None] * len(rects)
        for i in order:
            w, h = max(2, rects[i][0] * k) + 5, max(2, rects[i][1] * k) + 5
            if x + w > size: x, y, sh = 0, y + sh, 0
            if y + h > size or w > size: return None
            at[i] = (x + 2.5, y + 2.5); x += w; sh = max(sh, h)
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


def material(name, color=None, tex=None, unit=1., rough=.9, attr='Col', emit=None):
    k = bpy.data.materials.new(name); k.use_nodes = True; t = k.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0 if tex or attr else .5
    if color: b.inputs['Base Color'].default_value = (*color, 1); return k
    a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = attr; out = a.outputs['Color']
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.name = 'surface'; i.image = bpy.data.images.load(tex, check_existing=True)
        u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'Surface'; t.links.new(u.outputs[0], i.inputs[0])
        x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs['Factor'].default_value = 1
        t.links.new(out, x.inputs[6]); t.links.new(i.outputs[0], x.inputs[7]); out = x.outputs[2]
    t.links.new(out, b.inputs['Base Color']); return k


def make(size):
    import model
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; T = lambda n: os.path.join(HERE, 'site', 'f', n)
    B, W = bpy.data.collections.new('Building F'), bpy.data.collections.new('Around'); [sc.collection.children.link(c) for c in (B, W)]
    so, glass = model.build()
    # ---- matte surfaces: long islands are cut so that they fit, then all are packed into one light picture
    fs = [f for f in so.faces if f['m'] in ('plain', 'tile', 'tile2', 'ledge', 'metal')]
    for f in fs:
        if f['m'] == 'tile2': f['m'] = 'tile'; f['c'] = [(c[0] * .72, c[1] * .74, c[2] * .8) for c in f['c']]
    CUT, key = 42.0, {}
    for f in fs:
        f['k'] = key.setdefault((f['i'], int(np.mean([u[0] for u in f['u1']]) // CUT)), len(key))
    box = np.array([[1e9, 1e9, -1e9, -1e9]] * len(key))
    for f in fs:
        u = np.array(f['u1']); b = box[f['k']]; b[:2] = np.minimum(b[:2], u.min(0)); b[2:] = np.maximum(b[2:], u.max(0))
    wh = box[:, 2:] - box[:, :2]; turn = wh[:, 1] > wh[:, 0]; rects = [(h, w) if t else (w, h) for (w, h), t in zip(wh, turn)]
    ppm, at = pack(rects, size); area = sum(w * h for w, h in rects) * ppm ** 2 / size ** 2
    print('OUT light picture', size, 'px, pixels per metre', round(ppm, 1), 'filled', round(area, 2), 'islands', len(key))
    V, idx, F, U0, U1, CO = [], {}, [], [], [], []
    for f in fs:
        q = []
        for p in f['p']:
            r = (round(p[0], 3), round(p[1], 3), round(p[2], 3))
            if r not in idx: idx[r] = len(V); V.append(p)
            q.append(idx[r])
        if len(set(q)) < len(q): continue
        F.append(q); k = f['k']; b = box[k]; w, h = rects[k]
        for (u, v), t, c in zip(f['u1'], f['u0'], f['c']):
            a, d = u - b[0], v - b[1]
            if turn[k]: a, d = d, b[2] - u
            a = a / max(w, 1e-6) * max(2, w * ppm); d = d / max(h, 1e-6) * max(2, h * ppm)
            U1.append(((at[k][0] + a) / size, 1 - (at[k][1] + d) / size))
            s = UNIT.get(f['m'], 4.); U0.append((t[0] / s, t[1] / s)); CO.append((*c, 1))
        f['ok'] = 1
    fs = [f for f in fs if f.get('ok')]
    mats = [material('plain')] + [material(n, tex=T(n + '.webp')) for n in MATTE[1:]]
    o = add('matte', V, F, B, mats, [MATTE.index(f['m']) for f in fs], 32); m = o.data
    m.uv_layers.new(name='Surface').data.foreach_set('uv', np.array(U0).ravel()); m.uv_layers.new(name='Light').data.foreach_set('uv', np.array(U1).ravel())
    m.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(CO).ravel())
    # The upper stair risers abut the plinth. Drop coincident internal faces
    # after UV assignment to preserve the packed layout of all visible surfaces.
    m.validate()
    # ---- small parts keep their light in the corners
    ss = [f for f in so.faces if f['m'] == 'small']; V, F, CO = [], [], []
    for f in ss: F.append(list(range(len(V), len(V) + len(f['p'])))); V += f['p']; CO += [(*c, 1) for c in f['c']]
    o = add('small', V, F, B, [material('small')]); o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(CO).ravel())
    for n in ('day', 'evening'): o.data.color_attributes.new(n, 'FLOAT_COLOR', 'CORNER')
    st = [f for f in so.faces if f['m'] == 'steel']; V, idx, F = [], {}, []
    for f in st:
        q = []
        for p in f['p']:
            r = tuple(round(c, 3) for c in p)
            if r not in idx: idx[r] = len(V); V.append(p)
            q.append(idx[r])
        if len(set(q)) == len(q): F.append(q)
    add('steel', V, F, B, [material('steel', lin('#c9cfd2'), rough=.35)], smooth=40)
    # ---- glass; about four rooms in ten are lit in the evening
    rng = np.random.default_rng(3)
    for name, lit in (('glass', 0), ('glass-lit', 1), ('glass-roof', 2)):
        V, F, CO = [], [], []
        for g in glass:
            g.setdefault('lit', 2 if g['kind'] == 'roof' else int(g['kind'] == 'hall' or rng.random() < .42))
            if g['lit'] != lit: continue
            q = g.get('quad') or [(*g['a'], g['z0']), (*g['b'], g['z0']), (*g['b'], g['z1']), (*g['a'], g['z1'])]
            F.append(list(range(len(V), len(V) + 4))); V += q; s = .55 + .9 * rng.random(); CO += [(s, s, s, 1)] * 4
        k = material(name, (.019, .054, .05), rough=.105, attr=None); k.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*lin('#ffcf8f'), 1); k.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
        o = add(name, V, F, B, [k]); o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(CO).ravel())
    # ---- the ground patch, and what stands around: ground, conference hall, canteen, trees
    x0, y0, x1, y1 = GROUND; nx, ny = 31, 59
    V = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0) for j in range(ny + 1) for i in range(nx + 1)]; F = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)]
    gm = material('ground', tex=os.path.join(HERE, 'ground-colours.png'))
    def ground(name, V, F, z):
        o = add(name, [(x, y, z) for x, y, _ in V], F, W, [gm]); L = [V[i] for f in F for i in f]
        o.data.uv_layers.new(name='Surface').data.foreach_set('uv', np.array([((p[0] + 197) / 384, (p[1] + 97.5) / 194.8) for p in L]).ravel())
        o.data.uv_layers.new(name='Light').data.foreach_set('uv', np.array([((p[0] - x0) / (x1 - x0), (p[1] - y0) / (y1 - y0)) for p in L]).ravel())
        o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.ones(4 * len(L))); return o
    ground('ground-patch', V, F, 0.)
    ground('ground-campus', [(-197, -97.5, 0), (187, -97.5, 0), (187, 97.3, 0), (-197, 97.3, 0)], [[0, 1, 2, 3]], -.03)
    add('ground-city', [(-600, -600, -.5), (700, -600, -.5), (700, 700, -.5), (-600, 700, -.5)], [[0, 1, 2, 3]], W, [material('city', lin('#cfd0cb'))])
    def prism(name, p, h, c):
        A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])); p = p if A > 0 else p[::-1]; n = len(p)
        add(name, [(x, y, 0) for x, y in p] + [(x, y, h) for x, y in p], [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n, 2 * n))], W, [material(name, lin(c))])
    for b in data['buildings']:
        if b['id'] == 'G': prism('hall G', b['p'], 9.5, '#cfd0cc')
        if b['id'] == 'M2': prism('canteen', b['p'], 5.0, '#eceae4')
        if b['id'] in ('B', 'I'): prism('building ' + b['id'], b['p'], 11 if b['id'] == 'B' else 27, '#f3f1ec')
    leaf = material('leaf', lin('#718a52')); rng = np.random.default_rng(11)
    import bmesh
    bm = bmesh.new()
    from mathutils import Matrix
    for x, y, r in data['trees']:
        if not (60 < x < 190 and -60 < y < 110): continue
        s, h = r * 1.06, r * 1.25 + 1.6; a0 = rng.random() * 6.28
        for i in range(-1, 9):
            a, d = a0 + i * 2.4, 0 if i < 0 else .34 + .3 * ((i * .618) % 1); z = .96 if i < 0 else .78 + .44 * ((i * .382 + .3) % 1) - d * .12; q = .6 if i < 0 else .3 + .13 * ((i * .73 + .3) % 1)
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=Matrix.Translation((x + math.cos(a) * d * s, y + math.sin(a) * d * s, z * h)) @ Matrix.Diagonal((q * s, q * s, q * h, 1)))
        bmesh.ops.create_cone(bm, segments=6, radius1=.09 * s, radius2=.06 * s, depth=h * .8, matrix=Matrix.Translation((x, y, h * .4)))
    m = bpy.data.meshes.new('trees'); bm.to_mesh(m); bm.free(); m.materials.append(leaf); W.objects.link(bpy.data.objects.new('trees', m))
    # motorcycles and cars, exactly where the campus map puts them (saved from the page), so that their shadows are in the light
    f = os.path.join(HERE, 'vehicles.json')
    if os.path.exists(f):
        V = json.load(open(f)); V = [(V[i], V[i + 1], V[i + 2]) for i in range(0, len(V), 3)]
        add('vehicles', V, [[i, i + 1, i + 2] for i in range(0, len(V), 3)], W, [material('vehicles', lin('#4b5256'))])
    sun = bpy.data.lights.new('sun', 'SUN'); sc.collection.objects.link(bpy.data.objects.new('sun', sun)); sc.world = bpy.data.worlds.new('sky'); sc.world.use_nodes = True
    lamps = bpy.data.collections.new('Evening lamps'); sc.collection.children.link(lamps)
    def lamp(x, y, z, power, r=.12, c='#ffd3a0'):
        l = bpy.data.lights.new('lamp', 'POINT'); l.energy = power; l.shadow_soft_size = r; l.color = lin(c); o = bpy.data.objects.new('lamp', l); o.location = (x, y, z); lamps.objects.link(o)
    M = model
    for k in range(4):
        z = (k + 1) * M.FL - .6
        for x in np.arange(M.W_N + 2.5, M.W_ST, 5): lamp(x, M.N0 + 1.1, z, 26)
        for y in np.arange(M.CY + 20.5, M.N0, 5.2): lamp(M.W_ST + 1.1, y, z, 26)
        for y in np.arange(9., M.CY - 18, 5.2): lamp(M.W_ST + 1.1, y, z, 26)
        if k < 3:
            for x in np.arange(M.W_S + 2.5, M.W_ST + 1, 5): lamp(x, M.S1 - 1.1, z, 26)
    for a in (-20, -7, 7, 20): lamp(M.BX - (M.BAY - 1.3) * math.cos(math.radians(a)), M.CY + (M.BAY - 1.3) * math.sin(math.radians(a)), M.FL - .7, 55)
    for i in range(10): t = math.radians(18 + 36 * i); lamp(M.CX + 7 * math.cos(t), M.CY + 7 * math.sin(t), M.TOP + .45, 9, .15)
    for x, y in ((112.5, 60), (112.5, 36), (112.5, 12), (128, 24), (128, 50), (162.5, 36), (157, 8), (157, 64)): lamp(x, y, 4.6, 80, .25)
    tri = lambda n: sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
    print('OUT triangles', {n: tri(n) for n in ('matte', 'small', 'steel', 'glass', 'glass-lit', 'glass-roof')})
    # Open with a renderable courtyard view. The proxy context still casts shadows.
    from mathutils import Vector
    camera = bpy.data.objects.new('Courtyard', bpy.data.cameras.new('Courtyard'))
    sc.collection.objects.link(camera)
    camera.location = (110, 43, 2)
    camera.rotation_euler = (Vector((135,32,8)) - camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens = 24
    camera.data.clip_end = 2000
    sc.camera = camera
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_location = (137,36,8)
                space.region_3d.view_distance = 68
                space.region_3d.view_rotation = Vector((1,-.48,-.42)).to_track_quat('-Z','Y')
                space.overlay.show_overlays = False
                space.shading.color_type = 'MATERIAL'
                space.shading.show_cavity = True
    from people import add_people
    add_people()
    setup('day', 64)
    sc.cycles.use_denoising = True
    bpy.ops.file.pack_all()
    sc['light size'] = size; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'building-f.blend'), compress=True)


def setup(name, samples):
    sys.path.insert(0, os.path.join(HERE, '..', 'buildings')); import lookdev
    sc = bpy.context.scene
    lookdev.configure_cycles(sc, samples=samples, adaptive=False, max_bounces=6,
                             diffuse_bounces=4, glossy_bounces=3, clamp_indirect=6.0, denoise=False)
    night = name == 'evening'; s = bpy.data.objects['sun']
    d = (-262, -118, 205) if not night else (-240, -60, 170)      # the same sun as the campus map
    from mathutils import Vector
    s.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); s.data.energy = 3.05 if not night else .6; s.data.color = lin('#fff5e6' if not night else '#9dbbe0'); s.data.angle = math.radians(1.4 if not night else 6)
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
    bs = lookdev.find_bsdf(bpy.data.materials['glass-lit'])
    if bs: bs.inputs['Emission Strength'].default_value = 2.6 if night else 0
    return sc


def light(name, samples):
    sc = setup(name, samples); size = sc['light size']; t0 = time.time()
    # Figures use live light. Keep them out of the permanent wall and pavement lighting.
    if 'people' in bpy.data.objects:
        bpy.data.objects['people'].hide_render = True
    def target(img, mats):
        for k in mats:
            t = k.node_tree; i = t.nodes.get('bake') or t.nodes.new('ShaderNodeTexImage'); i.name = 'bake'; i.image = img; t.nodes.active = i
    def go(o, img, kind='IMAGE_TEXTURES', uv='Light', bake_type='DIFFUSE'):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        if img: o.data.uv_layers.active = o.data.uv_layers[uv]
        if bake_type == 'NORMAL':
            bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', target=kind, margin=4, margin_type='EXTEND', use_clear=True, uv_layer=uv if img else '')
        else:
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target=kind, margin=4, margin_type='EXTEND', use_clear=True, uv_layer=uv if img else '')
        print('OUT', name, bake_type, o.name, round(time.time() - t0, 1), 's')
    O = bpy.data.objects
    for o, w, h in ((O['matte'], size, size), (O['ground-patch'], size // 4, size // 2)):
        img = bpy.data.images.new('light', w, h, alpha=False, float_buffer=True); target(img, [s.material for s in o.material_slots]); go(o, img)
        a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); np.save(os.path.join(WORK, f'{o.name}-{name}.npy'), a.reshape(h, w, 4)[::-1, :, :3].astype(np.float16))
        nf = os.path.join(WORK, f'{o.name}-normal.npy')
        if not os.path.exists(nf):
            prev_s = sc.cycles.samples; sc.cycles.samples = 1
            go(o, img, bake_type='NORMAL')
            img.pixels.foreach_get(a); np.save(nf, (a.reshape(h, w, 4)[::-1, :, :3] * 2.0 - 1.0).astype(np.float16)); sc.cycles.samples = prev_s
        bpy.data.images.remove(img)
    o = O['small']; sc.cycles.samples = max(256, samples); ca = o.data.color_attributes; ca.active_color = ca[name]; ca.render_color_index = [c.name for c in ca].index(name); go(o, None, 'VERTEX_COLORS')
    a = np.empty(len(ca[name].data) * 4, np.float32); ca[name].data.foreach_get('color', a); np.save(os.path.join(WORK, f'small-{name}.npy'), a.reshape(-1, 4)[:, :3])


def look(name):
    sys.path.insert(0, os.path.join(HERE, '..', 'buildings')); import lookdev
    sc = setup(name, 96); night = name == 'evening'
    lookdev.configure_cycles(sc, samples=96, adaptive=True, threshold=0.012, max_bounces=8, denoise=True)
    lookdev.set_agx(sc, look='AgX - Medium High Contrast', exposure=0.35 if night else -0.25)
    lookdev.polish_building_f_scene(storey_height=4.4)
    lookdev.set_glass_emission(bpy.data.materials['glass-lit'], 2.3 if night else 0.0)
    lookdev.setup_bloom_compositor(sc, strength=0.12 if night else 0.0, threshold=1.25, size=0.65)
    from mathutils import Vector
    for i, (p, t, f) in enumerate((((82, -28, 34), (138, 36, 6), 30), ((205, -30, 46), (142, 34, 6), 30))):
        c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); c.location = p; c.rotation_euler = (Vector(p) - Vector(t)).to_track_quat('Z', 'Y').to_euler(); c.data.lens = f; c.data.clip_end = 2000; sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = 1100, 700; sc.render.filepath = os.path.join(WORK, f'look-{name}-{i}.png'); bpy.ops.render.render(write_still=True)


if mode == 'make': make(int(rest[0]) if rest else 4096)
elif mode == 'light': light(rest[0], int(rest[1]))
elif mode == 'look': look(rest[0])
