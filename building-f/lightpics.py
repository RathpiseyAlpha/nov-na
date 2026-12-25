"""Turn the calculated light into web pictures: python lightpics.py <work folder>"""
import os, sys
import numpy as np
from PIL import Image
W = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site', 'f'); SCALE = dict(day=1.5, evening=2.0)
for n in ('day', 'evening'):
    for o, name in (('matte', 'light'), ('ground-patch', 'ground')):
        f = os.path.join(W, f'{o}-{n}.npy')
        if not os.path.exists(f): continue
        a = np.load(f).astype(np.float32) / SCALE[n]; print(name, n, a.shape, 'brightest 99.9%', np.percentile(a, 99.9).round(2), 'over 1:', round(float((a > 1).mean()), 5)); a = np.clip(a, 0, 1)
        s = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055); im = Image.fromarray(np.round(s * 255).astype(np.uint8))
        for k, tag in ((1, ''), (2, '-small')) if name == 'light' else ((1, ''),):
            q = im.resize((im.width // k, im.height // k), Image.BOX) if k > 1 else im; p = os.path.join(OUT, f'{name}-{n}{tag}.webp'); q.save(p, quality=86, method=5); print(p.split('\\')[-1], q.size, os.path.getsize(p) // 1024, 'KB')
