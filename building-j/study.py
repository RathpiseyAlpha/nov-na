"""Build and render J, with the current NovNa daylight geometry as the control."""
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

OUT = ROOT/'design/reference/itc-ground/J'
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
scene.cycles.samples = 14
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
after = collection('02   Building J')
site = collection('03   Illustrative plaza')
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


origin = Vector((-87.75,72.5,0))
batches = {}
group = after
paint('enamel','#ebeff1',.42,.15)
paint('wall','#c8ccd0')
paint('blue','#519bc9',.48,.18)
paint('rib','#76b4d9',.44,.24)
paint('solar','#233854',.25,.38)
paint('shadow','#19202d')
paint('paving','#ccc9c1')
def box(material,x,y,z,w,d,h,part='Fabric'):
    assert min(w,d,h)>0
    vs,fs = batches.setdefault((group,part,material),([],[]))
    n = len(vs)
    vs.extend((x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in
              [(-1,-1),(1,-1),(1,1),(-1,1)])
    fs.extend(tuple(n+i for i in face) for face in
              ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))



# The two north and south blocks retain the app's map centre.
box('wall',0,.44,14.56,51.5,11.76,29.12)
box('wall',-8.5,11.75,14.56,34.5,11.5,29.12)
box('wall',-22.25,-5.91,14.56,7,.98,29.12)

box('wall',-.5,-6,28.18,34.5,2.01,1.9)
box('shadow',-.5,-6.99,29.77,34.6,.55,1.25)
for j in range(41):
    box('enamel',-17.75+j*.8625,-7.32,29.77,.105,.16,1.3)
box('enamel',-.5,-7.28,29.16,34.65,.24,.17)

def vent(x,y,z,w,h,side=False):
    def plate(m,depth,dz,a,b,t):
        box(m,x+depth*(1 if x>0 else -1) if side else x,y if side else y-depth,z+dz,
            t if side else a,a if side else t,b,'Vents')
    plate('enamel',.06,0,w,h,.13)
    plate('stone',.135,0,w-.17,h-.18,.04)
    for j in range(int((h-.2)/.107)):
        plate('enamel',.16,-h/2+.16+j*.107,w-.18,.073,.05)

for i in range(1,7):
    z=2.7+i*3.8
    for x in [-24.35,-22.5,23.25]:
        vent(x,-6.4,z,1.65,3.68)
    for x in [-20.95,-19.86]:
        vent(x,-6.4,z+.32,.92,.8)
    for y in [-4.85,-3.05]:
        vent(-25.75,y,z,1.65,3.66,True)
        vent(25.75,y+2,z,1.65,3.66,True)
    for end in [-1]:
        box('glass',end*25.77,2,z-.3,.08,3.2,1.9)
        for k in range(5):
            box('enamel',end*25.84,.4+k*.8,z-.3,.12,.072,2.04)
        for dz in [-1,.52,1]:
            box('enamel',end*25.84,2,z-.3+dz,.12,3.3,.09)
    # Repeated windows on the exposed west end of the short wing.
    box('sky glass',-25.81,13.65,z-.22,.14,3.9,2.18)
    for k in range(5):
        box('enamel',-25.92,11.7+k*.975,z-.22,.18,.09,2.28)
    for dz in [-1.1,.51,1.1]:
        box('enamel',-25.92,13.65,z-.22+dz,.2,4,.12)

box('wall',-26.8,8.9,14.12,2.22,3.86,28.24)
box('blue',-26.8,8.9,28.29,2.4,4,.12)
for i in range(7):
    vent(-27.91,8.9,2.53+i*3.8,2.85,2.68,True)

bay=34/8
# The two lane photographs show different entrances at the ends of the window run.
paint('gate','#f1f2ee',.42,.1)
paint('plaque','#134781')
paint('tile','#5d5b57')
paint('louvre','#364044')
def entry(m,x,y,z,w,d,h):
    box(m,x,y,z,w,d,h,'Entrance')

def ground_bay(j,x):
    entry('wall',x,-5.97,1.85,4.22,1.1,3.7)
    entry('tile',x,-6.55,.12,4.22,.08,.24)
    for k in range(4):
        u=x+(k-1.5)*.94
        entry('glass',u,-6.55,1.58,.93,.12,1.79)
        entry('shaded glass',u,-6.55,2.94,.93,.12,.77)
        for i in range(7):
            entry('sill',u,-6.63,.88+i*.225,.91,.042,.026)
    for k in range(5):
        entry('gate',x+(k-2)*.94,-6.65,2,.084,.16,2.77)
    for z in (.64,2.49,3.36):
        entry('gate',x,-6.66,z,3.87,.2,.115)
    entry('concrete',x,-6.71,.56,3.95,.33,.1)

# Recess the east opening into the end core, with a shaded inner gate.
entry('wall',21.75,-5.91,16.26,8,.98,25.72)
for x,w in [(17.57,2.14),(23.13,5.24),(-17.94,.88)]:
    entry('wall',x,-5.92,1.7,w,1,3.4)
    entry('tile',x,-6.46,.12,w,.12,.24)
entry('shadow',19.575,-5.48,1.71,1.87,.09,3.42)
for side in (-1,1):
    entry('aluminium',19.575+side*.9,-5.99,1.67,.08,1.08,3.34)
    entry('louvre',19.575+side*.446,-5.57,1.5,.86,.09,2.98)
    entry('sill',19.575+side*.09,-5.66,1.13,.032,.06,.38)
# West paired white doors with dark louvred upper panels.
for side in (-1,1):
    x=-20.25+side*.485
    entry('gate',x,-6.48,1.15,.95,.13,2.3)
    entry('shadow',x,-6.56,1.65,.72,.04,.98)
    for i in range(8):
        entry('sill',x,-6.59,1.21+.127*i,.72,.055,.035)
    entry('aluminium',-20.25+side*.12,-6.6,1,.045,.065,.18)
for x,w,z in [(-20.25,3.02,2.82),(23.23,2.06,2.18),(-21.61,.31,1.93)]:
    entry('gate',x,-6.5,z,w+.12,.16,w*.29+.12)
    entry('plaque',x,-6.6,z,w,.065,w*.29)
entry('concrete',0,-7.3,3.64,51.48,2.6,.26)
entry('enamel',0,-8.6,3.72,51.48,.16,.43)
for k in range(13):
    entry('concrete',-25.54+k*bay,-7.46,3.42,.23,2.24,.25)
for k in range(258):
    entry('gate',-25.7+k*.2,-8.7,3.72,.036,.05,.43)


for j in range(9):
    x=-17.5+j*bay
    box('wall',x,-6.23,15.5,.4,1.75,23.72,'Piers')
    box('enamel',x-.17,-7.11,15.5,.054,.045,23.72)
for j in range(8):
    x=-17.5+(j+.5)*bay
    ground_bay(j,x)
    for i in range(1,7):
        z=2.75+i*3.8
        box('recess',x,-5.6,z-.8,bay-.4,.4,3.8)
        for k in range(4):
            u=x+(k-1.5)*.96
            tint=['glass','sky glass','shaded glass'][(i*11+j*3+k*4+j*i)%3]
            box(tint,u,-6.28,z,.94,.08,1.64,'Windows')
            if k==3:
                box('wall',u,-6.35,z-.35,.95,.12,.94)
            box('enamel',u-.47,-6.39,z,.065,.13,1.64,'Windows')
        for dz in (-.8,.8):
            box('enamel',x,-6.53,z+dz,3.88,.96,.096,'Windows')
        box('sill',x,-6.68,z-1.9,3.85,.16,2.1,'Screens')
        for k in range(10):
            box('enamel',x,-6.91,z-2.88+k*.217,3.86,.44,.115,'Screens')
        if i==6:
            for k in range(5):
                box('enamel',x,-7.02,z+.92+k*.183,3.86,.44,.115,'Screens')
# Dark upper openings under the two barrel vaults.
def canopy(cx,cy,width,radius,rise):
    z0=30.5
    box('shadow',cx,cy,29.8,width-1,radius*2-1.5,1.42)
    for sign in (-1,1):
        y=cy+sign*(radius-.7)
        for i in range(round(width/.86)):
            box('enamel',cx-width/2+.5+i*.86,y,29.8,.095,.19,1.45)
        box('enamel',cx,y,29.19,width-.9,.3,.2)
        for j in range(14):
            box('enamel',cx+sign*(width/2-.47),cy+(j-6.5)*(2*radius-1.5)/14,29.8,.14,.1,1.4)
    def arc(x,w,lo,hi,m,start=-1,end=1,steps=36):
        vs,fs=batches.setdefault((after,'Vault',m),([],[]))
        n=len(vs)
        for i in range(steps+1):
            t=start+(end-start)*i/steps
            z=z0+rise*(1-t*t)
            for a,b in [(-1,lo),(1,lo),(1,hi),(-1,hi)]:
                vs.append((x+a*w/2,cy+t*radius,z+b))
            if i:
                a=n+4*(i-1)
                for k in range(4):
                    l=(k+1)%4
                    fs.append((a+k,a+4+k,a+4+l,a+l))
        a=n+steps*4
        fs.extend([(n,n+1,n+2,n+3),(a+3,a+2,a+1,a)])
    arc(cx,width,-.18,0,'blue')
    arc(cx,width-.04,-.32,-.18,'enamel')
    for i in range(int(width/.36)):
        arc(cx-width/2+.2+i*.36,.035,0,.039,'rib')
    for sign in (-1,1):
        arc(cx+sign*(width/2-.08),.18,-.47,.042,'enamel')
        arc(cx+sign*(width/2-.13),.12,-.96,-.78,'enamel')
        for k in range(17):
            t=(k-8)/8
            box('enamel',cx+sign*(width/2-.15),cy+t*radius,z0+rise*(1-t*t)-.61,.12,.09,.63)
    if cx==0:
        arc(-.5,34.7,-.21,.035,'blue',-1.13,-.98,4)
        for i in range(7):
            arc(-24.6+i*.91,.88,.07,.14,'solar',-.63,-.32,6)

canopy(0,0,53,7.05,2.5)
canopy(-8.5,12.48,35.9,5.42,1.92)
group=site
box('gravel',0,0,-.135,1800,1800,.2)
for i in range(-27,28):
    for j in range(9):
        box('paving',i*2,-7-j*2,-.06,1.981,1.981,.12,'Plaza')
for sign in (-1,1):
    box('concrete',sign*20,-11,.16,21,2,.32,'Benches')
    box('green',sign*20,-11,.4,20.6,1.64,.31)
for (coll,category,material),(vs,fs) in batches.items():
    obj=mesh(coll,category+' · '+material,vs,fs,material)
    obj.location=origin

    if category in ('Fabric','Piers','Benches','Entrance','Roof access'):
        bevel=obj.modifiers.new('Edge highlights','BEVEL')
        bevel.width=.014
        bevel.segments=2
        bevel.harden_normals=True

# A standing student and a second walker stay in identical positions.
def point(x,y,z):
    return Vector((x,y,z))+origin


people.PEOPLE=[(*point(x,y,0)[:2],angle,shirt,bag)
               for x,y,angle,shirt,bag in
               [(18.1,-7.9,.42,'#d17a34','#262e41'),(-16.9,-8.05,2.9,'#ecf0f3','#89374b')]]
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
sun.rotation_euler=Vector((.69,-.58,.91)).to_track_quat('Z','Y').to_euler()
light.energy=3.6
light.angle=.12
light.color=(1,.92,.81)
scene.view_settings.exposure=-.4

views={
    'west':((-24,-9.7,1.63),(-17.8,-6.65,1.85),22,1350,900),
    'front':((38,-94,55),(0,1,16),50,1600,1150),
    'scale':((26,-16,1.63),(16,-6,4.2),28,1350,900),
}
cameras={}
for name,(eye,aim,lens,w,h) in views.items():
    camera=bpy.data.objects.new(name,bpy.data.cameras.new(name))
    scene.collection.objects.link(camera)
    camera.location=point(*eye)
    camera.rotation_euler=(point(*aim)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=lens
    camera.data.clip_end=1500
    cameras[name]=camera
for title,coll,hidden in [('after',after,before),('before',before,after)]:
    if '--after-only' in sys.argv and title=='before':
        continue
    coll.hide_render=coll.hide_viewport=False
    hidden.hide_render=hidden.hide_viewport=True
    for name,camera in cameras.items():
        if title=='before' and name=='front' and '--reuse-front' in sys.argv:
            continue
        scene.camera=camera
        scene.render.resolution_x,scene.render.resolution_y=views[name][-2:]
        folder=OUT
        scene.render.filepath=str(folder/f'{title}-{name}.png')
        if title=='after' and name=='front':
            scene['J roof edge estimate (m)']=30.5
            scene['Figure height (m)']=1.70
            for area in bpy.context.screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.region_3d.view_perspective='CAMERA'
                    area.spaces.active.shading.color_type='MATERIAL'
            scene.render.filepath='//renders/'
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'building-j/building-j.blend'),compress=True)
            scene.render.filepath=str(folder/f'{title}-{name}.png')
        if '--build-only' not in sys.argv:
            bpy.ops.render.render(write_still=True)
