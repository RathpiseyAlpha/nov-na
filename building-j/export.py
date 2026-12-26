"""Export Building J's repeated rectangular parts with EXT_mesh_gpu_instancing."""
from collections import defaultdict
from pathlib import Path
import json
import struct

import bpy
import numpy as np

out = Path(__file__).resolve().parents[1]/'app/places/itc/j/building-j.glb'
out.parent.mkdir(parents=True, exist_ok=True)
payload = bytearray()
views, accessors, nodes, meshes = [], [], [], []
extension = 'EXT_mesh_gpu_instancing'


def accessor(values, kind='VEC3', indices=False, bounds=False):
    values = np.ascontiguousarray(values, dtype='<u2' if indices else '<f4')
    assert np.isfinite(values).all() and len(values)
    while len(payload) % 4:
        payload.append(0)
    entry = dict(bufferView=len(views), componentType=5123 if indices else 5126,
                 type=kind, count=len(values))
    if bounds:
        entry.update(min=values.min(0).tolist(), max=values.max(0).tolist())
    views.append(dict(buffer=0, byteOffset=len(payload), byteLength=values.nbytes))
    payload.extend(values.tobytes())
    accessors.append(entry)
    return len(accessors)-1


def primitive(name, attrs, index=None, **kwargs):
    part = dict(attributes=attrs)
    if index is not None:
        part['indices'] = index
    nodes.append(dict(name=name, mesh=len(meshes), **kwargs))
    meshes.append(dict(name=name, primitives=[part]))


# One shared unit cube with hard normals. Source dimensions are in local metres.
points, normals, triangles = [], [], []
for axis in range(3):
    for sign in (-1,1):
        n = len(points)
        for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)):
            points.append(np.roll([sign,i,j*sign],axis)*.5)
            normals.append(np.roll([sign,0,0],axis))
        triangles.extend([n,n+1,n+2,n,n+2,n+3])
cube = dict(POSITION=accessor(points,bounds=True), NORMAL=accessor(normals))
index = accessor(triangles,'SCALAR',indices=True)
parts = defaultdict(list)
building = next(c for c in bpy.data.collections if c.name.startswith('02'))
for obj in building.objects:
    if obj.name.startswith('Vault'):
        continue
    material = obj.data.materials[0]
    rgb = material.diffuse_color[:3]
    raw = np.array([v.co[:] for v in obj.data.vertices]).reshape(-1,8,3)
    for vs in raw:
        lo,hi = vs.min(0),vs.max(0)
        assert np.all(hi>lo) and np.all((vs==lo)|(vs==hi))
        center = (lo+hi)/2
        x,y,z = center
        kind = 'structure'
        if 'glass' in material.name:
            # Illuminate a subset of bays together, leaving continuous recesses dark.
            lit = (int((x+17.5)//4.25)+2*int(z//3.8)) % 5 in (0,3)
            kind = 'lit' if lit and hi[0]-lo[0]<5 else 'glass'
        parts[kind].append((center[[0,2,1]]*[1,1,-1],(hi-lo)[[0,2,1]],rgb))

origin = building.objects[0]
assert all(o.matrix_world == origin.matrix_world for o in building.objects)
x,y,z = origin.location
angle = origin.rotation_euler.z/2
for name,records in parts.items():
    positions,sizes,colors = zip(*records)
    attrs = dict(TRANSLATION=accessor(positions,bounds=True), SCALE=accessor(sizes),
                 _COLOR_0=accessor(colors))
    primitive(name,cube,index,translation=[x,z,-y],
              rotation=[0,float(np.sin(angle)),0,float(np.cos(angle))],
              extensions={extension:dict(attributes=attrs)})
    print(name,len(records),'instances')


# Preserve curved surfaces and the two scale figures as indexed, coloured meshes.
def surface(name,objects,**kwargs):
    rows=[]
    for obj in objects:
        m=obj.data
        m.calc_loop_triangles()
        verts=np.array([obj.matrix_world @ v.co for v in m.vertices])
        loops=[i for t in m.loop_triangles for i in t.loops]
        points=verts[[m.loops[i].vertex_index for i in loops]]
        normals=np.array([m.corner_normals[i].vector for i in loops])
        if name=='people':
            colors=np.array([m.color_attributes['Col'].data[i].color[:3] for i in loops])
            assert abs(np.ptp(points[:,2])-1.7)<.001
        else:
            colors=np.tile(m.materials[0].diffuse_color[:3],(len(loops),1))
        rows.append(np.column_stack([points,normals,colors]))
    unique,inv=np.unique(np.vstack(rows),axis=0,return_inverse=True)
    assert len(unique)<65536
    primitive(name,dict(POSITION=accessor(unique[:,[0,2,1]]*[1,1,-1],bounds=True),
                        NORMAL=accessor(unique[:,[3,5,4]]*[1,1,-1]),
                        COLOR_0=accessor(unique[:,6:])),accessor(inv.ravel(),'SCALAR',indices=True),**kwargs)

surface('vault',[o for o in building.objects if o.name.startswith('Vault') and o.data.materials[0].name!='rib'])
# One rib profile per roof, repeated along its length.
ribs=next(o for o in building.objects if o.name.startswith('Vault') and o.data.materials[0].name=='rib')
m=ribs.data
stride=4*37
assert len(m.vertices)%stride==0
for name,front in [('frontRib',True),('rearRib',False)]:
    starts=[i for i in range(0,len(m.vertices),stride) if (m.vertices[i].co.y<0)==front]
    first=starts[0]
    offsets=[(m.vertices[i].co.x-m.vertices[first].co.x,0,0) for i in starts]
    vertices=[v.co[:] for v in m.vertices[first:first+stride]]
    faces=[[i-first for i in f.vertices] for f in m.polygons if first<=f.vertices[0]<first+stride]
    profile=bpy.data.meshes.new(name)
    profile.from_pydata(vertices,[],faces)
    profile.materials.append(m.materials[0])
    obj=bpy.data.objects.new(name,profile)
    obj.matrix_world=ribs.matrix_world
    surface(name,[obj],extensions={extension:dict(attributes=dict(TRANSLATION=accessor(offsets,bounds=True)))})
surface('people',[bpy.data.objects['people']])
while len(payload)%4:
    payload.append(0)
doc = dict(asset=dict(version='2.0',generator='NovNa Building J'),scene=0,
           scenes=[dict(nodes=list(range(len(nodes))),extras=dict(roofEdgeM=30.5,crestM=33.05,floorSpacingM=3.8))],
           nodes=nodes,meshes=meshes,extensionsUsed=[extension],extensionsRequired=[extension],
           buffers=[dict(byteLength=len(payload))],bufferViews=views,accessors=accessors)
header = json.dumps(doc,separators=(',',':')).encode()
header += b' '*(-len(header)%4)
out.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(payload),len(header),b'JSON')
                +header+struct.pack('<I4s',len(payload),b'BIN\0')+payload)
print(out,out.stat().st_size,'bytes')
