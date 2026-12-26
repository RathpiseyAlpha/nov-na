"""Build and render the main entrance, with the current NovNa daylight geometry as the control."""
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

OUT = ROOT/'design/reference/itc-ground/main'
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
after = collection('02   Main entrance')
site = collection('03   Shared street')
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



import random
from math import cos,sin,pi,sqrt
from collections import defaultdict
import numpy as np
rng=random.Random(281)
R=rng.uniform
V=Vector
def tint(name,colors):
    for k,c in colors.items():paint(k,'#'+c)
tint('',dict(white='efece3',blue='124794',deep='122d60',ochre='c49758',gold='ffca59',wine='952e20',hedge='71922b',darkleaf='29502d',grass='779745',tile='dfb971',curb='dcdad4',tarmac='696768',seam='514f50',chalk='e6ddb8',greenrail='255547',wood='685047',bark='625348',leaf='538235',shadow='2f3f34',fern='9eaf48',sun='f9c025',slat='b2afa1',tint='436172',silver='bfc7ca',light='eeeeec',tyre='282929',black='303438'))
def coloured(group,name,v,f,c,smooth=False):
    o=mesh(group,name,v,f,'white')
    m=paint(name,'#ffffff')
    o.data.materials[0]=m
    cols=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT')
    cols.data.foreach_set('color',np.column_stack((c,np.ones(len(c)))).astype('f').ravel())
    bs=m.node_tree.nodes['Principled BSDF']
    a=m.node_tree.nodes.new('ShaderNodeAttribute')
    a.attribute_name='Col'
    m.node_tree.links.new(a.outputs['Color'],bs.inputs['Base Color'])
    if smooth: o.data.polygons.foreach_set('use_smooth',[True]*len(f))
    return o

def picture(o,name,uv):
    mat=paint(name,'#ffffff')
    o.data.materials[0]=mat
    m=o.data.uv_layers.new()
    for l in o.data.loops:m.data[l.index].uv=uv[l.vertex_index]
    tree=mat.node_tree
    t=tree.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(OUT/name))
    t.image.pack()
    tree.links.new(t.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])

# Original three.js mesh coordinates and individual transforms.
raw,hall=json.loads((OUT/'old.json').read_text())
for j,item in enumerate(raw+hall):
    p=np.array(item['p']).reshape(-1,3)
    if not len(p):continue
    ix=np.array(item.get('ix') or range(len(p))).reshape(-1,3).tolist()
    if j==0:
        o=mesh(before,'Campus map',p[:,[0,2,1]]*[1,-1,1],ix,'white')
        picture(o,'base.png',np.array(item['uv']).reshape(-1,2))
        continue
    for a,mul in item.get('instances') or [(np.eye(4).ravel(),[1,1,1])]:
        q=(np.column_stack((p,np.ones(len(p))))@np.array(a).reshape(4,4))[:,[0,2,1]]*[1,-1,1]
        coloured(before,'Existing '+str(j),q,ix,np.array(item['c']).reshape(-1,3)*mul,2<=j<=4)

# The measured front hall from the local A study.
surfaces,windows=json.loads((OUT/'hall.json').read_text())
vv,ff,cc=[],[],[]
for f in surfaces:
    if f['m']=='sign':continue
    n=len(vv)
    ff.append(tuple(range(n,n+len(f['p']))))
    vv+=f['p']
    cc+=f['c']
coloured(after,'Front hall',vv,ff,cc)
for i,w in enumerate(windows):
    a,b=w['a'],w['b']
    l,h=w['z0'],w['z1']
    mesh(after,'Glazing',[(*a,l),(*b,l),(*b,h),(*a,h)],[(0,1,2,3)],['glass','sky glass','tint','shaded glass'][i%4])
batches=defaultdict(lambda:([],[]))
group=after
section='Approach'
def poly(m,v,f):
    vs,fs=batches[group,section,m]
    n=len(vs)
    vs.extend(v)
    fs.extend(tuple(i+n for i in face) for face in f)
cube=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(m,x,y,z,w,d,h,dz=0):
    poly(m,[(x+i*w/2,y+j*d/2,z+(k*h+j*dz)/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],cube)
def rod(m,a,b,r,t=None,n=8):
    a,b=V(a),V(b)
    u=(b-a).normalized()
    v=u.orthogonal().normalized()
    w=u.cross(v)
    ring=[v*cos(2*pi*i/n)+w*sin(2*pi*i/n) for i in range(n)]
    poly(m,[p+k*q for p,k in ((a,r),(b,t or r)) for q in ring], [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
def ball(m,x,y,z,w,d,h,n=10):
    vs=[(x+w*cos(a)*cos(b),y+d*sin(a)*cos(b),z+h*sin(b)) for b in [pi*(i/6-.5) for i in range(7)] for a in [2*pi*j/n for j in range(n)]]
    poly(m,vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(6) for i in range(n)])
def put(m,x,y,z,w,d,h):
    box(m,x,y,z+h/2,w,d,h)

group=site
put('tarmac',0,-40,-.31,520,440,.28)
put('curb',0,-70.75,-.12,165,3.7,.12)
for x in range(-60,61,6):put('chalk',x,-76,-.03,3,.13,.008)
group=after
put('tarmac',0,-38,-.24,164,62,.23)
# Street landing above the campus. Dimensions are provisional, in metres.
walks=(-.38,10.2)
axis=sum(walks)/2
rise=.90
def grade(y):
    return rise*max(0,min(1,(-y-51.5)/12))

section='Boulevard'
# The sidewalk and road meet the existing map again beyond the frontage.
def road_strip(m,y1,y2,z):
    for x1,x2,f1,f2 in [(-40,-12,0,1),(-12,21,1,1),(21,40,1,0)]:
        corners=[(x1,y1,f1),(x2,y1,f2),(x2,y2,f2),(x1,y2,f1)]
        poly(m,[(x,y,-.51) for x,y,f in corners]+[(x,y,-.03+(z+.03)*f) for x,y,f in corners],cube)
road_strip('tarmac',-95,-72.5,rise-.06)
road_strip('curb',-72.5,-68.35,rise+.11)
for y in (-76,-84,-91):
    for x in range(-10,21,6):put('chalk',x,y,rise-.057,3,.12,.009)

section='Landing'
# Each half of the approach has a flight of broad steps beside a sloping walk.
for y1,y2 in [(-68.75,-63.5),(-63.5,-51.5),(-51.5,-35.5)]:
    h1,h2=grade(y1),grade(y2)
    for a,b in [(-11,walks[0]-1.86),(walks[0]+1.86,walks[1]-1.86),(walks[1]+1.86,19)]:
        box('grass',(a+b)/2,(y1+y2)/2,(h1+h2)/2-.45,b-a,y2-y1,.99,h2-h1)
    box('stone',4,(y1+y2)/2,(h1+h2)/2-.60,30,y2-y1,1,h2-h1)
    for x in walks:
        for side in (-1,1):
            box('curb',x+side*1.92,(y1+y2)/2,(h1+h2)/2+.08,.18,y2-y1,.28,h2-h1)
    for x in (-10.7,18.8):
        box('curb',x,(y1+y2)/2,(h1+h2)/2+.06,.28,y2-y1,.34,h2-h1)
put('tile',axis,-66.05,rise+.04,15,5.1,.079)
for x in walks:
    side=1 if x<axis else -1
    for j in range(6):
        y=-63.5+j*2
        # Continuous ramp next to six level treads descending toward the hall.
        box('tile',x+side*.92,y+1,grade(y+1)+.061,1.83,2,.116,-rise/6)
        put('tile',x-side*.92,y+1,grade(y+2)-.105,1.83,2,.224)
        put('stone',x-side*.92,y+.055,grade(y+2)+.119,1.83,.11,.008)
        for k in range(4):
            yy=y+.25+.5*k
            put('ochre',x+side*.92,yy,grade(yy)+.119,1.8,.024,.006)
    for k in range(12):
        for j in (-1,0,1):put('tile',x+1.22*j,-51.5+(k+.5)*16/12,.046,1.21,1.33,.073)
    for j in range(9):put('sun' if j%2 else 'black',x+(j-4)*.4,-35.62,.02,.396,.22,.12)
    # The low picket barrier sits just inside the perimeter. Leave a walk-through.
    for s in (-1,1):
        xx=x+1.85*s
        put('white',xx,-64.4,rise+.11,.085,.085,.92)
        length=1.4 if s==-side else .34
        for h in (.23,.69):put('white',xx-s*length/2,-64.4,rise+h,length,.055,.052)
        for k in range(int(length/.134)):
            put('white',xx-s*(k+.5)*.134,-64.4,rise+.17,.032,.04,.67)
    x-=1.92*side
    for h in (.27,.88):
        rod('silver',(x,-63.5,rise+h),(x,-51.5,h),.031)
    for j in range(7):
        y=-63.5+2*j
        rod('silver',(x,y,grade(y)+.09),(x,y,grade(y)+.9),.034)

section='Approach'
for x in (2.1,7.88,-3.1,13):
    for k in range(65):
        y=-64.8+.4*k
        put('hedge',x,y,grade(y)+.05,.76,.405,.48)
        ball('hedge' if k%4 else 'fern',x,y,grade(y)+.53,.44,.34,R(.11,.19),7)
for x in [3.8,6]:
    for y in [-39,-43,-48,-53,-58,-61]:
        rod('wood',(x,y,grade(y)),(x,y,grade(y)+1.2),.09)
        ball('darkleaf',x,y,grade(y)+1.15,1.02,1.05,1.05,18)
# Short approach to the hall slab. Stair under the portico belongs to A.
section='Threshold'
put('curb',2,-9.51,-.01,29,.66,.09)
put('white',2,-9.19,-.01,29,.55,.16)
for k in range(-3,5):put('seam',k*4.5-1.45,-23,-.01,.025,22,.003)
for y in (-14,-19,-24,-29,-34):put('seam',2,y,-.01,29,.024,.003)
# Low green pedestrian barrier, posts, and open leaves.
section='Fence'
for i in range(-180,181):
    x=i*.22
    if -2.35<x<1.55 or 8.2<x<12.2:continue
    put('greenrail',x,-68.51,.02,.04,.058,1.29 if i%6 else 1.5)
for a,b in [(-39.5,-12),(-12,-2.35),(1.55,8.2),(12.2,21),(21,39.5)]:
    for z in (.18,.86,1.18):put('greenrail',(a+b)/2,-68.5,z,b-a,.07,.053)
    for x in (a,b):put('greenrail',x,-68.51,0,.15,.15,1.52)
for x in (-2.32,1.57,8.22,12.18):
    for i in range(10):put('greenrail',x,-68.48+i*.19,.12,.042,.046,1.04)
    for z in (.18,.83,1.09):put('greenrail',x,-67.62,z,.075,1.78,.055)
# Paired concrete brackets splay up towards the street.
section='Monument'
mx,my=axis,-65.74
put('white',mx,my,2.72,7.42,.37,3.04)
for dx in (-.56,.56):
    x=mx+dx
    put('white',x,my+1.12,0,.39,.46,1.62)
    box('white',x,my+.46,2.16,.39,1.97,.54,-1.62)
    put('white',x,my-.27,2.64,.39,.22,.44)
    rod('silver',(x,my+.36,0),(x,my+.36,10.35),.053,.033)
    ball('gold',x,my+.36,10.36,.075,.075,.075)
put('stone',mx,my+1,-.02,2.5,1.35,.19)
paths=json.loads((OUT/'type.json').read_text())
def letters(key,x,y,z,w,h,m,depth):
    ps=paths[key]
    xx,yy=zip(*(p for path in ps for p in path))
    l,b=min(xx),min(yy)
    sx,sy=w/(max(xx)-l),h/(max(yy)-b)
    curve=bpy.data.curves.new(key,'CURVE')
    curve.dimensions='2D'
    curve.fill_mode='BOTH'
    curve.extrude=depth
    for path in ps:
        if len(path)<3:continue
        spl=curve.splines.new('POLY')
        spl.points.add(len(path)-1)
        for p,(u,v) in zip(spl.points,path):p.co=((u-l)*sx-w/2,(v-b)*sy-h/2,0,1)
        spl.use_cyclic_u=True
    obj=bpy.data.objects.new(key,curve)
    after.objects.link(obj)
    obj.location=(x,y,z)
    obj.rotation_euler.x=pi/2
    curve.materials.append(materials[m])
for key,z,w,h in [('kh',4.95,6.92,.94),('fr',4.18,6.85,.37),('country',3.49,3.63,.36)]:
    letters(key,mx,my-.212,z+rise,w,h,'blue',.033)
# Building A fascia, aligned to the three bays above the entrance.
section='Fascia'
put('wine',3.125,-9.45,4.61,13.95,.16,1.26)
for z in (4.65,5.8):put('gold',3.125,-9.54,z,13.88,.028,.026)
for x in (-3.8,10.045):
    put('gold',x,-9.54,4.66,.035,.028,1.15)
    for z in (4.78,5.67):
        ball('gold',x+(.13 if x<0 else -.13),-9.56,z,.085,.025,.085)
letters('kh',3.76,-9.56,5.45,11.65,.57,'gold',.035)
letters('full',3.76,-9.56,4.91,11.65,.245,'gold',.035)
x,z=-2.98,5.23
rod('gold',(x,-9.54,z),(x,-9.6,z),.54,n=64)
coords=[(cos(2*pi*i/64),sin(2*pi*i/64)) for i in range(64)]
o=mesh(after,'Institute seal',[(x+.5*u,-9.61,z+.5*v) for u,v in coords],[tuple(range(64))],'white')
picture(o,'logo.png',[(.5+.5*u,.5+.5*v) for u,v in coords])

section='Parking'
for a,b,y,dep,full,k in json.loads((ROOT/'app/places/itc/campus.json').read_text(encoding='utf8'))['bays']:
    if y>-15 or k!='car' or a>70 or b<-80:continue
    n=int((min(b,78)-max(a,-78))/2.6)
    for j in range(n+1):
        x=max(a,-78)+j*2.6
        put('chalk',x,y,-.01,.082,5,.01)
        if j==n:continue
        put('chalk',x+1.3,y-2.46,-.01,2.58,.08,.01)
        if rng.random()<full+.19:
            x+=1.30
            m=rng.choice(['silver','white','black','light','slat'])
            # Tapered cabin, belt line, bumper, pillars and wheel arches.
            rear=rng.choice([-1,1])
            tall=rng.choice([True,False])
            def level(z,w,front,back):
                return [(x+dx*w,y+rear*dy,z) for dx,dy in [(-1,-front),(1,-front),(1,back),(-1,back)]]
            def loft(m,a,b):
                poly(m,a+b,cube if rear==1 else [face[::-1] for face in cube])
            low=level(.29,.86,2.12,2.12)
            mid=level(.63,.93,2.23,2.23)
            belt=level(.94,.887,2.08,2.14)
            end=2.05 if tall else 1.73
            roof=level(1.59 if tall else 1.44,.73,.54,1.66 if tall else 1.14)
            glazing=level(.94,.868,1.31,end)
            loft(m,low,mid)
            loft(m,mid,belt)
            loft('glass',glazing,roof)
            loft(m,roof,[(a,b,z+.058) for a,b,z in roof])
            for v1,v2 in zip(glazing,roof):rod(m,v1,v2,.056,n=6)
            for t in (-1,1):
                rod('black',(x+t*.88,y+rear*.25,.91),(x+t*.73,y+rear*.25,roof[0][2]),.058,n=5)
                put(m,x+t*.934,y-rear*.83,1,.19,.27,.126)
                for side in (-1,1):
                    put('sill',x+t*.907,y+rear*(side*.54+.45),.806,.051,.2,.045)
                    rod('tyre',(x+t*.8,y+side*1.42,.33),(x+t*.979,y+side*1.42,.33),.345,n=16)
                    rod('silver',(x+t*.98,y+side*1.42,.33),(x+t*.99,y+side*1.42,.33),.208,n=14)
                    rod('sill',(x+t*.991,y+side*1.42,.33),(x+t*.999,y+side*1.42,.33),.11,n=10)
                put('wine',x+t*.66,y+rear*2.195,.657,.43,.083,.178)
                put('white',x+t*.66,y-rear*2.19,.636,.45,.1,.163)
                put('tyre',x,y+t*2.193,.351,1.56,.08,.092)
                put('light',x,y+t*2.228,.46,.45,.035,.138)
            put('black',x,y-rear*2.216,.556,.89,.075,.19)
# Irregular broad crowns over bifurcating limbs. Thin leaf sprays break up the silhouette.
section='Rain trees'
palette=['294429','395828','486631','5c7a32','76923d','92a74a']
for i,c in enumerate(palette):paint(str(i),'#'+c)
def crown(x,y,height,r):
    u=V((x,y,0))
    v=u+V((R(-.7,.7),R(-.5,.5),height*.32))
    rod('bark',u,v,r*.069,r*.048,12)
    for i in range(6):
        a=i*2.4+R(-.35,.35)
        rod('bark',u+V((r*.14*cos(a),r*.14*sin(a),0)),u+V((0,0,1.24)),r*.027,r*.046)
        q=V((x+r*.37*cos(a),y+r*.37*sin(a),height*R(.48,.64)))
        rod('wood',v,q,r*.044,.128)
        for k in range(4):
            b=a+R(-1.12,1.12)
            t=R(.16,.82)
            end=V((x+r*t*cos(b),y+r*t*sin(b),height*(1-.2*t*t-R(.09,.18))))
            rod('wood',q,end,.13,.031,6)
            for _ in range(7):
                p=end+V((R(-.18,.18)*r,R(-.18,.18)*r,R(-.1,.1)*r))
                size=r*R(.13,.255)
                ball(str(rng.randrange(0,4)),*p,size,size*.91,size*.72,8)
                for _ in range(85):
                    theta=R(0,2*pi)
                    h=R(-.78,1)
                    l=sqrt(1-h*h)*R(.88,1.38)*size
                    center=p+V((l*cos(theta),l*sin(theta),.72*h*size))
                    side=V((-sin(theta),cos(theta),.18))*R(.06,.135)
                    tail=V((cos(theta),sin(theta),R(-.9,.8)))*R(.09,.2)
                    poly(str(max(0,min(5,int(R(1,4)+1.7*h)))),[center-tail,center+side,center+tail,center-side],[(0,1,2,3)])
for tree in [(-15,-65.2,16,10.5),(-7.6,-60,13.3,7.2),(-12,-48,13,7.4),(-9.8,-28,15,8.2),(-16,-17,16,9),(-30,-21,14,7.3),(21,-19,13.6,7),(30,-21,15,8),(20,-42,12,6.4),(20,-62,13.7,7.7),(-37,-65,12,7),(41,-21,16,8)]:
    crown(*tree)
section='Palms'
def palm(x,y,h):
    tilt=R(-1,1)
    for k in range(24):
        def trunk(t):return (x+t*t*tilt,y+.37*t,h*.83*t)
        rod('wood' if k%3 else 'bark',trunk(k/24),trunk((k+1)/24),.215-.08*k/24,.19-.08*k/24)
    for i in range(20):
        a=i*2.4
        run=V((cos(a),sin(a),0))
        side=V((-sin(a),cos(a),0))
        length=R(2.85,4.23)
        up=R(.38,1.07)
        def frond(t):return V(trunk(1))+run*length*t+V((0,0,length*(up*sin(t*2.45)-.94*t*t)))
        for k in range(41):
            t=k/41
            p,q=frond(t),frond(t+1/41)
            rod('hedge',p,q,.041*(1-.84*t),n=4)
            for j in (-1,1):
                tip=p+side*j*(.09+.63*sin(t*pi))+run*.21+V((0,0,R(-.56,-.21)))
                poly(str(rng.randrange(1,5)),[p,p+(q-p)*.57,tip+run*.025,tip],[(0,1,2,3)])
for x,y,h in [(-3.38,-39,11.3),(12.6,-47,13.1),(15.1,-53,10.8),(13.8,-33,11.7),(-10,-61,9.7)]:palm(x,y,h)

# Distant planted court seen between A's columns and rear wall.
section='Interior garden'
for i in range(-11,12):
    x=4.6*i
    put('grass',x,30,-.018,4.6,32,.061)
    put('slat',x,45,0,4.6,.51,9)
    for z in (1,4.8):
        put('shadow',x,44.68,z,4.2,.16,2.88)
    y=R(16,32)
    rod('wood',(x,y,0),(x+.46,y,6),.33,.15)
    for j in range(17):
        ball(str(rng.randrange(0,4)),x+R(-3,3),y+R(-2,2),R(4,10),2.9,2.6,2.1)
    for j in range(7):ball('darkleaf',x+R(-2.3,2.3),y-3,R(.6,1.3),1.3,.98,1)
for x in [-20,-14,-10,14,19]:
    put('grass',x,-16,.002,4.98,10,.085)
    for y in (-21,-11):put('curb',x,y,-.01,4.98,.14,.16)
for x in (-7.5,11.5):
    put('curb',x,-16,-.01,.15,10,.16)
# Horizontal aluminium blades on the measured window returns.
section='Louvers'
for k in range(10):
    for side in (-1,1):
        for z in (4.5,8.48):
            if k==7 and z>7:continue
            for j in range(23):
                put('slat',-26.2+4.5*(k+.5)+side*1.665,-7.85,z+.08+j*.141,.91,.135,.062)
for x in (-8.75,-4.3,.32,4.82,9.3):
    put('dark',x,3.3,.17,1.16,.86,3.92)
    for j in range(19):
        for i in (-1,0,1):put('sill',x+i*.31,2.85,.3+j*.19,.075,.055,.072)
# Accent the planting around the bases of the paired supports.
section='Beds'
for x,y,r in [(-9.3,-65,1.33),(-7,-63.7,1.43),(-4.8,-63.55,1.04),(-3.75,-60.5,1.43),(14,-62,1.55),(-6,-50,1.73),(-7.6,-44,1.43),(15,-46,1.4)]:
    for i in range(34):
        a=R(0,6.283)
        l=R(.12,r)
        ball(str(rng.randrange(1,5)),x+l*cos(a),y+l*sin(a),r*1.26-l*.76,.46,.46,.49,8)

def texture(name,scale,strength,contrast):
    m=materials[name]
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3
    coord=nodes.new('ShaderNodeTexCoord')
    link(coord.outputs['Object'],noise.inputs['Vector'])
    bs=nodes['Principled BSDF']
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=strength
    bump.inputs['Distance'].default_value=.097
    link(noise.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    ramp=nodes.new('ShaderNodeValToRGB')
    for el,factor,where in zip(ramp.color_ramp.elements,(1-contrast,1+contrast),(.31,.69)):
        el.color=(*[v*factor for v in m.diffuse_color[:3]],1.)
        el.position=where
    link(noise.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bs.inputs['Base Color'])
for name in ('0','1','2','3','4','5','hedge','darkleaf','fern'):texture(name,6,.86,.74)
for name in ('tarmac','grass','wood','tile','stone'):texture(name,3,.47,.21)

for (g,label,m),(vs,fs) in batches.items():
    if label=='Monument':
        vs=[(x,y,z+rise) for x,y,z in vs]
    if label=='Fence':
        # Split rails at both edges of the raised landing.
        vs=[(x,y,z+(rise+.11)*max(0,min(1,(x+40)/28,(40-x)/19))) for x,y,z in vs]
    obj=mesh(g,label+' · '+m,vs,fs,m)
    if label in ['Monument','Fascia','Threshold','Parking']:
        mod=obj.modifiers.new('Edge radius','BEVEL')
        mod.width=.016
        mod.segments=2
    if label in ['Rain trees','Beds','Interior garden','Approach']:obj.data.polygons.foreach_set('use_smooth',[True]*len(fs))
people.PEOPLE=[(-2.97,-69.03,-.12,'#b84525','#162e41'),(.55,-65.5,1.33,'#f7f7ef','#304554'),(1.12,-12.4,-.82,'#bd5129','#293142'),(6.73,-10.43,2.23,'#f7efdc','#4b3547'),(-4.15,-23,.28,'#347789','#293c42'),(14,-32,1.7,'#f5d4a9','#3e4338'),(-30.5,-45,.14,'#e68634','#293554'),(-25.5,-42.5,1.12,'#f3f1e5','#832729')]
# Keep the same poses and raise only the two figures on the new landing.
figures=people.add_people()
assert abs(figures.dimensions.z-1.70)<.001
original=figures.copy()
before.objects.link(original)
figures.users_collection[0].objects.unlink(figures)
after.objects.link(figures)
figures.data=figures.data.copy()
for v in figures.data.vertices:
    if v.co.y<-64:
        v.co.z+=rise+(.11 if v.co.y<-68 else .119)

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
sun.rotation_euler=Vector((.52,-.82,1.14)).to_track_quat('Z','Y').to_euler()
light.energy=3.6
light.angle=.06
light.color=(1,.92,.81)
scene.view_settings.exposure=-.24


views={
 'street':((axis,-88,2.47),(axis,-65,4.27),38),
 'hall':((1.65,-34,1.63),(3.2,-9,5.68),34),
 'garden':((10.4,-70.1,2.65),(7.25,-58,3.2),25),
 'parking':((13,-106,75),(1,-37,0),29),
 'bays':((-26,-63,4.3),(-31,-36,3.35),31),
 'steps':((14,-47,3.1),(9.3,-61,1.32),32),
}
scene.render.resolution_x=1440
scene.render.resolution_y=900
scene.cycles.samples=8
scene.cycles.max_bounces=4
cameras={}
for name,(eye,aim,lens) in views.items():
    cam=bpy.data.objects.new(name,bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=(V(aim)-V(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    cam.data.clip_end=800
    cameras[name]=cam
for title,show,hide in [('after',after,before),('before',before,after)]:
    show.hide_render=show.hide_viewport=False
    hide.hide_render=hide.hide_viewport=True
    for name,cam in cameras.items():
        scene.camera=cam
        if name=='street' and title=='after':
            scene['Figure height (m)']=1.70
            scene['Monument top (m)']=5.76+rise
            scene['Street rise (m)']=rise
            bpy.context.preferences.filepaths.save_version=0
            for area in bpy.context.screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.region_3d.view_perspective='CAMERA'
                    area.spaces.active.shading.color_type='MATERIAL'
            scene.render.filepath='//renders/'
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'entrance.blend'),compress=True)
        if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:continue
        scene.render.filepath=str(OUT/f'{title}-{name}.png')
        bpy.ops.render.render(write_still=True)
