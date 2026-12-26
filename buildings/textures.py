"""Surface pictures that A, G and I share. All drawn here; no photo is used.  python textures.py
The name over the entrance of Building A is written by Chrome, because Khmer letters need real text shaping (font: Moul, Open Font License)."""
import base64, io, os, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'surfaces'); rng = np.random.default_rng(5)


def soft(n, m, beta):
    fy, fx = np.fft.fftfreq(n) * n, np.fft.fftfreq(m) * m; r = np.hypot(*np.meshgrid(fx, fy)); r[0, 0] = 1
    v = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, m))) * r ** -beta).real; return (v - v.mean()) / v.std()


def save(a, n, q=82): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, n), quality=q, method=6); print(n, os.path.getsize(os.path.join(OUT, n)) // 1024, 'KB')


def normal_map(height, strength=2.4):
    """Build a seamless tangent-space normal map (OpenGL +Y up) from a 2D height field."""
    h = height.astype(np.float32)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1) * 255.0


# slats: one box of the louvred wall, 2.25 x 1.3 m, six tilted slats with a dark gap under each
h, w, k = 256, 256, 6
y = (np.arange(h) + .5) / h * k % 1                                 # 0 = top of a slat
v = np.where(y < .1, 1.0, np.where(y < .66, .96 - .16 * (y - .1) / .56, 0)); gap = np.clip((y - .66) / .06, 0, 1) * np.clip((1 - y) / .05, 0, 1)
v = np.where(y >= .66, .8, v) * (1 - gap) + .17 * gap
louvre_grain = soft(h, w, 1.3)
t = np.repeat(v[:, None], w, 1) * (1 + .035 * louvre_grain); save(t[..., None] * np.array([255, 253, 248]), 'louvre.webp')
# tilted slat height field (outward slope across each blade, deep recess in gap)
slat_h = np.where(y < .66, 0.35 + 0.65 * (y / .66), 0.0) * (1.0 - gap)
save(normal_map(np.repeat(slat_h[:, None], w, 1) + louvre_grain * 0.02, strength=3.4), 'louvre-n.webp', 82)
# block lattice: 4 x 3 blocks with a round-cornered opening
h, w = 192, 256; Y, X = np.mgrid[:h, :w]; dx, dy = np.abs((X % 64) - 31.5) - 15, np.abs((Y % 64) - 31.5) - 15
d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - 6; t = .2 + .8 * np.clip(d / 2.2 + .5, 0, 1); joint = np.minimum(X % 64, Y % 64) < 1; lat_grain = soft(h, w, 1.2); t = np.where(joint, t * .86, t) * (1 + .03 * lat_grain)
save(t[..., None] * np.array([255, 252, 245]), 'lattice.webp')
h_lat = np.clip(d / 3.5 + 0.5, 0.0, 1.0) - joint.astype(np.float32) * 0.25 + lat_grain * 0.02
save(normal_map(h_lat, strength=3.2), 'lattice-n.webp', 82)
# metal sheets, 2 m with ribs every 25 cm. Almost no stains: on a 40 m roof a stain that repeats every 2 m would show as a pattern
x = np.arange(256) % 32; v = np.where(x < 3, 1.04, np.where(x < 6, .87, np.where(x == 6, .94, 1.0)))
save((v[None, :, None] * (1 + .012 * soft(256, 256, .9))[..., None]) * np.array([219, 220, 214]), 'metal.webp')
rib_h = np.where(x < 2, 1.0, np.where(x < 4, 1.0 - (x - 1) * 0.45, np.where(x > 30, 0.55, 0.0)))
save(normal_map(np.repeat(rib_h[None, :], 256, axis=0) + soft(256, 256, 1.1) * 0.02, strength=3.2), 'metal-n.webp', 82)
# charcoal mosaic column tiles (Building A open hall, verified in Reel 1 3:21-3:31): 12x12 grid w/ subtle red/ochre/blue/white accents
mh, mw, mk = 256, 256, 16
mrng = np.random.default_rng(19)
mbase = np.full((16, 16, 3), np.array([56., 59., 63.])) + mrng.normal(0, 6.0, (16, 16, 1))
accents = [np.array([152., 46., 38.]), np.array([186., 138., 54.]), np.array([62., 118., 158.]), np.array([216., 214., 208.])]
for _ in range(28):
    r0, c0 = int(mrng.integers(0, 16)), int(mrng.integers(0, 16))
    mbase[r0, c0] = accents[int(mrng.integers(0, len(accents)))]
mt = np.repeat(np.repeat(mbase, mk, 0), mk, 1)
my, mx = np.mgrid[:mh, :mw] % mk
mgrout = (mx < 1) | (my < 1)
mt = np.where(mgrout[..., None], np.array([34., 36., 39.]), mt)
save(mt, 'mosaic.webp', 84)
# expanding silver diamond-mesh accordion grille (Building E ground & east end balcony, Photo 3)
gh, gw = 256, 256
gy, gx = np.mgrid[:gh, :gw]
vbar = (gx % 32) < 4
diag1 = np.abs(((gx * 2 + gy) % 64) - 32) < 3
diag2 = np.abs(((gx * 2 - gy) % 64) - 32) < 3
mesh_mask = vbar | diag1 | diag2
gcol = np.where(mesh_mask[..., None], np.array([184., 182., 174.]), np.array([38., 46., 44.])) * (1 + .02 * soft(gh, gw, 1.1))[..., None]
save(gcol, 'grille.webp', 82)
save(normal_map(mesh_mask.astype(np.float32), strength=3.0), 'grille-n.webp', 82)
for n in ('tile', 'ledge', 'tile-n', 'ledge-n'):                     # the same as on Building F
    src = os.path.join(HERE, '..', 'building-f', 'site', 'f', n + '.webp')
    if os.path.exists(src):
        b = open(src, 'rb').read(); open(os.path.join(OUT, n + '.webp'), 'wb').write(b)

HTML = '''<html><meta charset=utf-8><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}body{margin:0;background:#8f2218}
div{position:absolute;inset:0;width:1408px;height:124px;box-sizing:border-box;border:7px double #e3b64a;background:linear-gradient(#a32a1d,#8a2016)}
b,i{position:absolute;left:118px;right:16px;text-align:center;color:#f0c659;font-weight:400;font-style:normal;white-space:nowrap}
b{font:41px/1.15 M;top:13px;transform:scaleX(1.55)}i{font:700 27px/1 Georgia,serif;letter-spacing:9px;bottom:9px}u{position:absolute;left:34px;top:17px;width:76px;height:76px;border-radius:50%%;background:radial-gradient(#2b7fa8 0 38%%,#f3f1e8 39%% 60%%,#2b6f95 61%%)}</style>
<div><u></u><b lang=km>វិទ្យាស្ថានបច្ចេកវិទ្យាកម្ពុជា</b><i>INSTITUT DE TECHNOLOGIE DU CAMBODGE</i></div></html>'''

# Building G white upper fascia board: raised 3D royal/cobalt-blue Khmer lettering (Photo 1)
BOARD = '''<html><meta charset=utf-8><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}body{margin:0;background:#f4f5f3}
div{width:1180px;height:220px;box-sizing:border-box;border:8px solid #d7dbd9;box-shadow:inset 0 0 0 3px #fbfbfa;background:linear-gradient(#f8f9f7,#eaedea);
font:88px/200px M;text-align:center;color:#244c98;white-space:nowrap;letter-spacing:10px;text-shadow:4px 5px 4px rgba(16,32,68,.38),-1px -1px 0 rgba(190,214,255,.65)}</style><div lang=km>សាលសហសិក្សា</div></html>'''

# Building G maroon-crimson & gold plaque over middle door (Photo 1 + campus.json)
PLAQUE = '''<html><meta charset=utf-8><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}body{margin:0;background:#591410}
.box{position:relative;width:1120px;height:288px;box-sizing:border-box;background:linear-gradient(180deg,#6e1b14 0%%,#57130f 55%%,#4a0f0c 100%%);
border:8px solid #b5842e;box-shadow:inset 0 0 0 4px #4a0f0c,inset 0 0 0 7px #e0b34c;display:flex;flex-direction:column;justify-content:center;align-items:center;padding:12px 24px}
.l1{font:46px/1.35 M;color:#f3cb60;letter-spacing:3px;text-shadow:2px 2px 3px rgba(25,5,4,.65);margin-bottom:6px}
.l2{font:42px/1.35 M;color:#f3cb60;letter-spacing:1.5px;text-shadow:2px 2px 3px rgba(25,5,4,.65);white-space:nowrap}</style>
<div class=box><div class=l1 lang=km>សាលសហសិក្សា</div><div class=l2 lang=km>សម្តេចអគ្គមហាសេនាបតីតេជោ ហ៊ុន សែន</div></div></html>'''

# Building B navy-blue & gold e-Learning Center sign (Photo 2)
SIGN_B = '''<html><meta charset=utf-8><style>body{margin:0;background:#102a5e}
.box{width:960px;height:260px;box-sizing:border-box;background:linear-gradient(180deg,#153573,#0d2452);border:7px solid #cfa042;
box-shadow:inset 0 0 0 4px #0e2450,inset 0 0 0 6px #e5be62;display:flex;flex-direction:column;justify-content:center;align-items:center;font-family:'Segoe UI',Arial,sans-serif;color:#dde6f2}
.l1{font-size:74px;font-weight:700;letter-spacing:1.5px;line-height:1.15;text-shadow:2px 2px 3px rgba(0,0,0,.45)}
.l2{font-size:52px;font-weight:600;letter-spacing:1px;line-height:1.25;margin-top:8px;color:#cfdbe9}</style>
<div class=box><div class=l1>e-Learning Center</div><div class=l2>Multimedia Studio</div></div></html>'''


def _render_html(html, w, h, out_name, out_size):
    sys.path.insert(0, os.path.join(HERE, '..', 'app', 'tools')); from cdp import Page
    p = Page('about:blank', w, h); tmp = os.path.join(OUT, '_tmp_' + out_name + '.html')
    open(tmp, 'w', encoding='utf-8').write(html); p.goto('file:///' + tmp.replace('\\', '/'), 1.2)
    im = Image.open(io.BytesIO(base64.b64decode(p.call('Page.captureScreenshot', format='png')['data']))).convert('RGB')
    p.close(); os.remove(tmp)
    im.resize(out_size, Image.LANCZOS).save(os.path.join(OUT, out_name), quality=88, method=6)
    print(out_name, out_size, os.path.getsize(os.path.join(OUT, out_name)) // 1024, 'KB')


def _sync_app():
    APP_SURF = os.path.join(HERE, '..', 'app', 'places', 'itc', 'surfaces')
    os.makedirs(APP_SURF, exist_ok=True)
    for n in ('tile', 'ledge', 'metal', 'louvre', 'lattice', 'mosaic', 'grille', 'board', 'plaque', 'sign', 'sign-b',
              'tile-n', 'ledge-n', 'metal-n', 'louvre-n', 'lattice-n', 'grille-n'):
        src = os.path.join(OUT, n + '.webp')
        if os.path.exists(src):
            open(os.path.join(APP_SURF, n + '.webp'), 'wb').write(open(src, 'rb').read())


if sys.argv[1:2] == ['signs']:                                       # render Building G board, G plaque, and B sign: python textures.py signs <KhmerOSmuol.ttf>
    font = base64.b64encode(open(sys.argv[2], 'rb').read()).decode()
    _render_html(BOARD % font, 1180, 220, 'board.webp', (640, 120))
    _render_html(PLAQUE % font, 1120, 288, 'plaque.webp', (768, 198))
    _render_html(SIGN_B, 960, 260, 'sign-b.webp', (512, 138))
    _sync_app(); sys.exit()
if sys.argv[1:2] == ['board']:
    font = base64.b64encode(open(sys.argv[2], 'rb').read()).decode()
    _render_html(BOARD % font, 1180, 220, 'board.webp', (640, 120))
    _sync_app(); sys.exit()
if len(sys.argv) > 1:
    font = base64.b64encode(open(sys.argv[1], 'rb').read()).decode()
    _render_html(HTML % font, 1408, 124, 'sign.webp', (1024, 90))
_sync_app()
