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


# slats: one box of the louvred wall, 2.25 x 1.3 m, six tilted slats with a dark gap under each
h, w, k = 256, 256, 6
y = (np.arange(h) + .5) / h * k % 1                                 # 0 = top of a slat
v = np.where(y < .1, 1.0, np.where(y < .66, .96 - .16 * (y - .1) / .56, 0)); gap = np.clip((y - .66) / .06, 0, 1) * np.clip((1 - y) / .05, 0, 1)
v = np.where(y >= .66, .8, v) * (1 - gap) + .17 * gap
t = np.repeat(v[:, None], w, 1) * (1 + .035 * soft(h, w, 1.3)); save(t[..., None] * np.array([255, 253, 248]), 'louvre.webp')
# block lattice: 4 x 3 blocks with a round-cornered opening
h, w = 192, 256; Y, X = np.mgrid[:h, :w]; dx, dy = np.abs((X % 64) - 31.5) - 15, np.abs((Y % 64) - 31.5) - 15
d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - 6; t = .2 + .8 * np.clip(d / 2.2 + .5, 0, 1); joint = np.minimum(X % 64, Y % 64) < 1; t = np.where(joint, t * .86, t) * (1 + .03 * soft(h, w, 1.2))
save(t[..., None] * np.array([255, 252, 245]), 'lattice.webp')
# metal sheets, 2 m with ribs every 25 cm. Almost no stains: on a 40 m roof a stain that repeats every 2 m would show as a pattern
x = np.arange(256) % 32; v = np.where(x < 3, 1.04, np.where(x < 6, .87, np.where(x == 6, .94, 1.0)))
save((v[None, :, None] * (1 + .012 * soft(256, 256, .9))[..., None]) * np.array([219, 220, 214]), 'metal.webp')
for n in ('tile', 'ledge'):                                          # the same as on Building F
    b = open(os.path.join(HERE, '..', 'building-f', 'site', 'f', n + '.webp'), 'rb').read(); open(os.path.join(OUT, n + '.webp'), 'wb').write(b)

HTML = '''<html><meta charset=utf-8><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}body{margin:0;background:#8f2218}
div{position:absolute;inset:0;width:1408px;height:124px;box-sizing:border-box;border:7px double #e3b64a;background:linear-gradient(#a32a1d,#8a2016)}
b,i{position:absolute;left:118px;right:16px;text-align:center;color:#f0c659;font-weight:400;font-style:normal;white-space:nowrap}
b{font:41px/1.15 M;top:13px;transform:scaleX(1.55)}i{font:700 27px/1 Georgia,serif;letter-spacing:9px;bottom:9px}u{position:absolute;left:34px;top:17px;width:76px;height:76px;border-radius:50%%;background:radial-gradient(#2b7fa8 0 38%%,#f3f1e8 39%% 60%%,#2b6f95 61%%)}</style>
<div><u></u><b lang=km>វិទ្យាស្ថានបច្ចេកវិទ្យាកម្ពុជា</b><i>INSTITUT DE TECHNOLOGIE DU CAMBODGE</i></div></html>'''
BOARD = '''<html><meta charset=utf-8><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}body{margin:0;background:#f4f5f3}
div{width:1040px;height:200px;box-sizing:border-box;border:6px solid #dfe2e0;font:86px/182px M;text-align:center;color:#1d2a30;white-space:nowrap;letter-spacing:6px}</style><div lang=km>សាលសហសិក្សា</div></html>'''
if sys.argv[1:2] == ['board']:                                       # only the white board on the road side of G:  python textures.py board <font.ttf>
    sys.path.insert(0, os.path.join(HERE, '..', 'app', 'tools')); from cdp import Page
    p = Page('about:blank', 1040, 200); tmp = os.path.join(OUT, 'board.html'); open(tmp, 'w', encoding='utf-8').write(BOARD % base64.b64encode(open(sys.argv[2], 'rb').read()).decode()); p.goto('file:///' + tmp.replace('\\', '/'), 1.5)
    im = Image.open(io.BytesIO(base64.b64decode(p.call('Page.captureScreenshot', format='png')['data']))).convert('RGB'); p.close(); os.remove(tmp); im.resize((520, 100), 3).save(os.path.join(OUT, 'board.webp'), quality=88, method=6); print('board', im.size); sys.exit()
if len(sys.argv) > 1:
    sys.path.insert(0, os.path.join(HERE, '..', 'app', 'tools')); from cdp import Page
    p = Page('about:blank', 1408, 124); font = base64.b64encode(open(sys.argv[1], 'rb').read()).decode(); tmp = os.path.join(OUT, 'sign.html'); open(tmp, 'w', encoding='utf-8').write(HTML % font); p.goto('file:///' + tmp.replace('\\', '/'), 1.5)
    im = Image.open(io.BytesIO(base64.b64decode(p.call('Page.captureScreenshot', format='png')['data']))).convert('RGB'); p.close(); os.remove(tmp); im.resize((1024, 90), 3).save(os.path.join(OUT, 'sign.webp'), quality=88, method=6); print('sign', im.size)
