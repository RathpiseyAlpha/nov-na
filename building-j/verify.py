"""Check the editable scene before exporting it to NovNa."""
import bpy

before, after = [next(c for c in bpy.data.collections if c.name.startswith(tag))
                 for tag in ('01', '02')]
assert before.hide_render and not after.hide_render
assert abs(bpy.data.objects['people'].dimensions.z - 1.7) < .001
assert {'front', 'scale', 'west'} <= set(bpy.data.objects.keys())
assert {'Entrance', 'Vault', 'Windows', 'Screens'} <= {o.name.split(' · ')[0] for o in after.objects}
assert bpy.context.scene['J roof edge estimate (m)'] == 30.5
crest = max((o.matrix_world @ v.co).z for o in after.objects for v in o.data.vertices)
assert 33 <= crest < 33.1
for obj in after.objects:
    assert not obj.data.validate(), obj.name
print('Verified J entrance, vaults, scale figures and cameras. Crest in metres', crest)
