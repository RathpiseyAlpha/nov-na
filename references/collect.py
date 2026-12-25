"""Collect a small set of candidate ITC facade photos for local review."""
import argparse
import hashlib
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'design/reference/itc-ground'
INDEX = OUT / 'manifest.json'
MAX_BYTES = 16 * 1024 * 1024


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def candidates(source, html):
    page = source['page']
    origin = urlsplit(page).hostname
    host = source.get('host', origin)
    for tag in BeautifulSoup(html, 'html.parser').select(source['selector']):
        value = tag.get(source.get('attr', 'src'), '').strip()
        if not value:
            continue
        url = urlsplit(urljoin(page, value.replace('\\', '/')))
        if source.get('wiki_original') and '/thumb/' in url.path:
            url = url._replace(path=url.path.replace('/thumb/', '/', 1).rsplit('/', 1)[0])
        if source.get('mirror') and url.netloc == source['mirror']:
            url = url._replace(netloc=origin)
        if url.scheme == 'https' and url.netloc == host:
            yield requests.utils.requote_uri(url._replace(fragment='').geturl())


def fetch(session, url):
    time.sleep(.6)
    with session.get(url, stream=True, timeout=(6, 20), allow_redirects=False) as r:
        if r.status_code != 200:
            raise ValueError(f'HTTP {r.status_code} for {url}')
        data = bytearray()
        for chunk in r.iter_content(65536):
            data.extend(chunk)
            if len(data) > MAX_BYTES:
                raise ValueError(f'Too large: {url}')
        return bytes(data)


def inspect_image(data):
    with Image.open(io.BytesIO(data), formats=['JPEG', 'PNG', 'WEBP']) as im:
        if im.width * im.height > 32_000_000 or getattr(im, 'is_animated', False):
            raise ValueError('Oversized or animated candidate')
        ext = im.format.lower()
        photo = ImageOps.exif_transpose(im)
        tiny = photo.convert('L').resize((9, 8), Image.Resampling.LANCZOS)
        bits = sum((tiny.getpixel((x, y)) > tiny.getpixel((x+1, y))) << (8*y+x)
                   for y in range(8) for x in range(8))
        return dict(file=hashlib.sha256(data).hexdigest()+'.'+ext,
                    size=list(photo.size), dhash=hex(bits))


def collect(refresh):
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = read(INDEX) if INDEX.exists() else {}
    errors = []
    with requests.Session() as session:
        session.headers['User-Agent'] = 'NovNaCampusGuide/0.1 (building reference research; Python requests)'
        for src in read(HERE / 'sources.json'):
            try:
                urls = list(dict.fromkeys(candidates(src, fetch(session, src['page']))))
                if not 1 <= len(urls) <= 20:
                    raise ValueError(f'{len(urls)} candidates, check selector')
            except (requests.RequestException, ValueError) as exc:
                errors.append(f"{src['page']} {exc}")
                continue
            for url in urls:
                old = manifest.get(url)
                if old and not refresh and (OUT / old['file']).exists():
                    continue
                try:
                    data = fetch(session, url)
                    info = inspect_image(data)
                    (OUT / info['file']).write_bytes(data)
                    manifest[url] = dict(**info, page=src['page'], source=src['name'],
                                         fetched=datetime.now(timezone.utc).isoformat())
                    write(INDEX, manifest)
                    print(info['file'][:12], info['size'], url, flush=True)
                except (OSError, ValueError, Image.DecompressionBombError) as exc:
                    errors.append(f'{url} {exc}')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true', help='Fetch previously cached photos again')
    args = parser.parse_args()
    failures = collect(args.refresh)
    print(*failures, sep='\n')
    raise SystemExit(bool(failures))
