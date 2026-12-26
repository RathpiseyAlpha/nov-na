"""Build and render B, with the current NovNa daylight geometry as the control."""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'building-f'))
import people
from kit import lin

OUT = ROOT/'design/reference/itc-ground/B'
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    if any(d.use for d in prefs.devices):
        scene.cycles.device = 'GPU'
except TypeError:
    pass
scene.cycles.samples = 22
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.cycles.sample_clamp_indirect = 4
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


before = collection('01   NovNa baseline')
after = collection('02   Building B')
site = collection('03   Lane context')
materials = {}


def paint(name, color, rough=.7, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*lin(color), 1.)
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    materials[name] = mat
    return mat


for name, color in dict(stucco='#e2dfd6', concrete='#f6f4ed', stone='#c9c6bb',
                        recess='#545154', sill='#9c9993', charcoal='#343337',
                        gravel='#898781', lawn='#6e894b', path='#c5bfb4',
                        unit='#d6d6ce', sign='#f8f4e9', trim='#833d30',
                        dark='#364644', green='#47613b', drain='#60777a').items():
    paint(name, color)
paint('aluminium','#534f4c',.34,.58)
paint('glass','#304349',.2,.48)
paint('sky glass','#546b72',.22,.45)
paint('shaded glass','#202b30',.28,.42)
paint('roof','#b9b5ab')


def mesh(group, name, verts, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(materials[material])
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


# Preserve NovNa's triangles, vertex colours and absolute scale.
for part in json.loads((OUT/'baseline.json').read_text()):
    for label, arrays in zip(('solid','glass'),part):
        p = arrays['p']
        vertices = [(x,-z,y) for x,y,z in zip(p[::3],p[1::3],p[2::3])]
        faces = [(i,i+1,i+2) for i in range(0,len(vertices),3)]
        key = 'Original '+label
        mat = paint(key,'#ffffff',.25 if label=='glass' else .7)
        obj = mesh(before,key,vertices,faces,key)
        cols = obj.data.color_attributes.new('Col','FLOAT_COLOR','POINT')
        cols.data.foreach_set('color',[v for i in range(0,len(p),3) for v in (*arrays['c'][i:i+3],1)])
        attr = mat.node_tree.nodes.new('ShaderNodeAttribute')
        attr.attribute_name = 'Col'
        mat.node_tree.links.new(attr.outputs['Color'],mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])

# Local long axis follows the mapped 122 m block. Positive y faces Building I.
origin = Vector((6.85,50.5,0))
rot = Matrix.Rotation(math.atan2(.9,122),3,'Z')
batches = {}
group = after


def box(material,x,y,z,w,d,h,part='Fabric'):
    assert min(w,d,h)>0
    vs,fs = batches.setdefault((group,part,material),([],[]))
    n = len(vs)
    vs.extend((x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in
              [(-1,-1),(1,-1),(1,1),(-1,1)])
    fs.extend(tuple(n+i for i in face) for face in
              ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))


# The far roof edge is estimated from the lane photo. Individual datums are inferred.
levels = (0,3.9,7.7,11.5)
bay = 122/30
box('stone',0,0,.105,122,13.05,.21)
box('roof',0,0,11.32,122,14.45,.28)



def courtyard():
    """South elevation based on the courtyard view identified by the project owner."""
    # Work in the local frame, looking north towards Building B.
    def front(m,x,y,z,w,d,h,part='Courtyard'):
        box(m,x,-y,z,w,d,h,part)

    front('stucco',0,5.49,5.66,122,.26,11.2)
    front('concrete',0,6.43,11.37,122,1.95,.26)
    front('concrete',0,6.43,3.8,122,1.85,.24)
    front('stone',0,6.22,.18,122,.6,.36)
    # The visible portion spans about two screen modules per ground bay.
    for j in range(30):
        x=(j-14.5)*bay
        door=j in (4,14,24)
        low=.1 if door else .78
        front('glass',x,5.9,(low+2.55)/2,bay-.24,.14,2.55-low)
        if not door:
            front('stucco',x,6.02,.43,bay-.24,.4,.7)
        for k in range(21):
            front('aluminium',x+(k-10)*(bay-.27)/20,6.08,(low+2.55)/2,.03,.09,2.55-low)
        if door:
            for u in (-.97,0,.97):
                front('unit',x+u,6.17,1.28,.075,.12,2.55)
            front('concrete',x,6.53,.06,2.4,1.05,.12)
        front('recess',x,5.76,3.13,bay,.12,1.04)
        for k in range(6):
            front('stucco',x,6.06,2.61+k*.205,bay,.29,.066)
        for k in range(20):
            front('stucco',x+(k-9.5)*bay/20,6.06,3.12,.057,.29,1.04)
        front('concrete',x-bay/2,6.13,1.84,.29,.69,3.68)
        front('concrete',x,6.13,2.56,bay,.5,.13)
    start,end=3.92,11.24
    pitch=(end-start)/6
    w=bay/2
    for row in range(6):
        z=start+(row+.5)*pitch
        front('concrete',0,7.08,z-pitch/2,122,.58,.11,'Screen')
        front('shaded glass',0,6.1,z,122,.10,pitch,'Screen')
        offset=.5*(row%2)
        for k in range(-1,60):
            a=max(-61,-61+(k+offset)*w)
            b=min(61,-61+(k+1+offset)*w)
            if b<=a:
                continue
            x=(a+b)/2
            front('concrete',a,7.09,z,.107,.54,pitch,'Screen')
            if row in (1,4) and k%3==(1 if row==1 else 0):
                front('sky glass',x,6.84,z,b-a,.08,pitch-.15,'Reveal')
                for v in (-1,1):
                    front('concrete',x,7.13,z+v*(pitch/2-.1),b-a,.56,.11,'Reveal')
            else:
                for i in range(5):
                    front('stone',x,7.02,z+(i-2)*.205,b-a,.42,.084,'Louvres')
    front('concrete',61,7.09,7.58,.1,.54,7.32,'Screen')
    for j in (-1,1):
        front('concrete',j*60.95,3.22,5.63,.24,6.45,11.25)


for side in (-1,1):
    if side==-1:
        courtyard()
        continue
    def face(m,x,y,z,w,d,h,part='Fabric'):
        box(m,x,side*y,z,w,d,h,part)

    face('concrete',0,7.19,11.36,122,.14,.28)
    face('charcoal',0,7.13,11.19,122,.05,.04)
    for floor,(lo,hi) in enumerate(zip(levels,levels[1:])):
        face('stucco',0,5.72,(lo+hi)/2,121.92,.30,hi-lo)
        face('concrete',0,6.25,hi-.19,122,1.28,.32)
        face('concrete',0,6.86,hi-.08,122,.15,.16)
        face('sill',0,6.27,hi-.37,122,.28,.08)
        face('stone',0,6.02,lo+.15,122,.34,.29)
        for j in range(30):
            x = (j-14.5)*bay
            door = floor==0 and j in (3,9,15,21,27)
            bottom = lo+(.17 if door else .89)
            top = lo+2.72
            width = bay-.48
            center = (bottom+top)/2
            if not door:
                face('stucco',x,6.03,lo+.53,width+.25,.31,.71)
            face('stucco',x,6.03,lo+3.11,width+.23,.31,.79)
            face('recess',x,5.95,center,width+.19,.12,top-bottom+.12,'Windows')
            for k in range(4):
                u=x+width*(k-1.5)/4
                mat=('glass','sky glass','glass','shaded glass')[(j*7+floor*3+k//2)%4]
                face(mat,u,6.04,center,width/4-.03,.04,top-bottom,'Windows')
            for k in range(5):
                face('aluminium',x+width*(k/4-.5),6.10,center,.066,.124,top-bottom+.09,'Frames')
            for z in (bottom,top-.4,top):
                face('aluminium',x,6.10,z,width+.09,.125,.065,'Frames')
            if door:
                for off in (-.11,.11):
                    face('unit',x+off,6.19,1.27,.035,.045,.48,'Frames')
                face('sign',x,6.22,3.09,2.84,.1,.58,'Entrance')
                face('trim',x,6.278,2.84,2.84,.02,.045,'Entrance')
                face('concrete',x,6.6,.08,3.97,1.11,.16,'Entrance')
            else:
                face('concrete',x,6.2,bottom-.08,width+.18,.58,.115,'Frames')
                for k in range(5):
                    face('concrete',x,6.23,lo+2.84+k*.135,width-.10,.17,.064,'Vents')
                if floor==0 and j%3==1:
                    face('unit',x+.74,6.45,.54,1.08,.49,.68,'AC')
                    for k in range(10):
                        face('sill',x+.6,6.70,.31+.05*k,.59,.025,.022,'AC')
                    face('recess',x+1.1,6.71,.52,.14,.02,.11,'AC')
        for j in range(31):
            x = (j-15)*bay
            face('concrete',x,6.18,(lo+hi-.32)/2,.31,.65,hi-lo-.32,'Piers')
            if j%5==2:
                face('drain',x,6.96,(lo+hi)/2,.094,.093,hi-lo,'Rainwater')
                for z in (lo+.38,hi-.64):
                    face('aluminium',x,6.79,z,.13,.44,.052,'Rainwater')
    for j in (-1,1):
        face('concrete',j*60.95,3.22,5.63,.24,6.45,11.25)
# Keep the baseline stair headhouse position pending an unobstructed view.
box('stucco',-2.86,-1.98,12.26,9,8,1.52,'Roof access')
box('concrete',-2.86,-1.98,13.11,9.26,8.26,.18,'Roof access')
for j in range(6):
    box('sill',-2.86,2.06,11.98+j*.12,4.5,.09,.053,'Roof access')
group = site
box('path',0,0,-.12,800,800,.23)
box('gravel',0,11,-.03,145,8,.06)
box('stone',0,7.3,.024,123,1.6,.049)
box('stone',0,12.96,.04,112,1.64,.08)
box('lawn',0,12.96,.08,111.78,1.43,.05)
for x in range(-60,62,3):
    box('sill',x,7.3,.05,.014,1.6,.003)
for x in (-44,-24,-10,12,34,46):
    box('stone',x,8.46,.47,1.96,.53,.10,'Benches')
    box('concrete',x,8.21,.74,1.96,.09,.33,'Benches')
    for dx in (-.68,.68):
        box('concrete',x+dx,8.46,.22,.15,.55,.44,'Benches')
        box('stone',x+dx,8.23,.6,.09,.08,.6,'Benches')

# Paving modules and clipped garden beds visible along the lane.
tiles=materials['gravel'].node_tree
brick=tiles.nodes.new('ShaderNodeTexBrick')
brick.inputs['Scale'].default_value=1.0
brick.inputs['Color1'].default_value=(*lin('#9f9e97'),1)
brick.inputs['Color2'].default_value=(*lin('#868989'),1)
brick.inputs['Mortar'].default_value=(*lin('#676764'),1)
brick.inputs['Mortar Size'].default_value=.004
brick.inputs['Brick Width'].default_value=.27
brick.inputs['Row Height'].default_value=.16
tiles.links.new(tiles.nodes.new('ShaderNodeTexCoord').outputs['Object'],brick.inputs['Vector'])
tiles.links.new(brick.outputs['Color'],tiles.nodes['Principled BSDF'].inputs['Base Color'])
bump=tiles.nodes.new('ShaderNodeBump')
bump.inputs['Distance'].default_value=.004
tiles.links.new(brick.outputs['Fac'],bump.inputs['Height'])
tiles.links.new(bump.outputs['Normal'],tiles.nodes['Principled BSDF'].inputs['Normal'])

import random
rand=random.Random(72)
for i,c in enumerate(('#364d2b','#526836','#688044','#405b32')):
    paint('Leaf'+str(i),c)
for j in range(-15,16):
    x=3.5*j
    if -23<x<-5 or abs(x)<6:
        continue
    height=1.08 if j%3==0 else .46
    for k in range(65):
        angle=rand.uniform(0,2*math.pi)
        z=rand.random()
        radius=(.43 if height<1 else .32)*(1-z**1.6)**.5
        center=Vector((x+math.cos(angle)*radius,12.95+math.sin(angle)*radius,.12+height*z))
        key='Leaf'+str(rand.randrange(4))
        vs,fs=batches.setdefault((site,'Topiary',key),([],[]))
        n=len(vs)
        vs.extend([center+Vector(v)*rand.uniform(.11,.24) for v in
                   [(0,0,1),(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,-1)]])
        for a in range(4):
            u,v=n+a+1,n+(a+1)%4+1
            fs.extend([(n,u,v),(n+5,v,u)])
# Add subtle finish variation to long concrete bands.
for key in ('stucco','concrete','path','stone'):
    t=materials[key].node_tree
    noise=t.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=1.25
    noise.inputs['Detail'].default_value=5.
    t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
    ramp=t.nodes.new('ShaderNodeValToRGB')
    for end,factor in zip(ramp.color_ramp.elements,(.69,1.08)):
        end.color=(*[c*factor for c in materials[key].diffuse_color[:3]],1)
    t.links.new(noise.outputs['Fac'],ramp.inputs[0])
    t.links.new(ramp.outputs['Color'],t.nodes['Principled BSDF'].inputs['Base Color'])

for j in (-1,1):
    box('lawn',-2.03+j*30.4,-15.8,.002,58.0,14.7,.04)
    box('trim',-2.03+j*1.35,-15.8,.02,.12,14.7,.05)
    box('stone',-2.03+j*1.44,-15.8,.058,.1,14.7,.117)
box('gravel',-2.03,-15.8,.002,2.58,14.7,.018)
for j in range(42):
    box('sill',-2.03,-8.5-j*.35,.013,2.58,.01,.008)

for (coll,category,material),(vs,fs) in batches.items():
    obj=mesh(coll,category+' · '+material,vs,fs,material)
    obj.location=origin
    obj.rotation_euler.z=math.atan2(.9,122)
    if category in ('Fabric','Piers','Benches','Entrance','Roof access'):
        bevel=obj.modifiers.new('Edge highlights','BEVEL')
        bevel.width=.014
        bevel.segments=2
        bevel.harden_normals=True

# A standing student and a second walker stay in identical positions.
def point(x,y,z):
    return rot@Vector((x,y,z))+origin


people.PEOPLE=[(*point(x,y,0)[:2],angle,shirt,bag)
               for x,y,angle,shirt,bag in
               [(3.3,9.26,2.04,'#d17a34','#262e41'),(-5.5,-8.05,.32,'#ecf0f3','#89374b')]]
figures=people.add_people()

assert abs(figures.dimensions.z-1.7)<.001

scene.world=bpy.data.worlds.new('Daylight')
scene.world.use_nodes=True
tree=scene.world.node_tree
sky=tree.nodes.new('ShaderNodeTexSky')
sky.sky_type='NISHITA'
sky.sun_disc=False
sky.sun_elevation=.73
sky.sun_rotation=2.3
bg=tree.nodes['Background']
bg.inputs[1].default_value=.28
tree.links.new(sky.outputs[0],bg.inputs[0])
light=bpy.data.lights.new('Morning','SUN')
sun=bpy.data.objects.new('Morning',light)
scene.collection.objects.link(sun)
sun.rotation_euler=Vector((-.68,.48,.91)).to_track_quat('Z','Y').to_euler()
light.energy=3.6
light.angle=.12
light.color=(1,.92,.81)
scene.view_settings.exposure=-.4
views={
    'lane':((-19,16.5,1.62),(4,6.2,4.0),29,1600,900),
    'scale':((1,26,5.65),(1,6.3,5.65),35,1600,1000),
    'overview':((-62,99,30),(-8,0,3.9),29,1800,710)
}
views.update({
    'front':((-2.03,-29,1.62),(-2.03,-6,5.67),32,1500,960),
    'garden':((-29,-25,1.62),(0,-7,5.6),32,1540,820)
})
(OUT/'courtyard').mkdir(exist_ok=True)
cameras={}
for name,(eye,aim,lens,w,h) in views.items():
    camera=bpy.data.objects.new(name,bpy.data.cameras.new(name))
    scene.collection.objects.link(camera)
    camera.location=point(*eye)
    camera.rotation_euler=(point(*aim)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=lens
    camera.data.clip_end=1500
    if name=='scale':
        camera.data.type='ORTHO'
        camera.data.ortho_scale=21
    cameras[name]=camera

for title,coll,hidden in [('after',after,before),('before',before,after)]:
    if '--after-only' in sys.argv and title=='before':
        continue
    coll.hide_render=coll.hide_viewport=False
    hidden.hide_render=hidden.hide_viewport=True
    for name,camera in cameras.items():
        south = name in ('front','garden')
        sun.rotation_euler=Vector((-.74,-.54,.83) if south else (-.68,.48,.91)).to_track_quat('Z','Y').to_euler()
        site.hide_render = name=='scale'
        scene.camera=camera
        scene.render.resolution_x,scene.render.resolution_y=views[name][-2:]
        folder = OUT/'courtyard' if south else OUT
        scene.render.filepath=str(folder/f'{title}-{name}.png')
        if title=='after' and name=='front':
            scene['B roof edge estimate (m)']=11.5
            scene['Figure height (m)']=1.70
            for area in bpy.context.screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.region_3d.view_perspective='CAMERA'
                    area.spaces.active.shading.color_type='MATERIAL'
            scene.render.filepath='//renders/'
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'building-b/building-b.blend'),compress=True)
            scene.render.filepath=str(folder/f'{title}-{name}.png')
        if '--build-only' not in sys.argv:
            bpy.ops.render.render(write_still=True)
