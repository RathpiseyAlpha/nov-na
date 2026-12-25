"""Build the local ground-only index and an independent review queue."""
from collections import defaultdict
from hashlib import sha256
from html import escape
from pathlib import Path

from PIL import Image

from collect import HERE, OUT, INDEX, read, write


def classify(manifest, reviews, targets):
    groups = defaultdict(list)
    seen = {}
    for url, entry in manifest.items():
        digest = Path(entry['file']).stem
        if digest in seen:
            continue
        info = reviews.get(digest, {})
        key = info.get('target', 'pending')
        if key not in targets and key not in ('pending', 'exclude'):
            raise ValueError(f'Unknown target {key}')
        seen[digest] = record = dict(**entry, **info, url=url, sha256=digest)
        if key != 'exclude':
            for other, prev in seen.items():
                if other != digest and (int(prev['dhash'], 16) ^ int(entry['dhash'], 16)).bit_count() <= 5:
                    record['similar'] = other
                    break
            groups[key].append(record)
    return groups


def figure(photo):
    image = escape(photo['file'])
    name = escape(photo.get('view', 'Review this candidate'))
    text = escape(photo.get('note', ''))
    w, h = photo['size']
    extra = ''
    if 'similar' in photo:
        extra = ' · Check similarity to ' + photo['similar'][:12]
    if 'target' not in photo:
        extra += '<code>' + photo['sha256'] + '</code>'
    if photo.get('camera') and (OUT / (photo['camera']+'.png')).exists():
        extra += f'<a class="render" href="{escape(photo["camera"])}.png">Open Blender view</a>'
    date = escape(photo.get('date_original', ''))
    return f"""<figure>
      <a href="{image}"><img alt="{name}" src="{image}"></a>
      <figcaption><strong>{name}</strong>{text}
      <small>{w} × {h} {date} {extra}</small>
      <a href="{escape(photo['page'])}">{escape(photo['source'])}</a></figcaption>
    </figure>"""


def comparison(photo):
    return f"""
    <section class="comparison">
      <div class="split" style="--cut:56%">
        <img src="courtyard.png" alt="Clay render of the courtyard">
        <img class="photo" src="{escape(photo['file'])}" alt="Historical courtyard photograph">
        <div class="divider"></div>
        <span>Photo</span><span>Blender</span>
        <input aria-label="Percentage of photo visible" type="range" min="0" max="100" value="56"
          oninput="this.parentNode.style.setProperty('--cut', this.value + '%')">
      </div>
      <div>
        <h2>Building F</h2><h3>South courtyard</h3>
        <p>Drag across the image or use the arrow keys. The balcony corner guides the camera match. The fit is approximate.</p>
        <p>Compare the two upper walkways on the right, then look left for the stair opening, low steps and horizontal vents.</p>
        <a href="{escape(photo['file'])}">Full photo</a> &nbsp; <a href="courtyard.png">Clay render</a>
        <p><a href="{escape(photo['page'])}">{escape(photo['source'])}</a></p>
      </div>
    </section>"""


def scale_check(photos):
    # Pixel coordinates are specific to these two reviewed originals.
    ids = ('25ef72f29aad4b5fa632b99487043e58ab1a2da929841d29f400adb7358d9fd3',
           'a37306bc14cbf243cf46e3d1b52b854e58526e190f6d5350e9d03baa1cc72d20')
    files = {p['sha256']: p['file'] for p in photos if p['target'] == 'F'}
    if not all(key in files for key in ids):
        return ''
    html = (HERE / 'scale-check.html').read_text(encoding='utf-8')
    for key, tag in zip(ids, ('PP4', 'PP6')):
        html = html.replace('{' + tag + '}', escape(files[key]))
    (OUT / 'scale-check.html').write_text(html, encoding='utf-8')
    return '<a href="scale-check.html">Estimate height from the courtyard walker</a>'


def comparisons(photos, check):
    views = ['courtyard', 'front', 'wing', 'overview', 'dusk', 'scale']
    for version in ('before', 'after'):
        if not all((OUT / version / (v+'-cycles.png')).exists() for v in views):
            return False
    html = (HERE / 'building-f.html').read_text(encoding='utf-8')
    if all((OUT/'after'/(name+'-cycles.png')).exists() for name in ('elevation', 'detail')):
        (OUT/'height.html').write_bytes((HERE/'height.html').read_bytes())
        html = html.replace('<!--height-->', '<a href="height.html">Check heights against a 1.70 m person</a> ' + check)
    for key in ('courtyard', 'wing', 'west'):
        photo = next((p for p in photos if p.get('camera') == key), None)
        link = ''
        if photo:
            link = (f'<a href="{escape(photo["file"])}">{escape(photo["view"])}</a>'
                    f' · <a href="{escape(photo["page"])}">Source</a>')
            if key == 'courtyard':
                html = html.replace('<!--reference-->', f'<button data-view="reference" data-photo="{escape(photo["file"])}" aria-pressed="false">Photo match</button>')
        html = html.replace('<!--'+key+'-->', link)
    (OUT / 'building-f.html').write_text(html, encoding='utf-8')
    return True


def build():
    buildings = read(HERE.parent / 'app/places/itc/campus.json')['buildings']
    names = {b['id']: b['name'] for b in buildings if b['name']}
    names['sign'] = 'Entrance signs'
    reviews = read(HERE / 'review.json')
    groups = classify(read(INDEX), reviews, names)
    accepted = []
    for key, photos in groups.items():
        for photo in photos:
            path = OUT / photo['file']
            if sha256(path.read_bytes()).hexdigest() != photo['sha256']:
                raise ValueError(f'Changed file {path}. Run collect.py --refresh')
            with Image.open(path) as im:
                date = im.getexif().get_ifd(34665).get(36867)
                if date:
                    photo['date_original'] = str(date)[:10].replace(':', '-')
            if key in names:
                accepted.append(photo)
    write(OUT / 'ground.json', accepted)
    template = (HERE / 'gallery.html').read_text(encoding='utf-8')

    def save(filename, content):
        (OUT / filename).write_text(template.replace('<!--content-->', content), encoding='utf-8')

    def grid(photos):
        return '<div class="grid">' + ''.join(map(figure, photos)) + '</div>'

    pending = groups.get('pending', [])
    save('queue.html', '<h1>Awaiting review</h1><a href="index.html">Ground photos</a>' +
         (grid(pending) if pending else '<p>All candidates reviewed.</p>'))
    page = '<h1>ITC from the ground</h1>'
    pair = next((p for p in accepted if p.get('camera') == 'courtyard'), None)
    check = scale_check(accepted)
    if check:
        page += f'<p>{check}</p>'
    if comparisons(accepted, check):
        page += '<p><a href="building-f.html">Compare Building F before and after</a></p>'
    if pair and (OUT / 'courtyard.png').exists():
        page += comparison(pair)
    page += f'<h2>{len(accepted)} ground photos</h2><p>Open a photo at its original size. Dates beside dimensions come from camera metadata. Source dates can differ. Building labels are visual identifications.</p>'
    missing = []
    for key in dict.fromkeys(['F', *names]):
        if groups.get(key):
            page += f'<h3>{escape(names[key])}</h3>' + grid(groups[key])
        elif key != 'sign':
            missing.append(key)
    if missing:
        page += '<p>Still missing ground views for ' + ', '.join(missing) + '.</p>'
    renders = [row[0] for row in read(HERE / 'ground-cameras.json') if (OUT / (row[0]+'.png')).exists()]
    if renders:
        page += '<h2>Building F in Blender</h2><p>Isolated geometry from a height of 1.6 m. Camera positions are estimates.</p><div class="grid">'
        for name in renders:
            page += f'<a href="{name}.png"><img src="{name}.png" alt="">{name.capitalize()}</a>'
        page += '</div>'
    page += f'<footer>Local reference only · <a href="queue.html">{len(pending)} awaiting review</a></footer>'
    save('index.html', page)
    print(OUT / 'index.html', {key: len(items) for key, items in groups.items()})


if __name__ == '__main__':
    build()
