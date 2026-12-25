"""Take the pictures of a place (its card and its opening screen) from its own 3D model.
  python tools/serve.py 8795     (in another window)
  python tools/pictures.py [name ...]
Writes places/itc/pictures/*.webp and hero.json (where the blue line and the labels go, in percent of the picture)."""
import io, json, os, sys, time, base64
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.environ.get('CDP_DIR', HERE))
from cdp import Page
from PIL import Image
OUT = os.path.join(HERE, '..', 'places', 'itc', 'pictures')
WIDE, TALL = dict(w=1600, h=900, pad=dict(l=620), view=[62, 2, 500, .98, .95]), dict(w=780, h=900, pad=dict(t=150), view=[52, 2, 700, 1.36, .74])
SHOTS = {                                              # name: (what to show, scale, both lights?)
    'hero-wide': (dict(WIDE, **{'from': 'main', 'to': 'F'}), 1.35, True), 'hero-tall': (dict(TALL, **{'from': 'main', 'to': 'F'}), 1.3, True),
    'card': (dict(w=1200, h=800, view=[-8, 0, 610, -.36, .84]), 1, True),
}
want = sys.argv[1:] or list(SHOTS)
p = Page('about:blank', 1600, 900); p.call('Emulation.setFocusEmulationEnabled', enabled=True); time.sleep(.6); p.goto('http://127.0.0.1:%s/tools/pictures.html' % os.environ.get('PORT', '8795'), .5)
for _ in range(100):
    if p.js("return document.documentElement.dataset.ready"): break
    time.sleep(.3)
f = os.path.join(OUT, 'hero.json'); hero = json.load(open(f)) if os.path.exists(f) else {}
for n in want:
    o, k, lights = SHOTS[n]
    for light in ('day', 'evening') if lights is True else (lights,):
        p.call('Emulation.setDeviceMetricsOverride', width=o['w'], height=o['h'], deviceScaleFactor=k, mobile=False)
        r = p.js('return await shoot(%s)' % json.dumps(dict(o, light=light)))
        png = p.call('Page.captureScreenshot', format='png')['data']; im = Image.open(io.BytesIO(base64.b64decode(png))).convert('RGB')
        q = os.path.join(OUT, f'{n}-{light}.webp'); im.save(q, quality=80, method=6); print(os.path.basename(q), im.size, os.path.getsize(q) // 1024, 'KB')
    if n.startswith('hero'): hero[n[5:]] = dict(size=[o['w'], o['h']], line=[[round(x, 1), round(y, 1)] for x, y in r['route']], start=r['route'][0], goal=r['top'], metres=r['metres'], to=o['to'], view=o['view'])
json.dump(hero, open(f, 'w'), separators=(',', ':')); p.close()
