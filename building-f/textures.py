"""Surface pictures for Building F. All drawn here from noise and simple shapes; no photo is used."""
import os
import numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site', 'f')
rng = np.random.default_rng(7)


def soft(n, beta, lo=1):
    """noise that repeats without a seam; higher beta is smoother"""
    f = np.fft.fftfreq(n) * n
    r = np.hypot(*np.meshgrid(f, f))
    r[0, 0] = 1
    a = np.where(r < lo, 0, r ** -beta)
    v = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * a).real
    return (v - v.mean()) / v.std()


rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
save = lambda a, n, q: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, n), quality=q, method=6)

# roof tiles: 16 x 16 tiles of 40 cm
n, k = 1024, 64
pal = np.stack([rgb(c) for c in ('#d1987a', '#d59f81', '#cc9173', '#d9a88b', '#cf9a80', '#c78b6e')])
pick = pal[rng.choice(6, (16, 16), p=[.3, .24, .18, .1, .1, .08])] + rng.normal(0, 2.4, (16, 16, 1))
t = np.repeat(np.repeat(pick, k, 0), k, 1)
t = mix(t, rgb('#7c6456') * np.ones_like(t), (soft(n, 1.7) - .7) * .24)           # damp stains
t = mix(t, rgb('#e6c5a8') * np.ones_like(t), (soft(n, 1.3) - 1.0) * .3)            # sun bleached places
t += soft(n, .5)[..., None] * 3.2
y, x = np.mgrid[:n, :n] % k
edge = np.minimum(np.minimum(x, k - 1 - x), np.minimum(y, k - 1 - y))
t = mix(t, rgb('#a07c67') * np.ones_like(t), (edge < 2.2) * .85)
save(t, 'tile.webp', 80)

# weathered top of the concrete ledges: 4 m
n = 512
t = np.ones((n, n, 3)) * rgb('#b5afa3')
t = mix(t, rgb('#827c71') * np.ones_like(t), (soft(n, 1.9) + .9) * .3)
t = mix(t, rgb('#d6d1c6') * np.ones_like(t), (soft(n, 1.9) - 1.1) * .4)
t += soft(n, .6)[..., None] * 3.5
save(t, 'ledge.webp', 74)

# pale metal sheets: ribs every 25 cm, 2 m
n = 256
x = np.arange(n) % 32
v = np.where(x < 3, 1.05, np.where(x < 6, .86, np.where(x == 6, .93, 1.0)))
t = np.ones((n, n, 3)) * rgb('#dcddd6') * v[None, :, None]
t = mix(t, rgb('#b9b5a6') * np.ones_like(t), (soft(n, 1.4) - .5) * .3)
save(t, 'metal.webp', 80)
print({f: os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)})
