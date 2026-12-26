"""Take the grain out of the calculated light with Blender's own OIDN denoiser, guided by baked normals when available.
  blender -b --factory-startup -P denoise.py -- <work folder> <name ...>      name: g-matte-day, ground-patch-evening"""
import bpy, os, sys
import numpy as np
W, *names = sys.argv[sys.argv.index('--') + 1:]


def _load_linear_image(name, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Linear Rec.709'
    im.pixels.foreach_set(np.concatenate([arr[::-1], np.ones((h, w, 1), np.float32)], 2).ravel())
    im.update()
    return im


for n in names:
    f = os.path.join(W, n + '.npy'); a = np.load(f).astype(np.float32); h, w = a.shape[:2]
    # Normal pass is shared across day/evening for the same object (e.g. a-matte-normal.npy)
    base = n.rsplit('-', 1)[0]
    nf = os.path.join(W, base + '-normal.npy')
    sc = bpy.context.scene; sc.use_nodes = True; t = sc.node_tree; t.nodes.clear()
    im = _load_linear_image(n, a)
    i, d, c = t.nodes.new('CompositorNodeImage'), t.nodes.new('CompositorNodeDenoise'), t.nodes.new('CompositorNodeComposite')
    i.image = im; d.use_hdr = True
    if 'ACCURATE' in {e.identifier for e in d.bl_rna.properties['prefilter'].enum_items}:
        d.prefilter = 'ACCURATE'
    t.links.new(i.outputs[0], d.inputs['Image'])
    if os.path.exists(nf):
        na = np.load(nf).astype(np.float32)
        if na.shape[:2] == (h, w):
            inorm = t.nodes.new('CompositorNodeImage')
            inorm.image = _load_linear_image(base + '-normal', na)
            t.links.new(inorm.outputs[0], d.inputs['Normal'])
    t.links.new(d.outputs[0], c.inputs[0])
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '32'; r.filepath = os.path.join(W, n + '.exr'); bpy.ops.render.render(write_still=True)
    q = bpy.data.images.load(r.filepath); b = np.empty(w * h * q.channels, np.float32); q.pixels.foreach_get(b); b = b.reshape(h, w, q.channels)[::-1, :, :3]
    assert b.max() > 0 and abs(b.mean() / a.mean() - 1) < .03, ('the clean picture is too different', a.mean(), b.mean())
    np.save(os.path.join(W, n + '-clean.npy'), b.astype(np.float16)); os.remove(r.filepath); print('OUT', n, 'normal-guided' if os.path.exists(nf) else 'image-only', 'grain', round(float(np.abs(np.diff(a, axis=1)).mean()), 4), 'to', round(float(np.abs(np.diff(b, axis=1)).mean()), 4), 'mean', round(float(a.mean()), 4), round(float(b.mean()), 4))
