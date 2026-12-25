"""Render the same inspection photographs from any saved Building F scene.
blender -b building-f.blend -P compare.py -- output_directory [samples] [view ...]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from people import add_people
add_people()
out, *args = sys.argv[sys.argv.index('--') + 1:]
out = Path(out).resolve()
out.mkdir(exist_ok=True, parents=True)
samples = int(args[0]) if args else 64
views = args[1:] or ['courtyard', 'front', 'wing', 'overview', 'dusk', 'scale']
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    if any(d.use for d in prefs.devices):
        sc.cycles.device = 'GPU'
except TypeError:
    sc.cycles.device = 'CPU'
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 5
sc.cycles.diffuse_bounces = 4
sc.cycles.sample_clamp_indirect = 5
sc.cycles.adaptive_threshold = .012
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
# Keep proxy trees, neighbouring blocks and parking in reflections and shadows.
# Use a uniform concrete apron so the ground colour guide never covers a tread.
for obj in bpy.data.collections['Around'].objects:
    if obj.name != 'ground-city':
        obj.visible_camera = False
    if obj.name in ('ground-patch', 'ground-campus', 'vehicles'):
        obj.hide_render = True
ground = bpy.data.objects['ground-city']
ground.location.z = .50
mat = ground.data.materials[0].node_tree
tex = mat.nodes.new('ShaderNodeTexNoise')
tex.inputs['Scale'].default_value = .67
mat.links.new(mat.nodes.new('ShaderNodeTexCoord').outputs['Object'], tex.inputs['Vector'])
ramp = mat.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (.24, .22, .19, 1)
ramp.color_ramp.elements[1].color = (.49, .46, .42, 1)
mat.links.new(tex.outputs['Fac'], ramp.inputs[0])
mat.links.new(ramp.outputs[0], mat.nodes['Principled BSDF'].inputs['Base Color'])
world = sc.world.node_tree
sky = world.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'NISHITA'
sky.sun_disc = False
sky.sun_elevation = math.radians(42)
sky.sun_rotation = 2.45
sky.air_density = 1.25
sky.dust_density = 2.3
bg = world.nodes['Background']
world.links.new(sky.outputs[0], bg.inputs[0])
sun = bpy.data.objects['sun']
sun.rotation_euler = Vector((-.55, .34, .88)).to_track_quat('Z','Y').to_euler()
sun.data.angle = math.radians(8)
cam = bpy.data.objects.new('Inspection', bpy.data.cameras.new('Inspection'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 2500
cam.data.sensor_fit = 'HORIZONTAL'
cam.data.sensor_width = 36
cameras = {n:(q,w,h) for n,q,w,h in json.loads((HERE.parent/'references/ground-cameras.json').read_text())}
cameras.update({
    'elevation': ([99,36.2,11.7,0,0,1120,1120,520],2240,1040),
    'detail': ([99,36.2,2.23,0,0,900,900,390],1800,780),
    'scale': ([119.5, 34.4, 1.6, .25, .047, 1530,800,515],1600,1000),
    'front': ([103.8,36.2,1.6,0,.194,1170,800,595],1600,1000),
    'overview': ([71, -26, 42, .731, -.397, 1250, 800, 540],1600,1000),
    'dusk': ([108.5,49,1.65,-.42,.16,903,800,595],1600,1000),
})
for view in views:
    q,w,h = cameras[view]
    x,y,z,yaw,pitch,f,cx,cy = q
    d = Vector((math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)))
    right = Vector((math.sin(yaw),-math.cos(yaw),0))
    up = right.cross(d)
    cam.matrix_world = Matrix((right,up,-d)).transposed().to_4x4()
    cam.location = x,y,z
    # Orthographic inspections remove perspective from the height comparison.
    cam.data.type = 'ORTHO' if view in ('elevation','detail') else 'PERSP'
    cam.data.ortho_scale = 56 if view == 'elevation' else 12
    cam.data.lens = 36*f/w
    cam.data.shift_x, cam.data.shift_y = .5-cx/w, (cy-h/2)/w
    sc.render.resolution_x, sc.render.resolution_y = w,h
    for name in ('hall G','building B','building I','canteen'):
        if name in bpy.data.objects:
            bpy.data.objects[name].visible_shadow = view != 'overview'
    night = view == 'dusk'
    bpy.data.collections['Evening lamps'].hide_render = not night
    bpy.data.materials['glass-lit'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.6 if night else 0
    sun.data.energy = .06 if night else 3.2
    sun.data.color = (.50,.65,1) if night else (1,.91,.79)
    sky.sun_elevation = math.radians(3 if night else 42)
    bg.inputs[1].default_value = .045 if night else .28
    sc.view_settings.exposure = 1.5 if night else -.33
    sc.render.filepath = str(out / (view+'-cycles.png'))
    bpy.ops.render.render(write_still=True)
