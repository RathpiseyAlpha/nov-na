"""Turn the calculated light into web pictures.  python lightpics.py <work folder>
Writes app/places/itc/<a|b|g|i|j>/light-<day|evening>[-small].webp and app/places/itc/ground/<day|evening>[-small].webp"""
import os, sys
import numpy as np
from PIL import Image
W = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'places', 'itc'); SCALE = dict(day=1.5, evening=2.0)
for n in ('day', 'evening'):
    for o, name in (('a-matte', 'a/light'), ('g-matte', 'g/light'), ('i-matte', 'i/light'), ('b-matte', 'b/light'), ('j-matte', 'j/light'), ('e-matte', 'e/light'), ('ground-patch', 'ground/ground')):
        f = os.path.join(W, f'{o}-{n}-clean.npy')
        if not os.path.exists(f): print('missing', f); continue
        a = np.load(f).astype(np.float32) / SCALE[n]; print(name, n, a.shape, 'over 1:', round(float((a > 1).mean()), 5)); a = np.clip(a, 0, 1)
        s = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055); im = Image.fromarray(np.round(s * 255).astype(np.uint8))
        for k, tag in ((1, ''), (2, '-small')):
            q = im.resize((im.width // k, im.height // k), Image.BOX) if k > 1 else im; p = os.path.join(OUT, f'{name}-{n}{tag}.webp'); os.makedirs(os.path.dirname(p), exist_ok=True); q.save(p, quality=84, method=5); print(' ', os.path.basename(p), q.size, os.path.getsize(p) // 1024, 'KB')
