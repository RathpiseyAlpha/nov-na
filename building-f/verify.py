"""Check the editable Building F scene, including dimensions used by the scale page.
blender -b building-f.blend --python-exit-code 1 -P verify.py
"""
from collections import Counter
from math import isclose, isfinite
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import FL, LOW, STEM, TOP
from people import PEOPLE, HEIGHT


def near(a,b):
    return isclose(a,b,abs_tol=.002)


objects = bpy.data.objects
assert bpy.context.scene.camera
for name in ['glass','glass-lit','glass-roof','small','matte','steel','people']:
    obj = objects[name]
    mesh = obj.data
    assert all(isfinite(c) for v in mesh.vertices for c in v.co), name
    assert not mesh.validate(), name
    assert mesh.polygons and not obj.hide_render, name
for image in bpy.data.images:
    if image.source == 'FILE' and image.type == 'IMAGE':
        assert image.packed_file, image.name
uv = objects['matte'].data.uv_layers['Light']
assert all(0 <= c <= 1 for l in uv.data for c in l.uv)
assert near(max(v.co.z for v in objects['small'].data.vertices), TOP+3.3)
assert all(map(near, (FL, LOW, STEM, TOP), (4.4, 13.55, 17.95, 21.8))), 'Update the height annotations'
for x,y,_,_,_ in PEOPLE:
    zz = [v.co.z for v in objects['people'].data.vertices if abs(v.co.x-x)<.75 and abs(v.co.y-y)<.75]
    assert near(min(zz),0) and near(max(zz),HEIGHT)
    print('Figure at',x,y,'height',round(max(zz)-min(zz),3))
rows = Counter()
doors = 0
for name in ['glass','glass-lit']:
    m = objects[name].data
    for f in m.polygons:
        x,y,z = f.center
        if 130 < x < 134 and 29 < y < 43 and z>FL:
            rows[int(z/FL)] += 1
        if 135 < x < 138 and 30 < y < 42 and z<FL:
            heights = [m.vertices[idx].co.z for idx in f.vertices]
            assert near(min(heights),.28) and near(max(heights),2.91)
            doors += 1
assert rows == {1:4, 2:4, 3:4, 4:4}, rows
assert doors == 5, doors
print('Verified tower glazing, entrance, people, packed textures, light UVs and mesh data')
