"""Run on the saved scene in Blender."""
import bpy
s=bpy.context.scene
assert s.camera.name=='street'
assert len([c for c in s.objects if c.type=='CAMERA'])==6
assert abs(bpy.data.objects['people'].dimensions.z-1.70)<.001
assert all(bpy.data.images[name].packed_file for name in ('base.png','logo.png'))
before,after=[next(c for c in bpy.data.collections if c.name.startswith(key)) for key in ('01','02')]
assert before.hide_render and not after.hide_render
for prefix in ('Rain trees','Palms','Threshold','Monument · white','Fascia · wine'):
    objs=[o for o in after.objects if o.name.startswith(prefix)]
    top=max((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)
    print(prefix,round(top,3))
    if prefix=='Monument · white':assert abs(top-5.76)<.01
print('Paired scene, packed images, six cameras, monument and 1.70 m figures verified.')
