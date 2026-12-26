"""Plain clay pictures of one building from given cameras, to lay over the photos.
  blender -b --factory-startup -P clay.py -- <a|g|i> <out folder> <cameras.json>      camera: name, [px,py,pz,yaw,pitch,f,cx,cy], width, height"""
import bpy, importlib, json, math, os, sys
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ids, out, cams = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
COL = dict(plain=(.8, .8, .78), small=(.88, .88, .88), tile=(.72, .42, .28), ledge=(.35, .34, .32), metal=(.6, .62, .6), metal2=(.6, .62, .6), steel=(.55, .6, .65), louvre=(.42, .37, .3), lattice=(.5, .5, .45), sign=(.6, .1, .08), board=(.95, .95, .95))


def mesh(name, faces, color):
    V, F = [], []
    for f in faces:
        F.append(tuple(range(len(V), len(V) + len(f)))); V += f
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    k = bpy.data.materials.new(name); k.diffuse_color = (*color, 1); m.materials.append(k)


for i in ids:
    so, glass, info = importlib.import_module(i).build()
    n = {k: sum(len(f['p']) - 2 for f in so.faces if f['m'] == k) for k in COL}
    print('TRI', i, sum(n.values()) + 2 * len(glass), {k: v for k, v in n.items() if v}, 'glass', len(glass), 'islands', so.n)
    for k, c in COL.items():
        if n[k]: mesh(i + k, [f['p'] for f in so.faces if f['m'] == k], c)
    mesh(i + 'glass', [g.get('quad') or [(*g['a'], g['z0']), (*g['b'], g['z0']), (*g['b'], g['z1']), (*g['a'], g['z1'])] for g in glass], (.07, .1, .11))
mesh('ground', [[(-400, -300, 0), (400, -300, 0), (400, 400, 0), (-400, 400, 0)]], (.4, .42, .38))
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_shadows = True; s.show_cavity = True; s.cavity_type = 'BOTH'; s.show_backface_culling = True; sc.display.light_direction = (-.6, -.45, .66)
sc.view_settings.view_transform = 'Standard'
for n, q, W, H in json.load(open(cams)):
    px, py, pz, yaw, pit, f, cx, cy = q[:8]
    d = Vector((math.cos(yaw) * math.cos(pit), math.sin(yaw) * math.cos(pit), math.sin(pit))); r = Vector((math.sin(yaw), -math.cos(yaw), 0)); u = r.cross(d)
    cd = bpy.data.cameras.new(n); c = bpy.data.objects.new(n, cd); sc.collection.objects.link(c)
    c.matrix_world = Matrix(((r.x, u.x, -d.x, px), (r.y, u.y, -d.y, py), (r.z, u.z, -d.z, pz), (0, 0, 0, 1)))
    if len(q) > 8: c.matrix_world = c.matrix_world @ Matrix.Rotation(q[8], 4, 'Z')
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = f * 36 / W; cd.shift_x = -(cx - W / 2) / W; cd.shift_y = (cy - H / 2) / W; cd.clip_end = 3000
    sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = os.path.join(out, n + '.png'); bpy.ops.render.render(write_still=True)
