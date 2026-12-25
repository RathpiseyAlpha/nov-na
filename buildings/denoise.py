"""Take the grain out of the calculated light with Blender's own denoiser.  blender -b --factory-startup -P denoise.py -- <work folder> <name ...>      name: g-matte-day, ground-patch-evening"""
import bpy, os, sys
import numpy as np
W, *names = sys.argv[sys.argv.index('--') + 1:]
for n in names:
    f = os.path.join(W, n + '.npy'); a = np.load(f).astype(np.float32); h, w = a.shape[:2]
    sc = bpy.context.scene; sc.use_nodes = True; t = sc.node_tree; t.nodes.clear()
    im = bpy.data.images.new(n, w, h, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], 2).ravel()); im.update()
    i, d, c = t.nodes.new('CompositorNodeImage'), t.nodes.new('CompositorNodeDenoise'), t.nodes.new('CompositorNodeComposite'); i.image = im; d.use_hdr = True; t.links.new(i.outputs[0], d.inputs[0]); t.links.new(d.outputs[0], c.inputs[0])
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '32'; r.filepath = os.path.join(W, n + '.exr'); bpy.ops.render.render(write_still=True)
    q = bpy.data.images.load(r.filepath); b = np.empty(w * h * q.channels, np.float32); q.pixels.foreach_get(b); b = b.reshape(h, w, q.channels)[::-1, :, :3]
    assert b.max() > 0 and abs(b.mean() / a.mean() - 1) < .03, ('the clean picture is too different', a.mean(), b.mean())
    np.save(os.path.join(W, n + '-clean.npy'), b.astype(np.float16)); os.remove(r.filepath); print('OUT', n, 'grain', round(float(np.abs(np.diff(a, axis=1)).mean()), 4), 'to', round(float(np.abs(np.diff(b, axis=1)).mean()), 4), 'mean', round(float(a.mean()), 4), round(float(b.mean()), 4))
