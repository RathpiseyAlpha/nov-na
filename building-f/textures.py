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


def normal_map(height, strength=2.0):
    """Build a seamless tangent-space normal map (OpenGL +Y up) from a 2D height field."""
    h = height.astype(np.float32)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1) * 255.0


# roof tiles: 16 x 16 tiles of 40 cm
n, k = 1024, 64
pal = np.stack([rgb(c) for c in ('#d1987a', '#d59f81', '#cc9173', '#d9a88b', '#cf9a80', '#c78b6e')])
pick = pal[rng.choice(6, (16, 16), p=[.3, .24, .18, .1, .1, .08])] + rng.normal(0, 2.4, (16, 16, 1))
t = np.repeat(np.repeat(pick, k, 0), k, 1)
t = mix(t, rgb('#7c6456') * np.ones_like(t), (soft(n, 1.7) - .7) * .24)           # damp stains
t = mix(t, rgb('#e6c5a8') * np.ones_like(t), (soft(n, 1.3) - 1.0) * .3)            # sun bleached places
grain_tile = soft(n, .5)
t += grain_tile[..., None] * 3.2
y, x = np.mgrid[:n, :n] % k
edge = np.minimum(np.minimum(x, k - 1 - x), np.minimum(y, k - 1 - y))
t = mix(t, rgb('#a07c67') * np.ones_like(t), (edge < 2.2) * .85)
save(t, 'tile.webp', 80)
# tile height: bevelled clay tiles separated by recessed mortar joints + subtle per-tile tilt/grain (512 px keeps web payload lean)
h_tile = np.clip((edge - 1.2) / 3.2, 0.0, 1.0) + grain_tile * 0.035 + soft(n, 1.4) * 0.04
Image.fromarray(np.clip(normal_map(h_tile, strength=2.6), 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'tile-n.webp'), quality=80, method=6)

# weathered top of the concrete ledges: 4 m
n = 512
t = np.ones((n, n, 3)) * rgb('#b5afa3')
ledge_macro = soft(n, 1.9)
ledge_fine = soft(n, .6)
t = mix(t, rgb('#827c71') * np.ones_like(t), (ledge_macro + .9) * .3)
t = mix(t, rgb('#d6d1c6') * np.ones_like(t), (soft(n, 1.9) - 1.1) * .4)
t += ledge_fine[..., None] * 3.5
save(t, 'ledge.webp', 74)
Image.fromarray(np.clip(normal_map(ledge_macro * 0.14 + ledge_fine * 0.08, strength=2.0), 0, 255).astype(np.uint8)).resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, 'ledge-n.webp'), quality=78, method=6)

# pale metal sheets: ribs every 25 cm, 2 m
n = 256
x = np.arange(n) % 32
v = np.where(x < 3, 1.05, np.where(x < 6, .86, np.where(x == 6, .93, 1.0)))
t = np.ones((n, n, 3)) * rgb('#dcddd6') * v[None, :, None]
t = mix(t, rgb('#b9b5a6') * np.ones_like(t), (soft(n, 1.4) - .5) * .3)
save(t, 'metal.webp', 80)
rib_h = np.where(x < 2, 1.0, np.where(x < 4, 1.0 - (x - 1) * 0.45, np.where(x > 30, 0.55, 0.0)))
h_metal = np.repeat(rib_h[None, :], n, axis=0) + soft(n, 1.1) * 0.025
save(normal_map(h_metal, strength=3.2), 'metal-n.webp', 82)
print({f: os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)})
