"""The invented town on the front page: five kinds of places in colour, the city around them in grey. No real place is shown.
  B=../tools/blender/blender.exe;  $B -b --factory-startup -P town.py -- <out folder> <shot,shot> <day,evening> <samples> <scale>
x east, y north, z up, in metres. The camera stands in the south-west. Yellow is kept for the destination, blue for the way."""
import bpy, sys, os, math, random, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
OUT, SHOTS, LIGHTS, SAMPLES, SCALE = (sys.argv[sys.argv.index('--') + 1:] + [None] * 5)[:5]
R = random.Random(11); PI = math.pi

def lin(h): return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
class Mesh:
    def __init__(s): s.v, s.f, s.c = [], [], []
    def face(s, pts, col):
        n = len(s.v); s.v += pts; s.f.append(tuple(range(n, n + len(pts)))); s.c += [(*col, 1)] * len(pts)
    def box(s, x0, y0, x1, y1, z0, z1, col, top=None):
        a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
        for p, q in ((a, b), (b, c), (c, d), (d, a)): s.face([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], col)
        s.face([(*p, z1) for p in (a, b, c, d)], top or col)
    def disc(s, x, y, r, z, col, n=40): s.face([(x + r * math.cos(2 * PI * i / n), y + r * math.sin(2 * PI * i / n), z) for i in range(n)], col)
    def tube(s, x, y, r, z0, z1, col, n=20, r1=None):
        r1 = r if r1 is None else r1; P = [(math.cos(2 * PI * i / n), math.sin(2 * PI * i / n)) for i in range(n)]
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]; s.face([(x + a[0] * r, y + a[1] * r, z0), (x + b[0] * r, y + b[1] * r, z0), (x + b[0] * r1, y + b[1] * r1, z1), (x + a[0] * r1, y + a[1] * r1, z1)], col)
        s.face([(x + a[0] * r1, y + a[1] * r1, z1) for a in P], col)
    def make(s, name, mat):
        m = bpy.data.meshes.new(name); m.from_pydata(s.v, [], s.f); a = m.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER'); i = 0
        flat = [x for c in s.c for x in c]; a.data.foreach_set('color', flat); m.materials.append(mat); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
solid, glass, lamp, ribbon, glow, copper, steel, water = (Mesh() for _ in range(8))
C = {k: lin(v) for k, v in dict(city='#d5d8d6', roof='#e3e5e3', road='#c9cccb', walk='#d8dad8', dash='#eceeed', white='#f6f4ee', stone='#e6dcc8', stoneroof='#d2c6ae', teal='#2f8f8b', tealroof='#cfdedd', red='#c4473a', brick='#b9573f', green='#7fa65a', lawn='#93b56a', pitch='#5f9a56', path='#d9cfbd', tar='#7e888b', line='#ffffff', copper='#5fa08c', steel='#9fb2bb', rail='#75665a', blue='#3f7fb3', grey='#aeb7ba', goal='#ffb800', goalroof='#ffc42e', goalside='#f0a800', water='#6fb4c9', terra='#c96f4c', dark='#4c5a60', track='#b85c46').items()}
WIN = lin('#5b7684'); WINGREY = lin('#bfc4c5')

def windows(x0, y0, x1, y1, z0, z1, step=3.6, storey=3.6, w=.62, wh=.55, grey=False, faces='swen', lit=.45):
    n = max(1, int((z1 - z0) / storey)); sh = (z1 - z0) / n
    for f in faces:
        a, b = (x0, x1) if f in 'sn' else (y0, y1); k = max(1, int((b - a - 1) / step)); st = (b - a) / k
        for i in range(k):
            u0, u1 = a + st * (i + .5 - w / 2), a + st * (i + .5 + w / 2)
            for j in range(n):
                q0, q1 = z0 + sh * (j + .5 - wh / 2), z0 + sh * (j + .5 + wh / 2); e = .06
                P = {'s': [(u0, y0 - e, q0), (u1, y0 - e, q0), (u1, y0 - e, q1), (u0, y0 - e, q1)], 'n': [(u1, y1 + e, q0), (u0, y1 + e, q0), (u0, y1 + e, q1), (u1, y1 + e, q1)], 'w': [(x0 - e, u1, q0), (x0 - e, u0, q0), (x0 - e, u0, q1), (x0 - e, u1, q1)], 'e': [(x1 + e, u0, q0), (x1 + e, u1, q0), (x1 + e, u1, q1), (x1 + e, u0, q1)]}[f]
                (lamp if (not grey and R.random() < lit) else glass).face(P, WINGREY if grey else WIN)
def block(x0, y0, x1, y1, h, wall, roof, z=0, band=None, par=.9, units=True, **k):
    solid.box(x0, y0, x1, y1, z, z + h, wall, roof); t = .5
    for a in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)): solid.box(*a, z + h, z + h + par, band or wall)
    windows(x0, y0, x1, y1, z + .4, z + h - .3, **k)
    if units and (x1 - x0) > 14 and (y1 - y0) > 10:
        for idx in range(int((x1 - x0) / 16) + 1): u, v = R.uniform(x0 + 3, x1 - 7), R.uniform(y0 + 2.5, y1 - 6); solid.box(u, v, u + 3.6, v + 2.6, z + h, z + h + 1.65 + idx * .14, C['roof'] if k.get('grey') else C['grey'])
def gable(x0, y0, x1, y1, z, rise, col, over=1.2, along='x', end=None):
    x0 -= over; x1 += over; y0 -= over; y1 += over; e = end or C['white']
    if along == 'x':
        m = (y0 + y1) / 2; solid.face([(x0, y0, z), (x1, y0, z), (x1, m, z + rise), (x0, m, z + rise)], col); solid.face([(x1, y1, z), (x0, y1, z), (x0, m, z + rise), (x1, m, z + rise)], col)
        for x in (x0 + over, x1 - over): solid.face([(x, y0 + over, z), (x, y1 - over, z), (x, m, z + rise * .93)], e)
    else:
        m = (x0 + x1) / 2; solid.face([(x0, y1, z), (x0, y0, z), (m, y0, z + rise), (m, y1, z + rise)], col); solid.face([(x1, y0, z), (x1, y1, z), (m, y1, z + rise), (m, y0, z + rise)], col)
        for y in (y0 + over, y1 - over): solid.face([(x0 + over, y, z), (x1 - over, y, z), (m, y, z + rise * .93)], e)
def vault(x0, x1, y0, y1, z, rise, cols, n=14, rib=6, mesh=None):
    target = mesh or solid
    m, w = (x0 + x1) / 2, (x1 - x0) / 2; k = max(1, round((y1 - y0) / rib)); A = [(m - w * math.cos(PI * i / n), z + rise * math.sin(PI * i / n)) for i in range(n + 1)]
    for j in range(k):
        a, b = y0 + (y1 - y0) * j / k, y0 + (y1 - y0) * (j + 1) / k
        for i in range(n): target.face([(A[i][0], b, A[i][1]), (A[i][0], a, A[i][1]), (A[i + 1][0], a, A[i + 1][1]), (A[i + 1][0], b, A[i + 1][1])], cols[(j if len(cols) > 1 else 0) % len(cols)])
    for y in (y0, y1): target.face([(p[0], y, p[1]) for p in A], C['steel'])
def dome(x, y, z, r, col, n=28, m=9, mesh=None):
    target = mesh or solid
    for j in range(m):
        a, b = PI / 2 * j / m, PI / 2 * (j + 1) / m
        for i in range(n):
            p, q = 2 * PI * i / n, 2 * PI * (i + 1) / n; F = lambda t, s: (x + r * math.cos(t) * math.cos(s), y + r * math.cos(t) * math.sin(s), z + r * math.sin(t)); target.face([F(a, p), F(a, q), F(b, q), F(b, p)], col)
def ground(x0, y0, x1, y1, col, z=.12): solid.box(x0, y0, x1, y1, 0, z, col)

# ---- small things that repeat: trees, cars, stalls
def material(name, attr=True, rough=.85, col=(1, 1, 1), emit=0, metal=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = .25
    if attr: a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'; m.node_tree.links.new(a.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*col, 1)
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def blob(col, trunk, seed):
    r = random.Random(seed); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); base = bpy.context.object; V, F = [v.co.copy() for v in base.data.vertices], [tuple(f.vertices) for f in base.data.polygons]; bpy.data.objects.remove(base)
    m = Mesh(); m.tube(0, 0, .22, 0, 2.6, trunk, 6)
    for _ in range(6):
        c = Vector((r.uniform(-1.3, 1.3), r.uniform(-1.3, 1.3), r.uniform(3, 5.2))); s = r.uniform(1.4, 2.1); k = r.uniform(.86, 1.1); P = [c + v * s * r.uniform(.88, 1.1) for v in V]
        for f in F: m.face([tuple(P[i]) for i in f], tuple(min(1, x * k) for x in col))
    o = m.make(f'tree{seed}', MATTE); bpy.context.scene.collection.objects.unlink(o); return o.data
def car(col):
    m = Mesh(); m.box(-2.2, -.9, 2.2, .9, .35, 1.0, col); m.box(-1.2, -.8, 1.3, .8, 1.0, 1.6, lin('#3d4a50'), col); o = m.make('car', MATTE); bpy.context.scene.collection.objects.unlink(o); return o.data
MATTE = material('matte'); GREENS = [blob(lin(c), lin('#7a6350'), i) for i, c in enumerate(('#6f9a4b', '#7fa856', '#5f8c45', '#8bb163'))]; GREYS = [blob(lin(c), lin('#c5c7c5'), 20 + i) for i, c in enumerate(('#c8cdca', '#d2d6d3', '#bfc6c3'))]
CARS = [car(lin(c)) for c in ('#f4f5f5', '#e9ecec', '#4a565c', '#9fb0b7', '#b4483c', '#3f6f9c')]; GCARS = [car(lin(c)) for c in ('#e9ebea', '#b9bfbf', '#d5d9d8')]
def put(data, x, y, s=1, rot=0, z=0): o = bpy.data.objects.new('i', data); o.location = (x, y, z); o.scale = (s, s, s * R.uniform(.9, 1.15) if s != 1 else 1); o.rotation_euler = (0, 0, rot); bpy.context.scene.collection.objects.link(o)
def tree(x, y, s=None, grey=False): put(R.choice(GREYS if grey else GREENS), x, y, (s or R.uniform(.85, 1.35) * 1.25) + .001, R.uniform(0, 6))
def row(x0, y0, x1, y1, gap=8, **k):
    n = max(1, round(math.hypot(x1 - x0, y1 - y0) / gap))
    for i in range(n + 1): tree(x0 + (x1 - x0) * i / n + R.uniform(-.6, .6), y0 + (y1 - y0) * i / n + R.uniform(-.6, .6), **k)
def cars(x0, y0, n, gap=3, rot=PI / 2, skip=.25, data=None, dx=1, dy=0):
    for i in range(n):
        if R.random() > skip: put(R.choice(data or CARS), x0 + gap * i * dx, y0 + gap * i * dy, 1, rot)
def light(x, y, z=5): LAMPS.append((x, y, z)); solid.tube(x, y, .12, 0, z, C['grey'], 6)
LAMPS = []

# ---- the grid. Blocks are 122 x 92, streets 18 wide
PX, PY, BX, BY = 140, 110, 61, 46
TAKEN = {(0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1), (2, 2), (1, -1), (0, -1)}
solid.box(-1500, -1300, 1900, 1900, -1, 0, C['road'])
for i in range(-8, 11):
    for j in range(-8, 13):
        cx, cy = PX * i, PY * j
        for d in range(-60, 61, 12):
            solid.face([(cx + d, cy + 54.8, .03), (cx + d + 5, cy + 54.8, .03), (cx + d + 5, cy + 55.2, .03), (cx + d, cy + 55.2, .03)], C['dash'])
        for d in range(-48, 49, 12): solid.face([(cx + 69.8, cy + d, .03), (cx + 70.2, cy + d, .03), (cx + 70.2, cy + d + 5, .03), (cx + 69.8, cy + d + 5, .03)], C['dash'])
        if abs(i) < 5 and abs(j) < 5:
            for _ in range(3): put(R.choice(GCARS), cx + R.uniform(-55, 55), cy + 55 + R.choice((-3.6, 3.6)), 1, 0)
            for _ in range(2): put(R.choice(GCARS), cx + 70 + R.choice((-3.6, 3.6)), cy + R.uniform(-42, 42), 1, PI / 2)
        if (i, j) in TAKEN: continue
        ground(cx - BX, cy - BY, cx + BX, cy + BY, C['walk'], .2)
        if i == 2 and j > 2:                                              # the tracks leave the station to the north
            for x in (-24, -8, 8, 24): solid.box(cx + x - 3, cy - 55, cx + x + 3, cy + 55, .2, .35, C['walk'])
            for s in (-1, 1): row(cx + s * 44, cy - 44, cx + s * 44, cy + 44, 13, grey=True)
            continue
        nx, ny = R.choice(((4, 2), (5, 2), (3, 2), (4, 3))); far = max(abs(i), abs(j)); tall = R.random() < .13 and far > 1 and not (i <= 0 and j <= 0)
        for a in range(nx):
            for b in range(ny):
                w, d = 2 * BX / nx, 2 * BY / ny; x0, y0 = cx - BX + w * a, cy - BY + d * b
                if R.random() < .09: [tree(x0 + R.uniform(5, w - 5), y0 + R.uniform(5, d - 5), grey=True) for _ in range(5)]; continue
                g = R.uniform(1.2, 3); h = R.choice((8, 10, 12, 14, 16, 18, 22)); h = h * 1.9 if tall and R.random() < .4 else h
                if i <= 1 and j < 0: h = min(h, 13)
                x, y, X, Y = x0 + g, y0 + g, x0 + w - g, y0 + d - g
                if far < 5: block(x, y, X, Y, h, C['city'], C['roof'], grey=True, faces='sw', step=4.4)
                else: solid.box(x, y, X, Y, 0, h, C['city'], C['roof'])
                if R.random() < .3 and X - x > 16: solid.box(x + 4, y + 4, X - 6, Y - 6, h, h + 4, C['city'], C['roof'])
        if far < 6: row(cx - BX + 3, cy - BY - 2, cx + BX - 3, cy - BY - 2, 17, grey=True); row(cx - BX - 2, cy - BY + 5, cx - BX - 2, cy + BY - 5, 19, grey=True)

# ---- hospital, x -61..201, y -46..46: the place with the route
ground(-61, -46, 201, 46, C['path']); ground(-58, 38, 198, 45, C['lawn'], .2)
ground(-61, -33, 178, -21, C['tar'], .16); ground(-58, -45, 198, -36, C['lawn'], .2)
ground(-31, -47, -21, -30, C['tar'], .24); block(-46, 8, 8, 34, 15, C['white'], C['tealroof'], band=C['teal']); block(8, 12, 70, 36, 26, C['white'], C['tealroof'], band=C['teal']); block(70, 6, 118, 32, 19, C['white'], C['tealroof'], band=C['teal'])
for x0, y0, x1, y1, h in ((-46, 8, 8, 34, 15), (70, 6, 118, 32, 19)): solid.box(x0 - .15, y0 - .15, x1 + .15, y1 + .15, h * .48, h * .48 + .7, C['teal'])
solid.box(26, 11.7, 34, 12.2, 1, 27.5, C['teal']); solid.tube(48, 24, 9.5, 26.9, 28.2, C['teal'], 40); solid.disc(48, 24, 8.4, 28.25, C['white'])
for a in ((44, 19.5, 45.6, 28.5), (50.4, 19.5, 52, 28.5), (45.6, 23.2, 50.4, 24.8)): solid.box(*a, 28.25, 28.4, C['teal'])
solid.box(16, -8, 44, 12, 5, 5.8, C['teal']); [solid.tube(x, -6, .4, 0, 5, C['white'], 8) for x in (18, 30, 42)]
for x in (19, 25, 38): solid.box(x, -3, x + 2.4, 3, .5, 2.9, C['white']); solid.box(x - .05, -3.05, x + 2.45, 3.05, 1.4, 1.8, C['red'])
G = (138, 0, 184, 32); keep, solid = solid, glow; block(*G, 21, C['goal'], C['goalroof'], band=C['goalside'], lit=.7); solid.box(150, 8, 168, 24, 21, 25, C['goal'], C['goalroof']); solid.box(154, -4, 166, 0, 4, 4.6, C['goalside']); solid = keep; lamp.face([(156, -.12, .2), (164, -.12, .2), (164, -.12, 3.6), (156, -.12, 3.6)], WIN)
ground(-52, -18, 8, 4, C['lawn'], .2); ground(78, -17, 128, 2, C['lawn'], .2)
for x in range(-46, 6, 11): tree(x, -4 + R.uniform(-6, 3))
for x in range(84, 126, 11): tree(x, -5 + R.uniform(-3, 3))
row(-50, 41, 192, 41, 9); row(192, -34, 192, 34, 9); row(20, -41, 190, -41, 15, s=.62); cars(98, -39.5, 0)
for x in (-40, 0, 40, 80, 120, 170): light(x, -34.5)

# ---- campus, x -61..201, y 64..156
ground(-61, 64, 201, 156, C['lawn']); ground(-56, 100, 196, 106, C['path'], .2); ground(66, 66, 73, 154, C['path'], .208)
for x0, y0, x1, y1, h in ((-50, 76, 52, 92, 13), (-50, 114, 20, 130, 13), (86, 134, 190, 150, 17), (30, 112, 46, 150, 13)):
    solid.box(x0, y0, x1, y1, 0, h, C['white']); windows(x0, y0, x1, y1, .4, h - .3); gable(x0, y0, x1, y1, h, 6, C['red'], along='x' if x1 - x0 > y1 - y0 else 'y')
ground(88, 70, 190, 98, C['track'], .22)
solid.box(94, 74, 184, 94, .2, .3, C['pitch'])
for a in ((94, 74, 184, 74.7), (94, 93.3, 184, 94), (94, 74.7, 94.7, 93.3), (183.3, 74.7, 184, 93.3), (138.6, 74.7, 139.4, 93.3)): solid.box(*a, .3, .34, C['line'])
row(-54, 69, 60, 69, 9); row(-54, 153, 24, 153, 8); row(-54, 97, 60, 97, 11); row(84, 110, 192, 110, 9); row(84, 126, 192, 126, 9); row(60, 110, 60, 152, 8)
for x in (-30, 20, 80, 130, 180): light(x, 108)

# ---- museum, x -61..61, y -156..-64
ground(-61, -156, 61, -64, C['path']); ground(-56, -150, -10, -124, C['lawn'], .2); ground(10, -150, 56, -124, C['lawn'], .2)
for k in range(5): solid.box(-20 + k, -120 + k * 1.2, 20 - k, -110, 0, .7 * (k + 1), C['stone'])
block(-46, -110, 46, -74, 13, C['stone'], C['stoneroof'], units=False, step=6, storey=13, w=.34, wh=.55); solid.box(-47, -111, 47, -73, 12.2, 13.4, C['stone'], C['stoneroof'])
for x in range(-16, 17, 4): solid.tube(x, -112.4, .85, 3.5, 13, C['white'], 12)
solid.box(-19, -114.4, 19, -108, 13, 14.6, C['stone']); gable(-19, -114.4, 19, -84, 14.6, 5.4, C['stoneroof'], .6, 'y', C['stone'])
solid.tube(0, -90, 13, 13, 21, C['stone'], 28); windows(-8, -103.2, 8, -80, 15, 20, faces='s', step=4, w=.4); dome(0, -90, 21, 12.4, C['copper'], mesh=copper); copper.tube(0, -90, 1.6, 33, 36, C['copper'], 10, .5)
solid.tube(0, -137, 7, 0, .8, C['stone'], 32); water.disc(0, -137, 6.2, .84, C['water']); solid.tube(0, -137, 1, .8, 2.6, C['stone'], 12)
for x in (-50, -38, -26, -14, 14, 26, 38, 50): tree(x, -126, .7); tree(x, -148, .7)
row(-55, -112, -55, -70, 8); row(55, -112, 55, -70, 8); [light(x, -121) for x in (-30, 30)]

# ---- market, x 79..201, y -156..-64
ground(79, -156, 201, -64, C['path'])
for k in range(4): x = 90 + k * 25; solid.box(x, -112, x + 24, -72, 0, 9, C['stone']); windows(x, -112, x + 24, -72, .3, 6.5, faces='s', step=6, storey=6, w=.7, wh=.8, lit=1); gable(x, -112, x + 24, -72, 9, 7, C['terra'], .8, 'y', C['stone'])
windows(90, -112, 190, -72, .3, 8, faces='w', step=6, storey=8, w=.6, wh=.6)
AW = [('red', 'white'), ('blue', 'white'), ('teal', 'white'), ('green', 'white')]
for r in range(4):
    for k in range(13):
        x, y = 86 + k * 8.6, -152 + r * 9
        if R.random() < .06: continue
        a = R.choice(AW)
        for s in range(5): solid.face([(x + s * 1.2, y, 2.5), (x + s * 1.2 + 1.2, y, 2.5), (x + s * 1.2 + 1.2, y + 4.6, 3.6), (x + s * 1.2, y + 4.6, 3.6)], C[a[s % 2]])
        solid.box(x + .3, y + .8, x + 5.7, y + 2.2, 0, 1.1, C['brick']); solid.box(x + .6, y + 1, x + 5.4, y + 2, 1.1, 1.5, C[R.choice(('green', 'red', 'terra', 'lawn'))])
        for dx in (0.1, 5.9): solid.tube(x + dx, y + .1, .08, 0, 2.5, C['grey'], 5)
        if k % 3 == 1: LAMPS.append((x + 3, y + 2, 2.4))
row(196, -150, 196, -70, 10)

# ---- station, x 219..341, y -46..266
ground(219, -46, 341, 266, C['path']); X0 = 280
for x in (-24, -8, 8, 24):
    solid.box(X0 + x - 3, -4, X0 + x + 3, 1200, .12, .3, C['grey'])
    for s in (-.75, .75): solid.box(X0 + x + s - .12, -4, X0 + x + s + .12, 1200, .3, .5, C['rail'])
for x in (-16, 0, 16): solid.box(X0 + x - 3.6, 0, X0 + x + 3.6, 200, .12, 1.2, C['stone'])
vault(X0 - 33, X0 + 33, 2, 118, 7, 17, [C['steel'], lin('#d3e0e4')], mesh=steel); [solid.box(X0 + s * 33 - .8, 2, X0 + s * 33 + .8, 118, 0, 7, C['brick']) for s in (-1, 1)]; windows(X0 - 33.8, 2, X0 + 33.8, 118, .5, 6.5, faces='w', step=6, storey=6, w=.5, wh=.7, lit=.8)
for x, a, n, c in ((-24, 60, 7, 'blue'), (8, 100, 6, 'red'), (24, 40, 6, 'teal')):
    for k in range(n): y = a + k * 21; solid.box(X0 + x - 1.6, y, X0 + x + 1.6, y + 20, .9, 4.4, C[c], C['white']); windows(X0 + x - 1.6, y + 1, X0 + x + 1.6, y + 19, 2.2, 3.8, faces='we', step=2.6, storey=2, w=.7, wh=.8, lit=1)
block(X0 - 44, -30, X0 + 44, 2, 14, C['brick'], C['stoneroof'], units=False, step=6, storey=7, w=.45, wh=.7, lit=.7); solid.box(X0 - 45, -31, X0 + 45, 3, 13.4, 14.4, C['stone'])
solid.box(X0 - 41, -33, X0 - 31, -22, 0, 28, C['brick']); gable(X0 - 41, -33, X0 - 31, -22, 28, 6, C['copper'], .8, 'x', C['brick'])
for p in ([(X0 - 36 + 3.4 * math.cos(2 * PI * i / 24), -33.15, 23 + 3.4 * math.sin(2 * PI * i / 24)) for i in range(24)], [(X0 - 41.15, -27.5 - 3.4 * math.cos(2 * PI * i / 24), 23 + 3.4 * math.sin(2 * PI * i / 24)) for i in range(24)]): lamp.face(p, C['white'])
row(224, -38, 336, -40, 9); row(224, 6, 224, 260, 10); row(336, 6, 336, 260, 10)
for x in range(238, 330, 24): light(x, -36)
for y in range(130, 200, 22): light(X0 - 16, y); light(X0 + 16, y)

# ---- the way, only inside the hospital, on open ground
def round_off(P, r=9, n=8):
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, b, c = map(Vector, (a, b, c)); p, q = b + (a - b).normalized() * r, b + (c - b).normalized() * r; out += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in (i / n for i in range(n + 1))]
    return out + [P[-1]]
ROUTE = round_off([(-26, -47), (-26, -27), (160, -27), (160, -3)])
def strip(P, w, z, col):
    P = [Vector(p) for p in P]; N = []
    for i, p in enumerate(P): d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); N.append(Vector((-d.y, d.x)) * w / 2)
    for i in range(len(P) - 1): ribbon.face([(*(P[i] - N[i]), z), (*(P[i + 1] - N[i + 1]), z), (*(P[i + 1] + N[i + 1]), z), (*(P[i] + N[i]), z)], col)
strip(ROUTE, 4.6, .5, (1, 1, 1)); strip(ROUTE, 3.1, .6, lin('#1f45ff')); ribbon.disc(*ROUTE[0], 4.6, .62, (1, 1, 1)); ribbon.disc(*ROUTE[0], 3.2, .66, lin('#1f45ff'))

# ---- light, camera, pictures (AgX + Nishita sky + micro-bevels + AO + reflective accents + evening bloom)
def _node(t, kind): return next(n for n in t.nodes if n.type == kind)
def _wire_arch_matte(m, bevel_r=.14, ao_dist=3.0, ao_dark=.78, rmin=.66, rmax=.88, bump_str=.042):
    t = m.node_tree; b = _node(t, 'BSDF_PRINCIPLED'); vc = _node(t, 'VERTEX_COLOR')
    geom = t.nodes.new('ShaderNodeNewGeometry'); pos = geom.outputs['Position']
    n_mac = t.nodes.new('ShaderNodeTexNoise'); n_mac.inputs['Scale'].default_value = .045; n_mac.inputs['Detail'].default_value = 5; t.links.new(pos, n_mac.inputs['Vector'])
    n_gr = t.nodes.new('ShaderNodeTexNoise'); n_gr.inputs['Scale'].default_value = .9; n_gr.inputs['Detail'].default_value = 6; t.links.new(pos, n_gr.inputs['Vector'])
    ao = t.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = ao_dist
    mr_ao = t.nodes.new('ShaderNodeMapRange'); mr_ao.inputs[3].default_value = ao_dark; mr_ao.inputs[4].default_value = 1.0; t.links.new(ao.outputs['AO'], mr_ao.inputs[0])
    ao_tint = t.nodes.new('ShaderNodeMix'); ao_tint.data_type = 'RGBA'; ao_tint.inputs[6].default_value = (.76, .74, .71, 1); ao_tint.inputs[7].default_value = (1, 1, 1, 1); t.links.new(mr_ao.outputs[0], ao_tint.inputs[0])
    mul = t.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; t.links.new(vc.outputs[0], mul.inputs[6]); t.links.new(ao_tint.outputs[2], mul.inputs[7])
    t.links.new(mul.outputs[2], b.inputs['Base Color'])
    mr_r = t.nodes.new('ShaderNodeMapRange'); mr_r.inputs[1].default_value = .25; mr_r.inputs[2].default_value = .75; mr_r.inputs[3].default_value = rmin; mr_r.inputs[4].default_value = rmax; t.links.new(n_mac.outputs['Fac'], mr_r.inputs[0]); t.links.new(mr_r.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = .45
    bv = t.nodes.new('ShaderNodeBevel'); bv.samples = 4; bv.inputs['Radius'].default_value = bevel_r
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump_str; bp.inputs['Distance'].default_value = .06; t.links.new(n_gr.outputs['Fac'], bp.inputs['Height']); t.links.new(bv.outputs['Normal'], bp.inputs['Normal']); t.links.new(bp.outputs['Normal'], b.inputs['Normal'])

_wire_arch_matte(MATTE, bevel_r=.14, ao_dist=3.0, ao_dark=.76)
GOAL = material('goal'); _wire_arch_matte(GOAL, bevel_r=.14, ao_dist=2.4, ao_dark=.82, rmin=.52, rmax=.72)
_node(GOAL.node_tree, 'BSDF_PRINCIPLED').inputs['Coat Weight'].default_value = .08
GOAL.node_tree.links.new(_node(GOAL.node_tree, 'VERTEX_COLOR').outputs[0], _node(GOAL.node_tree, 'BSDF_PRINCIPLED').inputs['Emission Color'])

GLASS = material('glass', rough=.04); gb = _node(GLASS.node_tree, 'BSDF_PRINCIPLED'); gb.inputs['IOR'].default_value = 1.52; gb.inputs['Specular IOR Level'].default_value = .65; gb.inputs['Coat Weight'].default_value = .4; gb.inputs['Coat Roughness'].default_value = .02
LIT = material('lit', rough=.06); lb = _node(LIT.node_tree, 'BSDF_PRINCIPLED'); lb.inputs['IOR'].default_value = 1.52; lb.inputs['Specular IOR Level'].default_value = .6; lb.inputs['Coat Weight'].default_value = .3
# Per-window Kelvin & brightness variation for evening windows
lt = LIT.node_tree; lgeom = lt.nodes.new('ShaderNodeNewGeometry')
ldiv = lt.nodes.new('ShaderNodeVectorMath'); ldiv.operation = 'DIVIDE'; ldiv.inputs[1].default_value = (3.4, 3.4, 3.5); lt.links.new(lgeom.outputs['Position'], ldiv.inputs[0])
lfl = lt.nodes.new('ShaderNodeVectorMath'); lfl.operation = 'FLOOR'; lt.links.new(ldiv.outputs['Vector'], lfl.inputs[0])
lwn = lt.nodes.new('ShaderNodeTexWhiteNoise'); lt.links.new(lfl.outputs['Vector'], lwn.inputs['Vector'])
lramp = lt.nodes.new('ShaderNodeValToRGB'); lramp.color_ramp.elements[0].color = (1.0, .54, .20, 1); e_mid = lramp.color_ramp.elements.new(.55); e_mid.color = (1.0, .79, .48, 1); lramp.color_ramp.elements[2].color = (.94, .95, 1.0, 1)
lt.links.new(lwn.outputs['Value'], lramp.inputs['Fac']); lt.links.new(lramp.outputs['Color'], lb.inputs['Emission Color'])
lsep = lt.nodes.new('ShaderNodeSeparateColor'); lt.links.new(lwn.outputs['Color'], lsep.inputs['Color'])
lmr = lt.nodes.new('ShaderNodeMapRange'); lmr.inputs[3].default_value = .55; lmr.inputs[4].default_value = 1.35; lt.links.new(lsep.outputs['Red'], lmr.inputs[0])
lit_scale = lt.nodes.new('ShaderNodeValue'); lit_scale.outputs[0].default_value = 0.0
lmul = lt.nodes.new('ShaderNodeMath'); lmul.operation = 'MULTIPLY'; lt.links.new(lmr.outputs[0], lmul.inputs[0]); lt.links.new(lit_scale.outputs[0], lmul.inputs[1]); lt.links.new(lmul.outputs[0], lb.inputs['Emission Strength'])

COPPER = material('copper', rough=.34, metal=.68); _wire_arch_matte(COPPER, bevel_r=.12, ao_dist=2.5, ao_dark=.74, rmin=.28, rmax=.48, bump_str=.05); _node(COPPER.node_tree, 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .68
STEEL = material('steel', rough=.30, metal=.58); _wire_arch_matte(STEEL, bevel_r=.12, ao_dist=2.2, ao_dark=.78, rmin=.24, rmax=.42, bump_str=.04); _node(STEEL.node_tree, 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .58; _node(STEEL.node_tree, 'BSDF_PRINCIPLED').inputs['Coat Weight'].default_value = .2
WATER = material('water', rough=.04, metal=0); wb = _node(WATER.node_tree, 'BSDF_PRINCIPLED'); wb.inputs['IOR'].default_value = 1.333; wb.inputs['Coat Weight'].default_value = .5; wb.inputs['Coat Roughness'].default_value = .02
wt = WATER.node_tree; wn = wt.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 2.6; wn.inputs['Detail'].default_value = 4; wt.links.new(wt.nodes.new('ShaderNodeNewGeometry').outputs['Position'], wn.inputs['Vector'])
wbp = wt.nodes.new('ShaderNodeBump'); wbp.inputs['Strength'].default_value = .05; wbp.inputs['Distance'].default_value = .04; wt.links.new(wn.outputs['Fac'], wbp.inputs['Height']); wt.links.new(wbp.outputs['Normal'], wb.inputs['Normal'])

WAY = material('way', rough=1); BULB = material('bulb', False, col=lin('#ffd9a0'), emit=0)
nt = WAY.node_tree; em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.15; nt.links.new(_node(nt, 'VERTEX_COLOR').outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], _node(nt, 'OUTPUT_MATERIAL').inputs[0])
glow.make('glow', GOAL); solid.make('solid', MATTE); glass.make('glass', GLASS); lamp.make('lamp', LIT); copper.make('copper', COPPER); steel.make('steel', STEEL); water.make('water', WATER); way = ribbon.make('way', WAY)
S = bpy.context.scene; S.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
_dev = os.environ.get('NOVNA_CYCLES_BACKEND', 'OPTIX').upper(); pr.compute_device_type = _dev; pr.get_devices()
for d in pr.devices: d.use = d.type == _dev
S.cycles.device = 'GPU'; S.cycles.samples = int(SAMPLES); S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .012; S.cycles.use_denoising = True
if 'RGB_ALBEDO_NORMAL' in {i.identifier for i in S.cycles.bl_rna.properties['denoising_input_passes'].enum_items}: S.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
if 'ACCURATE' in {i.identifier for i in S.cycles.bl_rna.properties['denoising_prefilter'].enum_items}: S.cycles.denoising_prefilter = 'ACCURATE'
S.cycles.max_bounces = 8; S.cycles.diffuse_bounces = 4; S.cycles.glossy_bounces = 4; S.cycles.sample_clamp_indirect = 8
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
sun = bpy.data.lights.new('sun', 'SUN'); sun.angle = .024; so = bpy.data.objects.new('sun', sun); S.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-62))
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; wt2 = W.node_tree; bg = _node(wt2, 'BACKGROUND'); sky = wt2.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_disc = False; sky.air_density = 1.25; sky.dust_density = 1.8; sky.ozone_density = 1.2
sky_mix = wt2.nodes.new('ShaderNodeMix'); sky_mix.data_type = 'RGBA'; wt2.links.new(sky.outputs[0], sky_mix.inputs[6]); wt2.links.new(sky_mix.outputs[2], bg.inputs[0])
bulbs = []
for x, y, z in LAMPS: l = bpy.data.lights.new('l', 'POINT'); l.color = lin('#ffc880'); l.shadow_soft_size = .65; o = bpy.data.objects.new('l', l); o.location = (x, y, z + .4); S.collection.objects.link(o); bulbs.append((o, l, z))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 5000
VL = bpy.context.view_layer; VL.use_pass_mist = True; S.use_nodes = True; T = S.node_tree; rl = _node(T, 'R_LAYERS'); cp = _node(T, 'COMPOSITE')
mix = T.nodes.new('CompositorNodeMixRGB'); glare = T.nodes.new('CompositorNodeGlare'); glare.glare_type = 'BLOOM'; glare.quality = 'HIGH'
T.links.new(rl.outputs['Mist'], mix.inputs[0]); T.links.new(rl.outputs['Image'], mix.inputs[1]); T.links.new(mix.outputs[0], glare.inputs['Image']); T.links.new(glare.outputs['Image'], cp.inputs[0])
#        width, height, look at, distance, turn, height angle, lens angle, shift, ribbon in the picture
VIEWS = {'hero-wide': (1600, 900, (128, 34), 1500, 33, 41, 23.4, (-.165, -.022), False), 'hero-tall': (780, 900, (128, 30), 1500, 33, 48, 16.4, (.0, .075), False),
         'step-1': (900, 675, (128, 34), 1200, 33, 48, 23.5, (0, 0), False), 'step-2': (900, 675, (24, -14), 520, 24, 44, 17.5, (0, 0), True), 'step-3': (900, 675, (146, 0), 440, 40, 42, 17.5, (0, .03), True)}
LABELS = {'hospital': (-22, 21, 17), 'campus': (138, 142, 25), 'market': (140, -92, 17), 'museum': (32, -92, 15), 'station': (280, 60, 25), 'goal': (161, 16, 26)}
meta = {}
for name in SHOTS.split(','):
    w, h, at, dist, az, tilt, fov, sh, line = VIEWS[name]; k = float(SCALE); S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = round(w * k), round(h * k), 100
    a, t = math.radians(az), math.radians(tilt); d = Vector((-math.sin(a) * math.cos(t), -math.cos(a) * math.cos(t), math.sin(t))); co.location = Vector((*at, 0)) + d * dist; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.sensor_fit = 'HORIZONTAL'; cam.angle = math.radians(fov); cam.shift_x, cam.shift_y = sh; way.hide_render = not line; W.mist_settings.start = dist * 1.02; W.mist_settings.depth = dist * .62; W.mist_settings.falloff = 'QUADRATIC'; VL.update()
    P = lambda x, y, z: (lambda q: [round(q.x * 100, 1), round((1 - q.y) * 100, 1)])(world_to_camera_view(S, co, Vector((x, y, z))))
    meta[name] = dict(size=[w, h], line=[P(*p, .6) for p in ROUTE], labels={n: P(*p) for n, p in LABELS.items()})
    for l in LIGHTS.split(','):
        day = l == 'day'
        sun.energy = 3.2 if day else .32; sun.angle = .022 if day else .06; sun.color = lin('#fff2dc') if day else lin('#8eb9e8')
        sky.sun_elevation = math.radians(42 if day else 2.2); sky.sun_rotation = math.radians(-62)
        sky_mix.inputs[0].default_value = .15 if day else .55; sky_mix.inputs[7].default_value = (*(lin('#dcebf2') if day else lin('#1d4459')), 1)
        bg.inputs[1].default_value = .32 if day else .26
        S.view_settings.exposure = -.26 if day else .35
        mix.inputs[2].default_value = (*lin('#dfe5e4' if day else '#0d252c'), 1)
        lit_scale.outputs[0].default_value = 0.0 if day else 2.1
        _node(GOAL.node_tree, 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 0.0 if day else .55
        glare.mute = day; glare.inputs['Strength'].default_value = 0.0 if day else .11; glare.inputs['Threshold'].default_value = 1.1; glare.inputs['Size'].default_value = .60
        for o, x, z in bulbs: x.energy = 0 if day else (1750 if z > 3 else 720); o.hide_render = day
        S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(OUT, f'{name}-{l}.png'); bpy.ops.render.render(write_still=True)
f = os.path.join(OUT, 'meta.json'); old = json.load(open(f)) if os.path.exists(f) else {}; json.dump({**old, **meta}, open(f, 'w'))
