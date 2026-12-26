"""Run on the saved scene in Blender."""
import bpy
s=bpy.context.scene
assert s.camera.name=='street'
assert len([c for c in s.objects if c.type=='CAMERA'])==6
people = bpy.data.objects['people']
heights = [v.co.z for v in people.data.vertices if v.co.y < -68]
assert abs(max(heights)-min(heights)-1.70)<.001
assert abs(min(heights)-1.01)<.001
assert abs(s['Street rise (m)']-.9)<.001
sign = bpy.data.objects['Monument · white']
assert abs((min(v.co.x for v in sign.data.vertices)+max(v.co.x for v in sign.data.vertices))/2-4.91)<.001
assert bpy.data.objects['Landing · white'].dimensions.z>.7
assert all(bpy.data.images[name].packed_file for name in ('base.png','logo.png'))
before,after=[next(c for c in bpy.data.collections if c.name.startswith(key)) for key in ('01','02')]
assert before.hide_render and not after.hide_render
for prefix in ('Rain trees','Palms','Threshold','Monument · white','Fascia · wine'):
    objs=[o for o in after.objects if o.name.startswith(prefix)]
    top=max((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)
    print(prefix,round(top,3))
    if prefix=='Monument · white':assert abs(top-s['Street rise (m)']-5.76)<.01
print('Paired scene, packed images, six cameras, monument and 1.70 m figures verified.')
