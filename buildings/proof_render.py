"""Photo-matched Cycles proof renders for the upgraded ITC campus models (Buildings G, B, E, A).

Usage:
  blender -b <work>/campus.blend --python-exit-code 1 -P proof_render.py -- <out folder> [samples] [shot ...]
Shots: g_photo, b_photo, e_photo, a_dusk
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lookdev

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
SAMPLES = int(args[1]) if len(args) > 1 else 72
SHOTS = args[2:] or ['g_photo', 'b_photo', 'e_photo', 'a_dusk']
os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene
lookdev.configure_cycles(sc, samples=SAMPLES, adaptive=True, threshold=0.012,
                         max_bounces=8, diffuse_bounces=4, glossy_bounces=4,
                         transmission_bounces=8, clamp_indirect=8.0, denoise=True)
lookdev.set_agx(sc, look='AgX - Medium High Contrast', exposure=-0.30)
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'

# Hide bake-only probe helper meshes
for o in bpy.data.objects:
    if o.name.endswith('-small-at'):
        o.hide_render = True

# Polish all building & context materials
for m in bpy.data.materials:
    n = m.name.split('-', 1)[-1]
    if n in ('plain', 'small', 'tile', 'ledge', 'metal', 'louvre', 'lattice', 'sign', 'board', 'plaque', 'mosaic', 'grille', 'sign-b'):
        lookdev.polish_architectural_material(m, n)
    elif n == 'steel':
        lookdev.polish_steel(m)
    elif n == 'glass':
        lookdev.polish_glass(m, lit=False)
        if m.name.startswith('e-'):
            bs = lookdev.find_bsdf(m)
            if bs:
                lookdev.set_input(bs, 'Base Color', (0.014, 0.075, 0.048, 1.0))
    elif n == 'glass-lit':
        lookdev.polish_glass(m, lit=True)
        if m.name.startswith('e-'):
            bs = lookdev.find_bsdf(m)
            if bs:
                lookdev.set_input(bs, 'Base Color', (0.014, 0.075, 0.048, 1.0))
    elif m.name == 'leaf':
        lookdev.polish_foliage(m)


# ---- Upgrade Building G's arched canopy to real translucent smoked-bronze ribbed polycarbonate
#      and its reflecting pool basin to real glossy rippled water (Photo 1)!
def make_polycarbonate_mat():
    mat = bpy.data.materials.new('g-polycarbonate')
    mat.use_nodes = True
    t = mat.node_tree
    bs = lookdev.find_bsdf(mat)
    lookdev.set_input(bs, 'Base Color', (0.19, 0.15, 0.12, 1.0))
    lookdev.set_input(bs, 'Metallic', 0.0)
    lookdev.set_input(bs, 'Roughness', 0.16)
    lookdev.set_input(bs, 'IOR', 1.58)
    lookdev.set_input(bs, 'Transmission Weight', 0.48)
    lookdev.set_input(bs, 'Specular IOR Level', 0.65)
    lookdev.set_input(bs, 'Coat Weight', 0.35)
    lookdev.set_input(bs, 'Coat Roughness', 0.06)
    # Fine longitudinal twin-wall polycarbonate ribs along Y
    geom = t.nodes.new('ShaderNodeNewGeometry')
    wave = t.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs['Scale'].default_value = 18.0
    t.links.new(geom.outputs['Position'], wave.inputs['Vector'])
    bump = t.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.22
    bump.inputs['Distance'].default_value = 0.01
    t.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return mat


def make_water_mat():
    mat = bpy.data.materials.new('g-pool-water')
    mat.use_nodes = True
    t = mat.node_tree
    bs = lookdev.find_bsdf(mat)
    lookdev.set_input(bs, 'Base Color', (0.045, 0.19, 0.25, 1.0))
    lookdev.set_input(bs, 'Metallic', 0.0)
    lookdev.set_input(bs, 'Roughness', 0.025)
    lookdev.set_input(bs, 'IOR', 1.333)
    lookdev.set_input(bs, 'Specular IOR Level', 0.72)
    lookdev.set_input(bs, 'Coat Weight', 0.6)
    lookdev.set_input(bs, 'Coat Roughness', 0.015)
    geom = t.nodes.new('ShaderNodeNewGeometry')
    n = t.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 4.2
    n.inputs['Detail'].default_value = 5.0
    t.links.new(geom.outputs['Position'], n.inputs['Vector'])
    bump = t.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.025
    bump.inputs['Distance'].default_value = 0.01
    t.links.new(n.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return mat


g_obj = bpy.data.objects.get('g-matte')
if g_obj:
    poly_mat = make_polycarbonate_mat()
    water_mat = make_water_mat()
    g_obj.data.materials.append(poly_mat)
    g_obj.data.materials.append(water_mat)
    idx_poly = len(g_obj.data.materials) - 2
    idx_water = len(g_obj.data.materials) - 1
    me = g_obj.data
    for p in me.polygons:
        c = p.center
        # Building G arched canopy sheets ONLY (material 0 + curved roof normal, never vertical plaque/board!)
        if p.material_index == 0 and abs(p.normal.z) > 0.35 and 66.5 < c.x < 84.5 and -16.8 < c.y < -8.35 and 7.85 < c.z < 10.2:
            p.material_index = idx_poly
        # Building G reflecting pool water surface
        elif p.material_index == 0 and abs(p.normal.z) > 0.9 and 64.5 < c.x < 86.5 and -15.1 < c.y < -10.8 and 0.40 < c.z < 0.48:
            p.material_index = idx_water


# ---- Add feathery multi-leaflet golden cane palm clusters in front of Building G's reflecting pool (Photo 1)
def add_palm_cluster(cx, cy, seed=1, scale=1.0):
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(11):
        ang = rng.uniform(0, math.tau)
        r0 = rng.uniform(0.05, 0.65) * scale
        h = rng.uniform(1.6, 3.9) * scale
        lean = rng.uniform(0.25, 0.85) * scale
        segs = 5
        prev = None
        for k in range(segs + 1):
            t = k / segs
            px = cx + math.cos(ang) * (r0 + lean * t * t)
            py = cy + math.sin(ang) * (r0 + lean * t * t)
            pz = h * t
            rad = (0.038 - 0.016 * t) * scale
            ring = [bm.verts.new((px + rad * math.cos(a), py + rad * math.sin(a), pz)) for a in (i * math.tau / 5 for i in range(5))]
            if prev:
                for i in range(5):
                    bm.faces.new((prev[i], prev[(i + 1) % 5], ring[(i + 1) % 5], ring[i]))
            prev = ring
        top = Vector((cx + math.cos(ang) * (r0 + lean), cy + math.sin(ang) * (r0 + lean), h))
        for f in range(9):
            fa = f * (math.tau / 9) + rng.uniform(-0.22, 0.22)
            fl = rng.uniform(1.15, 1.95) * scale
            arch = rng.uniform(0.42, 0.85) * scale
            dir_v = Vector((math.cos(fa), math.sin(fa), 0))
            side_v = Vector((-math.sin(fa), math.cos(fa), 0))
            # 16 slender V-shaped pinnate leaflets along each arching frond stem (true golden cane palm look!)
            for j in range(1, 16):
                u = j / 16.0
                env = math.sin(u * math.pi) ** 0.7
                ll = (0.38 * env + 0.06) * scale
                lw = 0.028 * scale
                base_p = top + dir_v * (u * fl) + Vector((0, 0, arch * math.sin(u * math.pi) - 0.42 * u * u * scale))
                for sgn in (-1, 1):
                    tip = base_p + side_v * (ll * sgn) + dir_v * (ll * 0.42) + Vector((0, 0, -0.22 * ll))
                    v0 = bm.verts.new(base_p - dir_v * lw)
                    v1 = bm.verts.new(base_p + dir_v * lw)
                    v2 = bm.verts.new(tip)
                    bm.faces.new((v0, v1, v2) if sgn > 0 else (v1, v0, v2))
    me = bpy.data.meshes.new(f'palm_{seed}')
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if 'leaf' in bpy.data.materials:
        me.materials.append(bpy.data.materials['leaf'])
    o = bpy.data.objects.new(f'palm_{seed}', me)
    sc.collection.objects.link(o)


# Cluster directly left of Building G's central stairs (in front of west pool) & balancing cluster on far east edge
add_palm_cluster(70.5, -15.3, seed=11, scale=0.92)
add_palm_cluster(91.2, -14.8, seed=22, scale=0.82)


# ---- Add overhead dappled tropical leaf-shadow casters well clear of B & E walls (no wall clipping!)
def add_dapple_canopy(name, cx, cy, cz, rx=6.5, ry=4.5, count=140, seed=7):
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        p = Vector((cx + rng.uniform(-rx, rx), cy + rng.uniform(-ry, ry), cz + rng.uniform(-1.2, 1.2)))
        s = rng.uniform(0.35, 0.78)
        a = rng.uniform(0, math.tau)
        u = Vector((math.cos(a), math.sin(a), rng.uniform(-0.3, 0.3))).normalized() * s
        v = Vector((-math.sin(a), math.cos(a), rng.uniform(-0.3, 0.3))).normalized() * (s * 0.55)
        bm.faces.new([bm.verts.new(p - u - v), bm.verts.new(p + u - v), bm.verts.new(p + u + v), bm.verts.new(p - u + v)])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.visible_camera = False
    o.visible_diffuse = o.visible_glossy = False
    sc.collection.objects.link(o)
    return o


dap_b = add_dapple_canopy('dapple_b', 62.0, 34.0, 12.5, rx=16.0, ry=4.0, count=220, seed=31)
dap_e = add_dapple_canopy('dapple_e', -64.0, 33.0, 12.5, rx=16.0, ry=4.0, count=220, seed=41)

# Upgrade ground-patch material slightly so walkways have crisp concrete micro-grain & subtle specular
gm = bpy.data.materials.get('ground')
if gm:
    lookdev.polish_architectural_material(gm, 'ledge')

bloom = lookdev.setup_bloom_compositor(sc, strength=0.0)
sun = bpy.data.objects['sun']
cam = bpy.data.objects.new('ProofCam', bpy.data.cameras.new('ProofCam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 2500
cam.data.sensor_width = 36

# Exact photo-matched camera setups (eye, target, focal_mm, w, h, night, sun_dir, sky_elev_deg, exposure)
CAMERAS = {
    # Photo 1 match: Building G from SW walkway looking NE toward arched canopy, blue board, maroon plaque, switchback stairs & pool, with Building F peeking on right
    'g_photo': ((62.5, -24.8, 2.2), (79.0, -9.2, 8.6), 23, 1440, 1010, False, Vector((-0.55, -0.45, 0.85)), 50, -0.34),
    # Photo 2 match: Building B south courtyard close-up looking WNW up at warm ochre egg-crate louvers, cantilevered soffit, 'B' letter & e-Learning sign
    'b_photo': ((71.8, 36.2, 1.85), (57.5, 44.5, 6.2), 23, 1440, 1010, False, Vector((-0.45, -0.62, 0.88)), 48, -0.34),
    # Photo 3 match: Building E south courtyard close-up looking WNW up at east corner pier 'E', accordion grille, breeze-block transom & alternating emerald glass/louver bays
    'e_photo': ((-51.8, 36.2, 1.85), (-66.2, 43.5, 6.1), 23, 1440, 1010, False, Vector((-0.45, -0.62, 0.88)), 48, -0.34),
    # Reel 2 drone oblique: unobstructed Building A main entrance, royal-blue 'A', charcoal mosaic open hall, coral-red roof & Buildings I/J in rich blue-hour dusk
    'a_dusk': ((16.5, -31.0, 9.2), (-4.0, -2.5, 6.0), 25, 1600, 960, True, Vector((-0.75, -0.25, 0.55)), 2.2, 0.72),
}

for name in SHOTS:
    eye, aim, lens, w, h, night, sdir, elev, exp = CAMERAS[name]
    cam.location = eye
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = w, h

    # Avoid proxy tree spheres clipping inside Building E/B walls or blocking the tight a_dusk entrance frame
    trees = bpy.data.objects.get('trees')
    if trees:
        trees.hide_render = name in ('b_photo', 'e_photo', 'a_dusk')
        trees.visible_camera = False
        trees.visible_shadow = (name == 'g_photo')
    dap_b.hide_render = (name != 'b_photo')
    dap_e.hide_render = (name != 'e_photo')

    bpy.data.collections['Evening lamps'].hide_render = not night
    for m in bpy.data.materials:
        if m.name.endswith('glass-lit'):
            lookdev.set_glass_emission(m, 2.3 if night else 0.0)

    sky, bg = lookdev.setup_nishita_sky(sc.world, sdir, elevation_deg=elev,
                                        air=1.1, dust=0.95 if not night else 1.4,
                                        ozone=2.8, strength=0.055 if night else 0.32)
    sun.rotation_euler = sdir.normalized().to_track_quat('Z', 'Y').to_euler()
    sun.data.energy = 0.08 if night else 3.6
    sun.data.angle = math.radians(4.5 if night else 1.5)
    sun.data.color = (0.48, 0.68, 1.0) if night else (1.0, 0.94, 0.84)
    sc.view_settings.exposure = exp
    bloom.mute = not night
    lookdev.set_input(bloom, 'Strength', 0.14 if night else 0.0)
    lookdev.set_input(bloom, 'Threshold', 1.2)
    lookdev.set_input(bloom, 'Size', 0.62)

    sc.render.filepath = os.path.join(OUT, f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('PROOF SAVED', sc.render.filepath)
