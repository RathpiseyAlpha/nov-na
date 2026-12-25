"""Two original, 1.70 m adult scale figures, in a separate Blender collection."""
import math
import bpy
from kit import lin

HEIGHT = 1.70
# Ground positions stay clear of both versions of the west steps.
PEOPLE = [(128.86, 38.15, -.77, '#cb7031', '#233958'),
          (134.20, 24.55, 1.87, '#e7edf1', '#8b3241')]


def add_people():
    if 'people' in bpy.data.objects:
        return bpy.data.objects['people']
    vertices, faces, colors = [], [], []
    for index, (x, y, angle, shirt, bag) in enumerate(PEOPLE):
        start = len(vertices)
        c, s = math.cos(angle), math.sin(angle)
        skin, hair, jeans = '#ac7153', '#251c1c', '#28334a'

        def profile(colour, rows, n=8):
            """Ellipse sections in metres, from shoes upwards. Local +X faces forward."""
            offset = len(vertices)
            for z, u, v, rx, ry in rows:
                for j in range(n):
                    t = 2*math.pi*j/n
                    a, b = u + rx*math.cos(t), v + ry*math.sin(t)
                    vertices.append((x+c*a-s*b, y+s*a+c*b, z))
            end = len(vertices)-n
            first = len(faces)
            faces.append(tuple(reversed(range(offset,offset+n))))
            for base in range(offset,end,n):
                for j in range(n):
                    a, b = base+j, base+(j+1)%n
                    faces.append((a,b,b+n,a+n))
            faces.append(tuple(range(end,end+n)))
            colors.extend([(*lin(colour),1)]*sum(map(len,faces[first:])))

        profile(jeans, [(.795,0,0,.09,.134),(.88,-.012,0,.128,.167),(1,0,0,.105,.142)])
        profile(shirt, [(.93,-.005,0,.133,.177),(1.04,0,0,.117,.15),(1.24,.018,0,.14,.18),
                        (1.365,.02,0,.112,.202),(1.414,.021,0,.079,.14),(1.44,.023,0,.066,.077)],12)
        profile(skin, [(1.397,.025,0,.059,.062),(1.54,.035,0,.05,.05)])
        profile(skin, [(1.473,.084,0,.045,.045),(1.51,.055,0,.091,.069),
                       (1.585,.047,0,.105,.084),(1.65,.039,0,.09,.077),(1.675,.03,0,.063,.058)],12)
        profile(hair, [(1.542,-.018,0,.052,.075),(1.612,.027,0,.111,.096),
                       (1.662,.036,0,.105,.092),(1.693,.04,0,.066,.067),(HEIGHT,.033,0,.028,.035)],12)
        profile(skin, [(1.543,.144,0,.018,.015),(1.559,.148,0,.022,.016),(1.59,.141,0,.01,.012)],6)
        profile(bag, [(.965,-.152,0,.057,.114),(.996,-.164,0,.089,.148),
                      (1.266,-.145,0,.085,.145),(1.345,-.123,0,.054,.097)])
        profile('#212836', [(1.013,-.234,0,.022,.10),(1.134,-.23,0,.024,.108)])
        for side in (-1,1):
            v = side*.093
            step = side*(.145 if index else .062)
            foot = step-.023
            profile('#d7d8d1', [(0,foot+.053,v,.132,.058),(.027,foot+.053,v,.137,.06)])
            profile('#302f30', [(.024,foot+.053,v,.134,.06),(.055,foot+.054,v,.128,.059),
                                (.104,foot-.005,v,.058,.05)])
            profile(jeans, [(.084,foot,v,.057,.059),(.195,foot-.01,v,.054,.06),
                            (.344,step*.69-.015,v,.07,.073),(.506,step*.53+.038,v,.068,.068),
                            (.573,step*.48+.024,v,.073,.075),(.823,-.007,v,.097,.081),
                            (.91,-.012,side*.071,.094,.085)])
            elbow = -.039-step*.47
            wrist = .04-step*.87
            profile(shirt, [(1.155,elbow*.65,.224*side,.07,.068),
                            (1.314,.012,.207*side,.077,.073),(1.368,.022,.186*side,.062,.052)])
            profile(skin, [(.854,wrist,.229*side,.034,.029),(.985,(elbow+wrist)*.5,.24*side,.046,.044),
                           (1.075,elbow,.233*side,.047,.048),(1.19,elbow*.6,.224*side,.057,.053)])
            profile(skin, [(.716,wrist+.013,.215*side,.027,.018),(.782,wrist,.222*side,.046,.027),
                           (.867,wrist,.229*side,.032,.029)])
            profile('#24293a', [(1.08,.084,.123*side,.023,.019),(1.26,.128,.122*side,.019,.026),
                                (1.393,.084,.124*side,.019,.028),(1.435,.014,.12*side,.047,.022),
                                (1.442,-.034,.119*side,.018,.021)])
        heights = [p[2] for p in vertices[start:]]
        assert min(heights) == 0 and max(heights) == HEIGHT

    mesh = bpy.data.meshes.new('Scale figures')
    mesh.from_pydata(vertices, [], faces)
    mesh.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color', [v for rgba in colors for v in rgba])
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.set_sharp_from_angle(angle=math.radians(56))
    material = bpy.data.materials.new('Clothing')
    material.use_nodes = True
    tree = material.node_tree
    attr = tree.nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'Col'
    bsdf = tree.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = .8
    tree.links.new(attr.outputs['Color'],bsdf.inputs['Base Color'])
    mesh.materials.append(material)
    obj = bpy.data.objects.new('people',mesh)
    obj['height_m'] = HEIGHT
    collection = bpy.data.collections.new('Scale figures (1.70 m)')
    bpy.context.scene.collection.children.link(collection)
    collection.objects.link(obj)
    return obj
