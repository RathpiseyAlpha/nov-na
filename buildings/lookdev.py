"""Shared Cycles look-dev polish for NovNa architectural stills and inspection renders.

Follows Blender 4.5 / MCP best practices:
- Looks up shader/compositor nodes strictly by `.type` (never localized names).
- Validates render engine and view-transform enums before assignment.
- Operates on materials in memory so baked lightmap/glTF export scenes remain untouched.
"""
import math
import bpy
from mathutils import Vector


def find_node(tree, node_type):
    return next((n for n in tree.nodes if n.type == node_type), None)


def find_bsdf(mat):
    return find_node(mat.node_tree, 'BSDF_PRINCIPLED') if mat and mat.use_nodes else None


def find_output(mat):
    return find_node(mat.node_tree, 'OUTPUT_MATERIAL') if mat and mat.use_nodes else None


def set_input(node, name, value):
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def configure_cycles(scene, samples=96, adaptive=True, threshold=0.012,
                     max_bounces=8, diffuse_bounces=4, glossy_bounces=4,
                     transmission_bounces=6, clamp_indirect=6.0, denoise=True):
    try:
        scene.render.engine = 'CYCLES'
    except TypeError:
        pass
    import os
    prefs = bpy.context.preferences.addons['cycles'].preferences
    device_set = False
    order = (os.environ['NOVNA_CYCLES_BACKEND'].upper(),) if 'NOVNA_CYCLES_BACKEND' in os.environ else ('OPTIX', 'CUDA', 'HIP', 'ONEAPI')
    for backend in order:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == backend]
            if devs:
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = 'GPU'
                device_set = True
                break
        except TypeError:
            continue
    if not device_set:
        scene.cycles.device = 'CPU'

    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = adaptive
    c.adaptive_threshold = threshold
    c.max_bounces = max_bounces
    c.diffuse_bounces = diffuse_bounces
    c.glossy_bounces = glossy_bounces
    c.transmission_bounces = transmission_bounces
    c.transparent_max_bounces = 8
    c.sample_clamp_indirect = clamp_indirect
    c.use_denoising = denoise
    if denoise:
        passes = {i.identifier for i in c.bl_rna.properties['denoising_input_passes'].enum_items}
        if 'RGB_ALBEDO_NORMAL' in passes:
            c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        pref = {i.identifier for i in c.bl_rna.properties['denoising_prefilter'].enum_items}
        if 'ACCURATE' in pref:
            c.denoising_prefilter = 'ACCURATE'


def set_agx(scene, look='AgX - Medium High Contrast', exposure=0.0):
    vs = scene.view_settings
    vts = {i.identifier for i in vs.bl_rna.properties['view_transform'].enum_items}
    if 'AgX' in vts:
        vs.view_transform = 'AgX'
    elif 'Filmic' in vts:
        vs.view_transform = 'Filmic'
    looks = {i.identifier for i in vs.bl_rna.properties['look'].enum_items}
    if look in looks:
        vs.look = look
    elif 'None' in looks:
        vs.look = 'None'
    vs.exposure = exposure


def _base_color_source(tree, bsdf):
    """Return an output socket representing the material's existing Base Color."""
    inp = bsdf.inputs['Base Color']
    if inp.is_linked:
        return inp.links[0].from_socket
    rgb = tree.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(inp.default_value)
    return rgb.outputs[0]


def _mix_rgba(tree, blend_type, fac, col_a, col_b):
    mix = tree.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = blend_type
    if isinstance(fac, (int, float)):
        mix.inputs[0].default_value = fac
    else:
        tree.links.new(fac, mix.inputs[0])
    if isinstance(col_a, tuple):
        mix.inputs[6].default_value = col_a
    else:
        tree.links.new(col_a, mix.inputs[6])
    if isinstance(col_b, tuple):
        mix.inputs[7].default_value = col_b
    else:
        tree.links.new(col_b, mix.inputs[7])
    return mix.outputs[2]


def _map_range(tree, val, fmin, fmax, tmin, tmax, clamp=True):
    mr = tree.nodes.new('ShaderNodeMapRange')
    mr.clamp = clamp
    mr.inputs[1].default_value = fmin
    mr.inputs[2].default_value = fmax
    mr.inputs[3].default_value = tmin
    mr.inputs[4].default_value = tmax
    tree.links.new(val, mr.inputs[0])
    return mr.outputs[0]


def _add_bevel_bump(tree, bsdf, bevel_radius=0.016, height_sock=None, bump_strength=0.06, bump_distance=0.015):
    bevel = tree.nodes.new('ShaderNodeBevel')
    bevel.samples = 4
    bevel.inputs['Radius'].default_value = bevel_radius
    if height_sock is not None and bump_strength > 0:
        bump = tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = bump_strength
        bump.inputs['Distance'].default_value = bump_distance
        tree.links.new(height_sock, bump.inputs['Height'])
        tree.links.new(bevel.outputs['Normal'], bump.inputs['Normal'])
        tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    else:
        tree.links.new(bevel.outputs['Normal'], bsdf.inputs['Normal'])


def polish_architectural_material(mat, kind='plain'):
    """Upgrade a matte/flat building material into a physically plausible Cycles architectural shader."""
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree

    base = _base_color_source(tree, bsdf)
    tex_img = find_node(tree, 'TEX_IMAGE')
    geom = tree.nodes.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']

    # Macro world-space variation so 50-150 m facades never read as flat CAD paint
    macro = tree.nodes.new('ShaderNodeTexNoise')
    macro.inputs['Scale'].default_value = 0.08 if kind in ('plain', 'ledge', 'tile') else 0.22
    macro.inputs['Detail'].default_value = 5.0
    macro.inputs['Roughness'].default_value = 0.6
    tree.links.new(pos, macro.inputs['Vector'])

    # Fine tactile grain for stucco / concrete micro-relief
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 18.0 if kind in ('plain', 'small') else 10.0
    grain.inputs['Detail'].default_value = 8.0
    grain.inputs['Roughness'].default_value = 0.65
    tree.links.new(pos, grain.inputs['Vector'])

    # Subtle tropical rain-streak modulation (stretched vertically along Z)
    mapping = tree.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1.6, 1.6, 0.22)
    tree.links.new(pos, mapping.inputs['Vector'])
    streak = tree.nodes.new('ShaderNodeTexNoise')
    streak.inputs['Scale'].default_value = 0.9
    streak.inputs['Detail'].default_value = 6.0
    tree.links.new(mapping.outputs['Vector'], streak.inputs['Vector'])

    # Subtle macro tonal variation (keep very restrained so architectural colours stay faithful)
    tint_amp = 0.055 if kind in ('plain', 'ledge') else (0.04 if kind == 'tile' else 0.03)
    var_fac = _map_range(tree, macro.outputs['Fac'], 0.28, 0.72, 1.0 - tint_amp, 1.0 + tint_amp * 0.6)
    var_col = _mix_rgba(tree, 'MULTIPLY', 1.0, base, (0.97, 0.95, 0.91, 1.0))
    col = _mix_rgba(tree, 'MIX', _map_range(tree, var_fac, 1.0 - tint_amp, 1.0 + tint_amp * 0.6, 0.0, 1.0), base, var_col)

    # Ambient occlusion grime inside eaves, louvre bays, stair corners, and plinth junctions
    ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.75 if kind in ('plain', 'ledge', 'tile') else 0.35
    ao_pow = _map_range(tree, ao.outputs['AO'], 0.0, 1.0, 0.76 if kind != 'small' else 0.84, 1.0)
    ao_tint = _mix_rgba(tree, 'MIX', ao_pow, (0.76, 0.73, 0.68, 1.0), (1.0, 1.0, 1.0, 1.0))
    col = _mix_rgba(tree, 'MULTIPLY', 1.0, col, ao_tint)

    # Ground-contact plinth splashback darkening (lowest 0.55 m of vertical walls)
    if kind in ('plain', 'small'):
        sep = tree.nodes.new('ShaderNodeSeparateXYZ')
        tree.links.new(pos, sep.inputs['Vector'])
        plinth = _map_range(tree, sep.outputs['Z'], 0.0, 0.58, 0.86, 1.0)
        splash = _mix_rgba(tree, 'MIX', plinth, (0.78, 0.74, 0.68, 1.0), (1.0, 1.0, 1.0, 1.0))
        col = _mix_rgba(tree, 'MULTIPLY', _map_range(tree, streak.outputs['Fac'], 0.2, 0.8, 0.35, 0.85), col, splash)
    # Subtle vertical tropical rain-streak patina on spandrels/walls (verified in Photos 2 & 3 and Reel C 0:00)
    if kind in ('plain', 'ledge'):
        st_mul = _mix_rgba(tree, 'MIX', _map_range(tree, streak.outputs['Fac'], 0.35, 0.82, 0.0, 1.0),
                           (1.0, 1.0, 1.0, 1.0), (0.87, 0.85, 0.80, 1.0))
        col = _mix_rgba(tree, 'MULTIPLY', 0.45 if kind == 'plain' else 0.70, col, st_mul)

    tree.links.new(col, bsdf.inputs['Base Color'])

    # Physically based dielectric specular & roughness variation
    if kind in ('sign', 'board', 'plaque', 'sign-b'):
        set_input(bsdf, 'Metallic', 0.08 if kind in ('plaque', 'sign') else 0.0)
        set_input(bsdf, 'Specular IOR Level', 0.55)
        set_input(bsdf, 'Coat Weight', 0.28)
        set_input(bsdf, 'Coat Roughness', 0.18)
        set_input(bsdf, 'Roughness', 0.34)
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.006, height_sock=h_sock,
                        bump_strength=0.14 if h_sock else 0.02, bump_distance=0.008)
    elif kind == 'grille':
        set_input(bsdf, 'Metallic', 0.72)
        set_input(bsdf, 'Specular IOR Level', 0.58)
        rough = _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.28, 0.48)
        tree.links.new(rough, bsdf.inputs['Roughness'])
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.005, height_sock=h_sock,
                        bump_strength=0.45 if h_sock else 0.05, bump_distance=0.02)
    elif kind == 'mosaic':
        set_input(bsdf, 'Metallic', 0.05)
        set_input(bsdf, 'Specular IOR Level', 0.56)
        set_input(bsdf, 'Coat Weight', 0.32)
        set_input(bsdf, 'Coat Roughness', 0.12)
        set_input(bsdf, 'Roughness', 0.26)
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.008, height_sock=h_sock,
                        bump_strength=0.22 if h_sock else 0.04, bump_distance=0.008)
    elif kind == 'tile':
        set_input(bsdf, 'Metallic', 0.0)
        set_input(bsdf, 'Specular IOR Level', 0.52)
        rough = _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.38, 0.68)
        tree.links.new(rough, bsdf.inputs['Roughness'])
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.015, height_sock=h_sock or grain.outputs['Fac'],
                        bump_strength=0.28 if h_sock else 0.08, bump_distance=0.025)
    elif kind == 'metal':
        set_input(bsdf, 'Metallic', 0.35)
        set_input(bsdf, 'Specular IOR Level', 0.55)
        set_input(bsdf, 'Coat Weight', 0.14)
        set_input(bsdf, 'Coat Roughness', 0.28)
        rough = _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.26, 0.44)
        tree.links.new(rough, bsdf.inputs['Roughness'])
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.010, height_sock=h_sock,
                        bump_strength=0.32 if h_sock else 0.05, bump_distance=0.02)
    elif kind == 'ledge':
        set_input(bsdf, 'Metallic', 0.0)
        set_input(bsdf, 'Specular IOR Level', 0.45)
        rough = _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.62, 0.90)
        tree.links.new(rough, bsdf.inputs['Roughness'])
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.018, height_sock=h_sock or grain.outputs['Fac'],
                        bump_strength=0.22 if h_sock else 0.09, bump_distance=0.02)
    elif kind in ('louvre', 'lattice'):
        set_input(bsdf, 'Metallic', 0.0)
        set_input(bsdf, 'Specular IOR Level', 0.45)
        rough = _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.62, 0.85)
        tree.links.new(rough, bsdf.inputs['Roughness'])
        h_sock = None
        if tex_img is not None:
            bw = tree.nodes.new('ShaderNodeRGBToBW')
            tree.links.new(tex_img.outputs['Color'], bw.inputs['Color'])
            h_sock = bw.outputs['Val']
        _add_bevel_bump(tree, bsdf, bevel_radius=0.012, height_sock=h_sock,
                        bump_strength=0.42 if h_sock else 0.06, bump_distance=0.03)
    else:  # plain stucco / concrete / small trim
        set_input(bsdf, 'Metallic', 0.0)
        set_input(bsdf, 'Specular IOR Level', 0.44)
        rough = _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.66, 0.90)
        tree.links.new(rough, bsdf.inputs['Roughness'])
        _add_bevel_bump(tree, bsdf,
                        bevel_radius=0.018 if kind == 'plain' else 0.008,
                        height_sock=grain.outputs['Fac'],
                        bump_strength=0.048 if kind == 'plain' else 0.032,
                        bump_distance=0.012)


def polish_steel(mat):
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree
    geom = tree.nodes.new('ShaderNodeNewGeometry')
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 35.0
    noise.inputs['Detail'].default_value = 6.0
    tree.links.new(geom.outputs['Position'], noise.inputs['Vector'])
    set_input(bsdf, 'Metallic', 0.92)
    set_input(bsdf, 'Specular IOR Level', 0.6)
    rough = _map_range(tree, noise.outputs['Fac'], 0.25, 0.75, 0.20, 0.36)
    tree.links.new(rough, bsdf.inputs['Roughness'])
    _add_bevel_bump(tree, bsdf, bevel_radius=0.006, height_sock=noise.outputs['Fac'],
                    bump_strength=0.025, bump_distance=0.005)


def polish_glass(mat, lit=False, roof=False, storey_height=4.4, bay_width=4.0):
    """Physically plausible architectural glass; when lit=True adds procedural room depth,
    Kelvin variation, and subtle venetian-blind/ceiling-glow modulation for dusk views."""
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree
    geom = tree.nodes.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']

    # Dark architectural tinted glass with realistic Fresnel reflection & slight pane waviness
    base_col = (0.045, 0.095, 0.09, 1.0) if roof else (0.012, 0.026, 0.029, 1.0)
    set_input(bsdf, 'Base Color', base_col)
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'IOR', 1.52)
    set_input(bsdf, 'Roughness', 0.055 if roof else 0.035)
    set_input(bsdf, 'Specular IOR Level', 0.65)
    set_input(bsdf, 'Coat Weight', 0.38)
    set_input(bsdf, 'Coat Roughness', 0.015)

    wave = tree.nodes.new('ShaderNodeTexNoise')
    wave.inputs['Scale'].default_value = 0.42
    wave.inputs['Detail'].default_value = 2.0
    tree.links.new(pos, wave.inputs['Vector'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.018
    bump.inputs['Distance'].default_value = 0.02
    tree.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    if not lit:
        set_input(bsdf, 'Emission Strength', 0.0)
        return

    # --- Procedural inhabited room interior shader for evening/dusk ---
    # 1) Cell coordinates per room (bay_width x bay_width x storey_height)
    div = tree.nodes.new('ShaderNodeVectorMath')
    div.operation = 'DIVIDE'
    div.inputs[1].default_value = (bay_width, bay_width, storey_height)
    tree.links.new(pos, div.inputs[0])

    cell = tree.nodes.new('ShaderNodeVectorMath')
    cell.operation = 'FLOOR'
    tree.links.new(div.outputs['Vector'], cell.inputs[0])

    local = tree.nodes.new('ShaderNodeVectorMath')
    local.operation = 'FRACTION'
    tree.links.new(div.outputs['Vector'], local.inputs[0])

    # Per-room white noise hash (color + brightness variation)
    wn = tree.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '3D'
    tree.links.new(cell.outputs['Vector'], wn.inputs['Vector'])

    # Color temperature ramp: warm tungsten (2700K) -> soft warm white (3500K) -> classroom tube (4700K)
    kelvin = tree.nodes.new('ShaderNodeValToRGB')
    kelvin.color_ramp.elements[0].position = 0.0
    kelvin.color_ramp.elements[0].color = (1.0, 0.56, 0.22, 1.0)
    e1 = kelvin.color_ramp.elements.new(0.58)
    e1.color = (1.0, 0.78, 0.48, 1.0)
    kelvin.color_ramp.elements[2].position = 1.0
    kelvin.color_ramp.elements[2].color = (0.86, 0.93, 1.0, 1.0)
    tree.links.new(wn.outputs['Value'], kelvin.inputs['Fac'])

    # 2) Vertical interior illumination profile: bright ceiling lights, softer toward floor/sill
    sep = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(local.outputs['Vector'], sep.inputs['Vector'])
    z_grad = _map_range(tree, sep.outputs['Z'], 0.08, 0.88, 0.34, 1.08)

    # 3) Horizontal interior depth / curtain / blind banding
    z_world = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(pos, z_world.inputs['Vector'])
    blinds_mul = tree.nodes.new('ShaderNodeMath')
    blinds_mul.operation = 'MULTIPLY'
    blinds_mul.inputs[1].default_value = 34.0
    tree.links.new(z_world.outputs['Z'], blinds_mul.inputs[0])
    blinds_sin = tree.nodes.new('ShaderNodeMath')
    blinds_sin.operation = 'SINE'
    tree.links.new(blinds_mul.outputs[0], blinds_sin.inputs[0])
    blinds = _map_range(tree, blinds_sin.outputs[0], -1.0, 1.0, 0.84, 1.0)

    # Subtle soft organic room-interior shadow (furniture / wall partitions)
    room_tex = tree.nodes.new('ShaderNodeTexNoise')
    room_tex.inputs['Scale'].default_value = 0.65
    room_tex.inputs['Detail'].default_value = 3.0
    tree.links.new(pos, room_tex.inputs['Vector'])
    room_mod = _map_range(tree, room_tex.outputs['Fac'], 0.25, 0.75, 0.58, 1.15)

    # Per-room intensity variance from white-noise Color.R
    wn_sep = tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(wn.outputs['Color'], wn_sep.inputs['Color'])
    room_bright = _map_range(tree, wn_sep.outputs['Red'], 0.0, 1.0, 0.45, 1.18)

    # Combine intensity factors
    m1 = tree.nodes.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    tree.links.new(z_grad, m1.inputs[0])
    tree.links.new(blinds, m1.inputs[1])

    m2 = tree.nodes.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    tree.links.new(m1.outputs[0], m2.inputs[0])
    tree.links.new(room_mod, m2.inputs[1])

    m3 = tree.nodes.new('ShaderNodeMath')
    m3.operation = 'MULTIPLY'
    tree.links.new(m2.outputs[0], m3.inputs[0])
    tree.links.new(room_bright, m3.inputs[1])

    scale_val = tree.nodes.new('ShaderNodeValue')
    scale_val.name = 'NovNa_Emission_Scale'
    scale_val.outputs[0].default_value = 0.0

    m4 = tree.nodes.new('ShaderNodeMath')
    m4.operation = 'MULTIPLY'
    tree.links.new(m3.outputs[0], m4.inputs[0])
    tree.links.new(scale_val.outputs[0], m4.inputs[1])

    tree.links.new(kelvin.outputs['Color'], bsdf.inputs['Emission Color'])
    tree.links.new(m4.outputs[0], bsdf.inputs['Emission Strength'])


def set_glass_emission(mat, strength):
    if not mat or not mat.use_nodes:
        return
    v = mat.node_tree.nodes.get('NovNa_Emission_Scale')
    if v is not None:
        v.outputs[0].default_value = strength
    else:
        bsdf = find_bsdf(mat)
        if bsdf:
            set_input(bsdf, 'Emission Strength', strength)


def polish_courtyard_ground(mat):
    """Realistic concrete courtyard paving with expansion joints, aggregate bump,
    and subtle damp/dry roughness contrast that catches warm dusk reflections."""
    bsdf = find_bsdf(mat)
    if not bsdf:
        return
    tree = mat.node_tree
    out = find_output(mat)
    # Clear old simple noise nodes but keep BSDF + Material Output
    for n in list(tree.nodes):
        if n not in (bsdf, out):
            tree.nodes.remove(n)

    geom = tree.nodes.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']

    # 2.5 m concrete slab expansion grid (aligned square)
    brick = tree.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.0
    brick.squash = 1.0
    brick.inputs['Scale'].default_value = 0.42
    brick.inputs['Mortar Size'].default_value = 0.006
    brick.inputs['Mortar Smooth'].default_value = 0.65
    brick.inputs['Bias'].default_value = 0.0
    brick.inputs['Brick Width'].default_value = 1.0
    brick.inputs['Row Height'].default_value = 1.0
    brick.inputs['Color1'].default_value = (0.37, 0.35, 0.32, 1.0)
    brick.inputs['Color2'].default_value = (0.43, 0.40, 0.37, 1.0)
    brick.inputs['Mortar'].default_value = (0.24, 0.23, 0.20, 1.0)
    tree.links.new(pos, brick.inputs['Vector'])

    # Broad weathering & foot-traffic stains
    macro = tree.nodes.new('ShaderNodeTexNoise')
    macro.inputs['Scale'].default_value = 0.14
    macro.inputs['Detail'].default_value = 6.0
    macro.inputs['Roughness'].default_value = 0.65
    tree.links.new(pos, macro.inputs['Vector'])

    # Fine concrete aggregate grain
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 14.0
    grain.inputs['Detail'].default_value = 8.0
    grain.inputs['Roughness'].default_value = 0.7
    tree.links.new(pos, grain.inputs['Vector'])

    # AO contact darkening under steps, curbs, walls, and people's shoes
    ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.9
    ao_col = _mix_rgba(tree, 'MIX', _map_range(tree, ao.outputs['AO'], 0.0, 1.0, 0.68, 1.0),
                       (0.7, 0.68, 0.64, 1.0), (1.0, 1.0, 1.0, 1.0))

    stain_col = _mix_rgba(tree, 'MIX', _map_range(tree, macro.outputs['Fac'], 0.25, 0.78, 0.0, 1.0),
                          (0.84, 0.81, 0.77, 1.0), (1.06, 1.04, 1.01, 1.0))
    col = _mix_rgba(tree, 'MULTIPLY', 1.0, brick.outputs['Color'], stain_col)
    col = _mix_rgba(tree, 'MULTIPLY', 1.0, col, ao_col)
    tree.links.new(col, bsdf.inputs['Base Color'])

    # Subtle polished/damp specular patches so dusk lights shimmer softly on the courtyard
    rough = _map_range(tree, macro.outputs['Fac'], 0.28, 0.74, 0.44, 0.84)
    tree.links.new(rough, bsdf.inputs['Roughness'])
    set_input(bsdf, 'Specular IOR Level', 0.48)
    set_input(bsdf, 'Metallic', 0.0)

    # Combine slab joint indentation + concrete grain bump
    b_joint = tree.nodes.new('ShaderNodeBump')
    b_joint.inputs['Strength'].default_value = 0.35
    b_joint.inputs['Distance'].default_value = 0.015
    tree.links.new(brick.outputs['Fac'], b_joint.inputs['Height'])

    b_grain = tree.nodes.new('ShaderNodeBump')
    b_grain.inputs['Strength'].default_value = 0.11
    b_grain.inputs['Distance'].default_value = 0.008
    tree.links.new(grain.outputs['Fac'], b_grain.inputs['Height'])
    tree.links.new(b_joint.outputs['Normal'], b_grain.inputs['Normal'])
    tree.links.new(b_grain.outputs['Normal'], bsdf.inputs['Normal'])


def polish_foliage(mat):
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree
    geom = tree.nodes.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']
    n1 = tree.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 0.9
    n1.inputs['Detail'].default_value = 8.0
    n1.inputs['Roughness'].default_value = 0.7
    tree.links.new(pos, n1.inputs['Vector'])

    ramp = tree.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.045, 0.095, 0.032, 1.0)
    e1 = ramp.color_ramp.elements.new(0.55)
    e1.color = (0.095, 0.165, 0.055, 1.0)
    ramp.color_ramp.elements[2].position = 0.82
    ramp.color_ramp.elements[2].color = (0.165, 0.245, 0.075, 1.0)
    tree.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])

    ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 6
    ao.inputs['Distance'].default_value = 1.6
    col = _mix_rgba(tree, 'MULTIPLY', 1.0, ramp.outputs['Color'],
                    _mix_rgba(tree, 'MIX', ao.outputs['AO'], (0.55, 0.58, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0)))
    tree.links.new(col, bsdf.inputs['Base Color'])
    set_input(bsdf, 'Roughness', 0.64)
    set_input(bsdf, 'Specular IOR Level', 0.35)
    set_input(bsdf, 'Subsurface Weight', 0.22)
    set_input(bsdf, 'Subsurface Scale', 0.06)

    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.62
    bump.inputs['Distance'].default_value = 0.16
    tree.links.new(n1.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    # Smooth-shade proxy foliage meshes so canopies read organically rather than faceted icospheres
    for obj in bpy.data.objects:
        if obj.type == 'MESH' and any(s.material == mat for s in obj.material_slots):
            me = obj.data
            if len(me.polygons):
                me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
                me.update()


def polish_people(mat):
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree
    base = _base_color_source(tree, bsdf)
    ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 6
    ao.inputs['Distance'].default_value = 0.22
    col = _mix_rgba(tree, 'MULTIPLY', 1.0, base,
                    _mix_rgba(tree, 'MIX', ao.outputs['AO'], (0.76, 0.74, 0.72, 1.0), (1.0, 1.0, 1.0, 1.0)))
    tree.links.new(col, bsdf.inputs['Base Color'])
    set_input(bsdf, 'Roughness', 0.78)
    set_input(bsdf, 'Sheen Weight', 0.28)
    set_input(bsdf, 'Sheen Roughness', 0.55)
    _add_bevel_bump(tree, bsdf, bevel_radius=0.004, height_sock=None)


def setup_bloom_compositor(scene, strength=0.0, threshold=1.35, size=0.65):
    """Wire a subtle filmic bloom glare pass into the scene compositor."""
    scene.use_nodes = True
    tree = scene.node_tree
    rl = find_node(tree, 'R_LAYERS') or tree.nodes.new('CompositorNodeRLayers')
    cp = find_node(tree, 'COMPOSITE') or tree.nodes.new('CompositorNodeComposite')
    glare = tree.nodes.get('NovNa_Bloom')
    if glare is None:
        glare = tree.nodes.new('CompositorNodeGlare')
        glare.name = 'NovNa_Bloom'
        gtypes = {i.identifier for i in glare.bl_rna.properties['glare_type'].enum_items}
        glare.glare_type = 'BLOOM' if 'BLOOM' in gtypes else 'FOG_GLOW'
        glare.quality = 'HIGH'
        tree.links.new(rl.outputs['Image'], glare.inputs['Image'])
        tree.links.new(glare.outputs['Image'], cp.inputs['Image'])
    glare.mute = strength <= 0.0
    set_input(glare, 'Threshold', threshold)
    set_input(glare, 'Smoothness', 0.25)
    set_input(glare, 'Strength', strength)
    set_input(glare, 'Size', size)
    return glare


def setup_nishita_sky(world, sun_dir, elevation_deg=None, air=1.3, dust=2.1, ozone=1.2, strength=0.30):
    """Attach a Nishita sky aligned with `sun_dir` (vector pointing TOWARD the sun)."""
    world.use_nodes = True
    tree = world.node_tree
    bg = find_node(tree, 'BACKGROUND') or tree.nodes.new('ShaderNodeBackground')
    out = find_node(tree, 'OUTPUT_WORLD') or tree.nodes.new('ShaderNodeOutputWorld')
    sky = tree.nodes.get('NovNa_Nishita') or tree.nodes.new('ShaderNodeTexSky')
    sky.name = 'NovNa_Nishita'
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    v = Vector(sun_dir).normalized()
    elev = math.radians(elevation_deg) if elevation_deg is not None else math.asin(max(-0.99, min(0.99, v.z)))
    # Nishita sun_rotation = 0 puts the sun toward -Y (south); positive rotates clockwise from top
    rot = math.atan2(-v.x, -v.y)
    sky.sun_elevation = elev
    sky.sun_rotation = rot
    sky.air_density = air
    sky.dust_density = dust
    sky.ozone_density = ozone
    bg.inputs[1].default_value = strength
    tree.links.new(sky.outputs[0], bg.inputs[0])
    tree.links.new(bg.outputs[0], out.inputs[0])
    return sky, bg


def polish_building_f_scene(storey_height=4.4):
    """Apply full Cycles arch-viz look-dev polish to Building F's loaded scene."""
    for mat in bpy.data.materials:
        n = mat.name
        if n == 'plain':
            polish_architectural_material(mat, 'plain')
        elif n == 'small':
            polish_architectural_material(mat, 'small')
        elif n == 'tile':
            polish_architectural_material(mat, 'tile')
        elif n == 'ledge':
            polish_architectural_material(mat, 'ledge')
        elif n == 'metal':
            polish_architectural_material(mat, 'metal')
        elif n == 'steel':
            polish_steel(mat)
        elif n == 'glass':
            polish_glass(mat, lit=False, roof=False)
        elif n == 'glass-roof':
            polish_glass(mat, lit=False, roof=True)
        elif n == 'glass-lit':
            polish_glass(mat, lit=True, roof=False, storey_height=storey_height, bay_width=3.8)
        elif n == 'leaf':
            polish_foliage(mat)
        elif n == 'Clothing':
            polish_people(mat)
        elif n == 'city':
            polish_courtyard_ground(mat)


def polish_tarmac(mat):
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree
    base = _base_color_source(tree, bsdf)
    geom = tree.nodes.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']
    macro = tree.nodes.new('ShaderNodeTexNoise')
    macro.inputs['Scale'].default_value = 0.12
    macro.inputs['Detail'].default_value = 6.0
    tree.links.new(pos, macro.inputs['Vector'])
    grit = tree.nodes.new('ShaderNodeTexNoise')
    grit.inputs['Scale'].default_value = 42.0
    grit.inputs['Detail'].default_value = 10.0
    grit.inputs['Roughness'].default_value = 0.78
    tree.links.new(pos, grit.inputs['Vector'])
    wear = _mix_rgba(tree, 'MIX', _map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.0, 1.0),
                     (0.84, 0.84, 0.85, 1.0), (1.14, 1.13, 1.11, 1.0))
    tree.links.new(_mix_rgba(tree, 'MULTIPLY', 1.0, base, wear), bsdf.inputs['Base Color'])
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'Specular IOR Level', 0.46)
    tree.links.new(_map_range(tree, macro.outputs['Fac'], 0.25, 0.75, 0.56, 0.88), bsdf.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.18
    bump.inputs['Distance'].default_value = 0.008
    tree.links.new(grit.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


def polish_lawn(mat):
    bsdf = find_bsdf(mat)
    if not bsdf or mat.get('_novna_polished'):
        return
    mat['_novna_polished'] = True
    tree = mat.node_tree
    base = _base_color_source(tree, bsdf)
    geom = tree.nodes.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']
    patch = tree.nodes.new('ShaderNodeTexNoise')
    patch.inputs['Scale'].default_value = 0.35
    patch.inputs['Detail'].default_value = 6.0
    tree.links.new(pos, patch.inputs['Vector'])
    blade = tree.nodes.new('ShaderNodeTexNoise')
    blade.inputs['Scale'].default_value = 26.0
    blade.inputs['Detail'].default_value = 8.0
    blade.inputs['Roughness'].default_value = 0.75
    tree.links.new(pos, blade.inputs['Vector'])
    var = _mix_rgba(tree, 'MIX', _map_range(tree, patch.outputs['Fac'], 0.25, 0.75, 0.0, 1.0),
                    (0.76, 0.84, 0.68, 1.0), (1.16, 1.14, 0.88, 1.0))
    tree.links.new(_mix_rgba(tree, 'MULTIPLY', 1.0, base, var), bsdf.inputs['Base Color'])
    set_input(bsdf, 'Roughness', 0.82)
    set_input(bsdf, 'Specular IOR Level', 0.28)
    set_input(bsdf, 'Subsurface Weight', 0.15)
    set_input(bsdf, 'Subsurface Scale', 0.04)
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.32
    bump.inputs['Distance'].default_value = 0.025
    tree.links.new(blade.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


def polish_study_scene():
    """Upgrade flat study.py materials (Buildings B, J, main entrance) while preserving diffuse_color."""
    arch_main = {'stucco', 'concrete', 'stone', 'recess', 'sill', 'charcoal', 'gravel',
                 'path', 'unit', 'sign', 'trim', 'dark', 'roof', 'curb', 'white', 'ochre', 'tile', 'blue', 'deep', 'wine'}
    arch_small = {'slat', 'greenrail', 'drain', 'chalk', 'wood', 'bark'}
    metals = {'aluminium', 'silver', 'gold'}
    glass_tints = {'glass': (0.015, 0.032, 0.038, 1.0), 'sky glass': (0.045, 0.075, 0.088, 1.0),
                   'shaded glass': (0.008, 0.015, 0.019, 1.0), 'tint': (0.025, 0.048, 0.058, 1.0)}
    foliage = {'hedge', 'darkleaf', 'leaf', 'fern', 'green'}
    for mat in bpy.data.materials:
        n = mat.name.split('.')[0]
        if n in arch_main:
            polish_architectural_material(mat, 'plain')
        elif n in arch_small:
            polish_architectural_material(mat, 'small')
        elif n in metals:
            polish_steel(mat)
        elif n in glass_tints:
            polish_glass(mat, lit=False, roof=False)
            bsdf = find_bsdf(mat)
            if bsdf:
                set_input(bsdf, 'Base Color', glass_tints[n])
        elif n in ('lawn', 'grass'):
            polish_lawn(mat)
        elif n in foliage:
            polish_foliage(mat)
        elif n == 'tarmac':
            polish_tarmac(mat)
        elif n == 'Clothing':
            polish_people(mat)
