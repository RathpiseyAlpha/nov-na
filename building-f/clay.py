"""plain clay pictures from the two drone viewpoints, to compare the shape with the photos"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import model
args = sys.argv[sys.argv.index('--') + 1:]; out, cams = args[0], json.load(open(args[1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
so, glass = model.build()
def mesh(name, faces, color):
    V, F = [], []
    for f in faces: F.append(tuple(range(len(V), len(V) + len(f)))); V += f
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    k = bpy.data.materials.new(name); k.diffuse_color = (*color, 1); m.materials.append(k); return o
C = {'plain': (.8, .8, .78), 'small': (.86, .86, .86), 'tile': (.72, .42, .28), 'tile2': (.5, .32, .24), 'ledge': (.35, .34, .32), 'metal': (.75, .76, .74), 'steel': (.6, .62, .65)}
for k, c in C.items(): mesh(k, [f['p'] for f in so.faces if f['m'] == k], c)
def quad(g):
    return g['quad'] if 'quad' in g else [(*g['a'], g['z0']), (*g['b'], g['z0']), (*g['b'], g['z1']), (*g['a'], g['z1'])]
mesh('glass', [quad(g) for g in glass], (.07, .1, .11))
mesh('ground', [[(60, -60, 0), (220, -60, 0), (220, 140, 0), (60, 140, 0)]], (.4, .42, .38))
tri = sum(len(f['p']) - 2 for f in so.faces); print('TRI', tri, {k: sum(len(f['p']) - 2 for f in so.faces if f['m'] == k) for k in C}, 'windows', len(glass), 'islands', so.n)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_shadows = True; s.show_cavity = True; s.cavity_type = 'BOTH'; s.show_backface_culling = True; sc.display.light_direction = (-.6, -.45, .66)
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
for n, q, W, H in cams:
    px, py, pz, yaw, pit, f, cx, cy = q
    d = Vector((math.cos(yaw) * math.cos(pit), math.sin(yaw) * math.cos(pit), math.sin(pit))); r = Vector((math.sin(yaw), -math.cos(yaw), 0)); u = r.cross(d)
    cd = bpy.data.cameras.new(n); c = bpy.data.objects.new(n, cd); sc.collection.objects.link(c)
    c.matrix_world = Matrix(((r.x, u.x, -d.x, px), (r.y, u.y, -d.y, py), (r.z, u.z, -d.z, pz), (0, 0, 0, 1)))
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = f * 36 / W; cd.shift_x = -(cx - W / 2) / W; cd.shift_y = (cy - H / 2) / W; cd.clip_end = 3000
    sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100; sc.render.filepath = os.path.join(out, n + '.png'); bpy.ops.render.render(write_still=True)
