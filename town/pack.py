"""python pack.py <folder with the renders>   Writes app/pictures/*.webp and scene.json (line and labels, in percent of the picture)."""
import json, os, sys
from PIL import Image
S, O = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'pictures'); os.makedirs(O, exist_ok=True)
for f in sorted(os.listdir(S)):
    n = f[:-4]
    if not f.endswith('.png') or not (n.startswith('hero') or n in ('step-1-evening', 'step-2-evening', 'step-3-evening')): continue
    q = os.path.join(O, n + '.webp'); im = Image.open(os.path.join(S, f)).convert('RGB'); im.save(q, quality=82, method=6); print(n, im.size, os.path.getsize(q) // 1024, 'KB')
m = json.load(open(os.path.join(S, 'meta.json'))); json.dump({k[5:]: m[k] for k in ('hero-wide', 'hero-tall')}, open(os.path.join(O, 'scene.json'), 'w'), separators=(',', ':'))
