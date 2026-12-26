"""Bake the approved Blender entrance into a few coloured draw calls, then compress with gltfpack."""
from collections import defaultdict
from pathlib import Path
import json
import struct
import subprocess

import bpy
import bmesh
import numpy as np

root = Path(__file__).resolve().parents[1]
out = root/'app/places/itc/a/entrance.glb'
out.parent.mkdir(exist_ok=True)
temp = root/'design/reference/itc-ground/main/raw.glb'
temp.parent.mkdir(exist_ok=True, parents=True)
groups = defaultdict(list)
building = next(c for c in bpy.data.collections if c.name.startswith('02'))
graph = bpy.context.evaluated_depsgraph_get()


def collect(obj):
    section = obj.name.split(' · ')[0].split('.')[0]
    mat = obj.data.materials[0]
    kind = 'grounds'
    if section in ('Front hall', 'Louvers', 'Glazing'):
        return  # Building A has its own model with calculated light: ../buildings/a.py. It takes the louvers from this file.
    elif section == 'Institute seal':
        kind = 'crest'
    elif section in ('Rain trees', 'Palms', 'Beds'):
        kind = 'canopy'
    elif section == 'Interior garden' and mat.name not in ('curb', 'grass'):
        return  # The full campus already contains the court behind A.
    elif section == 'Approach' and mat.name == 'tarmac':
        return  # Use the map's own road and parking paint.
    elif section == 'Parking' and mat.name == 'chalk':
        return
    elif section in ('Fascia','Monument','fr','kh','full','country'):
        kind = 'signs'
    elif section == 'people':
        kind = 'people'

    if section == 'Rain trees' and mat.name.isdigit():
        # Keep the full branching structure. Remove individual leaf cards and
        # simplify the underlying crowns for the campus-scale view.
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        loose = [v for v in bm.verts if len(v.link_faces)==1]
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0001)
        bm.to_mesh(obj.data)
        bm.free()
        if not len(obj.data.polygons):
            return
        obj.modifiers.new('Map canopy','DECIMATE').ratio = .17
    elif section in ('Beds','Approach') and len(obj.data.polygons)>500:
        obj.modifiers.new('Map hedges','DECIMATE').ratio = .23
    elif section == 'Palms' and mat.name=='hedge':
        obj.modifiers.new('Midribs','DECIMATE').ratio = .19
    elif obj.type == 'MESH':
        obj.modifiers.clear()  # omit subpixel bevels
    graph.update()
    evaluated = obj.evaluated_get(graph)
    m = evaluated.to_mesh()
    m.calc_loop_triangles()
    idx = np.empty(len(m.loop_triangles)*3, dtype=np.int32)
    m.loop_triangles.foreach_get('loops',idx)
    vs = np.empty(len(m.loops), dtype=np.int32)
    m.loops.foreach_get('vertex_index',vs)
    def read(seq,attr,n=3):
        data = np.empty(len(seq)*n,np.float32)
        seq.foreach_get(attr,data)
        return data.reshape(-1,n)
    pos = read(m.vertices,'co')
    world = np.array(obj.matrix_world)
    pos = pos @ world[:3,:3].T + world[:3,3]
    normals = read(m.corner_normals,'vector') @ world[:3,:3].T
    mask = np.ones(len(idx),dtype=bool)
    if section == 'Interior garden':
        mask = pos[vs[idx],1]<0
    elif section == 'Fence':
        # Match the slant in the surveyed boundary to the west of the gate.
        pos[:,0] = np.clip(pos[:,0],-39.5,39.5)
        pos[:,1] += np.minimum(0,pos[:,0]+12)*.15
    elif section == 'Threshold':
        pos[:,2] += .022
    elif section == 'Approach' and mat.name == 'grass':
        pos[:,1] = np.maximum(pos[:,1],-68.75)
    elif kind == 'people':
        pos[:,2] += .035
    idx = idx[mask]
    assert len(idx)%3==0
    xyz = pos[vs[idx]]
    n = normals[idx]
    # Flat paving must not inherit the study's smoothed plant normals.
    if section in ('Approach','Interior garden') and mat.name in ('tile','grass','sun','black','curb','ochre'):
        triangles = xyz.reshape(-1,3,3)
        a,b,c = triangles.transpose(1,0,2)
        face = np.cross(b-a,c-a)
        face /= np.maximum(np.linalg.norm(face,axis=1,keepdims=True),1e-12)
        n = face.repeat(3,axis=0)
    attr = m.color_attributes.get('Col')
    if attr:
        colors = read(attr.data,'color',4)[vs[idx] if attr.domain=='POINT' else idx,:3]
    else:
        colors = np.tile(mat.diffuse_color[:3],(len(idx),1))
        if section == 'Boulevard' and mat.name == 'tarmac':
            colors[:] = (.56,.57,.57)  # The same pale grey as the map's own streets, so the raised piece does not stand out.
    if kind=='crest':
        colors = read(m.uv_layers.active.data,'uv',2)[idx]
        colors[:,1] = 1-colors[:,1]
    groups[kind].append(np.column_stack([xyz[:,[0,2,1]]*[1,1,-1],n[:,[0,2,1]]*[1,1,-1],colors]).astype('<f4'))
    evaluated.to_mesh_clear()


for obj in list(building.objects):
    collect(obj)

blob = bytearray()
views,accessors,nodes,meshes,mats = [],[],[],[],[]
def view(data):
    blob.extend(b'\0'*(-len(blob)%4))
    views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(data)))
    blob.extend(data)
    return len(views)-1

def attribute(data):
    assert np.isfinite(data).all()
    accessors.append(dict(bufferView=view(data.tobytes()),componentType=5126,
                          type='VEC'+str(data.shape[1]),count=len(data),
                          min=data.min(0).tolist(),max=data.max(0).tolist()))
    return len(accessors)-1

for kind, chunks in groups.items():
    data = np.vstack(chunks)
    print(kind,len(data)//3,'triangles')
    attrs = dict(POSITION=attribute(data[:,:3]), NORMAL=attribute(data[:,3:6]))
    pbr = dict(metallicFactor=0, roughnessFactor=.85)
    if kind=='crest':
        attrs['TEXCOORD_0'] = attribute(data[:,6:])
        pbr['baseColorTexture'] = dict(index=0)
    else:
        attrs['COLOR_0'] = attribute(data[:,6:].clip(0,1))
    nodes.append(dict(name=kind,mesh=len(meshes)))
    meshes.append(dict(primitives=[dict(attributes=attrs,material=len(mats))]))
    mats.append(dict(name=kind,pbrMetallicRoughness=pbr,doubleSided=True))

logo = view(bpy.data.images['logo.png'].packed_file.data)
blob.extend(b'\0'*(-len(blob)%4))
doc = dict(asset=dict(version='2.0'),scenes=[dict(nodes=list(range(len(nodes))))],scene=0,
           nodes=nodes,meshes=meshes,materials=mats,textures=[dict(source=0)],
           images=[dict(bufferView=logo,mimeType='image/png')],buffers=[dict(byteLength=len(blob))],
           bufferViews=views,accessors=accessors)
header = json.dumps(doc,separators=(',',':')).encode()
header += b' '*(-len(header)%4)
temp.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(blob),len(header),b'JSON')
                 +header+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
subprocess.run(['npx.cmd','--yes','gltfpack@1.3.0','-cc','-ce','ext','-vp','16','-km','-i',str(temp),'-o',str(out)],check=True)
temp.unlink()
print(out,out.stat().st_size)
