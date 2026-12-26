"""Write places/index.json, the only list the front page reads.
  python tools/build_places.py
A place is a folder in places/ with place.json (names, city, kind, credit), campus.json (the map) and pictures/. A new place needs no change in the code.
Only names that are in campus.json can be searched, so nothing planned or invented gets in."""
import json, os, re
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'places'); out = []
load = lambda *a: json.load(open(os.path.join(P, *a), encoding='utf-8'))
for d in sorted(os.listdir(P)):
    if not os.path.exists(os.path.join(P, d, 'place.json')): continue
    assert re.fullmatch('[a-z0-9]+', d), f'{d}: a folder name may only have small letters and digits, because it is the address of the place'
    r, c = load(d, 'place.json'), load(d, 'campus.json'); find = []
    for b in c['buildings']:
        if b['name']: find.append(dict(id=b['id'], kind='food' if b['id'][0] == 'M' else 'building', letter=b.get('letter', b['id']), en=b['name'], km=b.get('km', ''), sub=b.get('sub', '')))
    for s in c['places']: find.append(dict(id=s['id'], kind=s['kind'], en=s['name'], km=s.get('km', ''), sub=s.get('note', '')))
    assert r['credit']['en'] and r['credit']['km'], f'{d}: the map sources are missing'
    ids = [f['id'].lower() for f in find]; assert len(set(ids)) == len(ids), f'{d}: two things share an id'
    assert all(x.lower() in ids for x in [r['start']]), f'{d}: start names something that is not on the map'
    for m in r.get('models', []):                                      # finished buildings: every file the map will ask for
        need = [m['path'] + m.get('file', 'building.glb')] + [f"{m['path']}light-{l}{t}.webp" for l in ('day', 'evening') for t in ('', '-small')]
        assert m['building'].lower() in ids, f"{d}: there is a model for {m['building']}, which is not on the map"
        for n in need: assert os.path.exists(os.path.join(P, d, n)), f'{d}: {n} is missing'
    if 'front' in r: assert os.path.exists(os.path.join(P, d, r['front']['path'])), f"{d}: {r['front']['path']} is missing"
    if 'ground' in r:
        for n in [f'ground-{l}{t}.webp' for l in ('day', 'evening') for t in ('', '-small')]: assert os.path.exists(os.path.join(P, d, r['ground']['path'], n)), f'{d}: {n} is missing'
    for n in ('hero-wide', 'hero-tall', 'card'):
        for l in ('day', 'evening'): assert os.path.exists(os.path.join(P, d, 'pictures', f'{n}-{l}.webp')), f'{d}: the picture {n}-{l}.webp is missing'
    out.append(dict(id=d, **r, find=[{k: v for k, v in f.items() if v} for f in find], hero=load(d, 'pictures', 'hero.json'))); print(d, len(find), 'things to find')
json.dump(out, open(os.path.join(P, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
