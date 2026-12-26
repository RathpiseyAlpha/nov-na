"""Check the saved scene before using the comparison."""
import bpy
import math

def close(x,y):
    return math.isclose(x,y,abs_tol=.002)

def highest(objects):
    return max((o.matrix_world @ v.co).z for o in objects for v in o.data.vertices)

old,bldg=[next(c for c in bpy.data.collections if c.name.startswith(tag)) for tag in ('01','02')]
assert old.hide_render and not bldg.hide_render
assert close(highest(old.objects),13.2)
assert close(highest(bldg.objects),13.2)
assert close(highest(o for o in bldg.objects if not o.name.startswith('Roof access')),11.5)
assert close(bpy.data.objects['people'].dimensions.z,1.7)
assert bpy.data.objects['scale'].data.type=='ORTHO'
assert {'lane','front','garden','overview'} <= set(bpy.data.objects.keys())
assert {'Louvres','Rainwater','Screen','Windows'} <= {o.name.split(' · ')[0] for o in bldg.objects}
assert bpy.context.scene.camera.name in ('lane','front')
for coll in (old,bldg):
    for obj in coll.objects:
        assert not obj.data.validate(),obj.name
print('Verified baseline, roof edge, rooftop enclosure, scale figures and cameras.')
