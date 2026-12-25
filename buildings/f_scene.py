"""Building F keeps its own model, but its light depends on what stands beside it. Put the real A, G and I into F's scene, in place of the simple boxes.
  blender -b ../building-f/building-f.blend -P f_scene.py -- <work folder> day|evening      writes <work>/f-<name>.blend
Then run building-f's own bake.py (light), denoise.py, export.py and lightpics.py on it."""
import bpy, json, os, sys
W, name = sys.argv[sys.argv.index('--') + 1:][:2]; sc = bpy.context.scene; O = bpy.data.objects
gone = [o for o in O if o.name in ('hall G', 'building B', 'building I', 'canteen', 'trees', 'vehicles')]; print('OUT taken out', [o.name for o in gone])
for o in gone: bpy.data.objects.remove(o)
want = ['Building A', 'Building G', 'Building I', 'Lamps a', 'Lamps g', 'Lamps i']
with bpy.data.libraries.load(os.path.join(W, 'campus.blend')) as (a, b): b.collections = [c for c in a.collections if c in want]; b.objects = [o for o in a.objects if o.startswith('near ') or o in ('trees', 'vehicles')]
assert len(b.collections) == 6, [c.name for c in b.collections]
for c in b.collections: (bpy.data.collections['Evening lamps'] if c.name.startswith('Lamps') else sc.collection).children.link(c)
for o in b.objects: bpy.data.collections['Around'].objects.link(o)
for k in bpy.data.materials:
    if k.name in ('a-glass-lit', 'g-glass-lit', 'i-glass-lit'): k.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.6 if name == 'evening' else 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, f'f-{name}.blend'), compress=True, copy=True); print('OUT ready', name, len(O))
