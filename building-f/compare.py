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
sys.path[:0] = [str(HERE), str(HERE.parent / 'buildings')]
from people import add_people
import lookdev

add_people()
out, *args = sys.argv[sys.argv.index('--') + 1:]
out = Path(out).resolve()
out.mkdir(exist_ok=True, parents=True)
samples = int(args[0]) if args else 96
views = args[1:] or ['courtyard', 'front', 'wing', 'overview', 'dusk', 'scale']
sc = bpy.context.scene
lookdev.configure_cycles(sc, samples=samples, adaptive=True, threshold=0.010,
                         max_bounces=8, diffuse_bounces=4, glossy_bounces=4,
                         transmission_bounces=6, clamp_indirect=6.0, denoise=True)
lookdev.set_agx(sc, look='AgX - Medium High Contrast', exposure=-0.32)
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'

# Keep proxy neighbours and trees in reflections/shadows for close architectural views;
# show landscaped foliage in overview instead of phantom trunk shadows on an empty plane.
for obj in bpy.data.collections['Around'].objects:
    if obj.name != 'ground-city':
        obj.visible_camera = False
    if obj.name in ('ground-patch', 'ground-campus', 'vehicles'):
        obj.hide_render = True
ground = bpy.data.objects['ground-city']
ground.location.z = .50

# Upgrade all materials in memory (micro-bevels, PBR weathering, real glass, dusk room depth, courtyard pavers)
lookdev.polish_building_f_scene(storey_height=4.4)

sun_dir_day = Vector((-.55, .34, .88)).normalized()
sky, bg = lookdev.setup_nishita_sky(sc.world, sun_dir_day, elevation_deg=42, air=1.25, dust=2.1, ozone=1.2, strength=0.30)
sun = bpy.data.objects['sun']
sun.rotation_euler = sun_dir_day.to_track_quat('Z', 'Y').to_euler()
sun.data.angle = math.radians(1.8)
bloom = lookdev.setup_bloom_compositor(sc, strength=0.0)
cam = bpy.data.objects.new('Inspection', bpy.data.cameras.new('Inspection'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 2500
cam.data.sensor_fit = 'HORIZONTAL'
cam.data.sensor_width = 36
cameras = {n:(q,w,h) for n,q,w,h in json.loads((HERE.parent/'references/ground-cameras.json').read_text())}
cameras.update({
    'elevation': ([99,36.2,12.6,0,0,1120,1120,560],2240,1120),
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
    for name in ('hall G', 'building B', 'building I', 'canteen'):
        if name in bpy.data.objects:
            bpy.data.objects[name].visible_shadow = view != 'overview'
    if 'trees' in bpy.data.objects:
        # In overview, show the landscaped trees cleanly instead of leaving orphaned trunk shadows
        bpy.data.objects['trees'].visible_camera = view == 'overview'
        bpy.data.objects['trees'].visible_shadow = True
    night = view == 'dusk'
    bpy.data.collections['Evening lamps'].hide_render = not night
    lookdev.set_glass_emission(bpy.data.materials['glass-lit'], 2.4 if night else 0.0)
    sun.data.energy = .08 if night else 3.35
    sun.data.angle = math.radians(5.0 if night else 1.8)
    sun.data.color = (.46, .66, 1.0) if night else (1.0, .92, .81)
    sky.sun_elevation = math.radians(2.2 if night else 42)
    sky.dust_density = 1.6 if night else 2.1
    bg.inputs[1].default_value = .042 if night else .30
    sc.view_settings.exposure = 1.45 if night else -.32
    bloom.mute = not night
    lookdev.set_input(bloom, 'Strength', 0.12 if night else 0.0)
    lookdev.set_input(bloom, 'Threshold', 1.25)
    lookdev.set_input(bloom, 'Size', 0.65)
    sc.render.filepath = str(out / (view + '-cycles.png'))
    bpy.ops.render.render(write_still=True)
