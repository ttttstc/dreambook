"""Resume the public StoryComet archive. Python 3 + curl; no authentication.

Catalogued assets retain their logical source path. Third-party JS/CSS retain a
vendor/hostname/path location. The manifest records every discovered request.
"""
import concurrent.futures as futures
import hashlib
import html
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, urlencode

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'upstream'
MANIFEST = ROOT / 'download-manifest.json'
SITE = 'https://storycomet.app/'
LANGUAGES = ['en', 'fr', 'es', 'ja', 'zh']
FREE = ['otto-shy-moon', 'nia-runaway-kite', 'fin-glowing-sea']
EXT = r'(?:js|mjs|css|json|html|png|jpe?g|webp|svg|gif|ico|woff2?|ttf|otf|mp3|wav|ogg|m4a|glb|gltf|bin|webm|mp4|xml|txt)'
records = {}
pending = []
seen = set()
if MANIFEST.exists():
    records = {x['url']: x for x in json.loads(MANIFEST.read_text('utf-8'))['assets']}

def add(url, logical=None, catalog=False):
    url = html.unescape(url)
    p = urlsplit(url)
    if p.scheme not in ('https', 'http') or p.hostname not in ('storycomet.app', 'api.storycomet.app', 'cdn.jsdelivr.net', 'fonts.googleapis.com', 'fonts.gstatic.com'):
        return
    if p.hostname == 'api.storycomet.app' and '/storage/v1/object/public/' not in p.path:
        return
    if p.hostname == 'storycomet.app' and p.path.startswith('/api/') and not catalog:
        return
    url = urlunsplit((p.scheme, p.netloc, p.path, p.query, ''))
    if url in seen:
        return
    seen.add(url)
    if logical is None:
        logical = p.path.lstrip('/') if p.hostname == 'storycomet.app' else None
    if catalog:
        name = 'catalogs/' + hashlib.sha256(url.encode()).hexdigest()[:16] + '.json'
    elif logical is not None:
        name = logical or 'index.html'
        if name.endswith('/'):
            name += 'index.html'
        elif not Path(name).suffix:
            name += '/index.html'
    else:
        name = 'vendor/' + p.netloc + p.path
        if p.query:
            name += '-' + hashlib.sha256(p.query.encode()).hexdigest()[:8]
    if '..' in Path(name).parts or ':' in name:
        return
    item = (url, logical, 'upstream/' + name, catalog)
    if catalog or re.search(r'\.(?:js|mjs|css|html|xml)$', name) or url.endswith('/+esm') or (logical or '').startswith('public/'):
        pending.insert(0, item)
    else:
        pending.append(item)

def download(item):
    url, logical, local, catalog = item
    path = ROOT / local
    old = records.get(url)
    if old and old.get('status') == 200 and not old.get('error') and path.exists() and path.stat().st_size == old.get('bytes'):
        return item, old, path.read_bytes() if path.stat().st_size < 8_000_000 else None
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + hashlib.sha256(url.encode()).hexdigest()[:12] + '.part')
    result = subprocess.run(['curl.exe', '-sSL', '--connect-timeout', '12', '--max-time', '100', '--retry', '1', '-w', '%{http_code}', '-o', str(temp), url], capture_output=True)
    status = int(result.stdout[-3:]) if result.stdout[-3:].isdigit() else 0
    data = temp.read_bytes() if temp.exists() else b''
    rec = dict(url=url, localPath=local, logicalPath=logical, status=status, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), catalog=catalog)
    if status == 200 and result.returncode == 0:
        temp.replace(path)
    else:
        rec['httpStatus'] = status
        if result.returncode != 0:
            rec['status'] = 0
        rec['error'] = result.stderr.decode(errors='replace')[-500:] or 'HTTP ' + str(status)
        temp.unlink(missing_ok=True)
    return item, rec, data if len(data) < 8_000_000 else None

def discover(item, rec, data):
    url, logical, local, catalog = item
    if rec['status'] != 200 or not data:
        return
    if not (catalog or re.search(r'\.(?:js|mjs|css|json|html|xml|txt)$', local) or url.endswith('/+esm')):
        return
    source = data.decode('utf-8', errors='replace')
    if logical == 'books/index.json':
        library = json.loads(source)
        for book in library.get('books', []):
            if book.get('id') not in FREE:
                continue
            for file in ['story.json', 'scenes.js', 'art/manifest.json', 'words/manifest.json'] + ['lang/' + lang + '.json' for lang in LANGUAGES if lang != 'en']:
                add(SITE + 'books/' + book['id'] + '/' + file)
    if catalog:
        obj = json.loads(source)
        for key, value in obj.get('assets', {}).items():
            add(urljoin(SITE, value), key)
            # Narrator.prepareBundled loads this companion next to each publicly
            # catalogued voice folder. No private book folders are enumerated.
            if '/voice/page-' in key:
                add(SITE + key.rsplit('/', 1)[0] + '/timings.json')
        return
    if logical == 'src/runtime-config.js':
        revision = re.search(r'"assetRevision"\s*:\s*"([^"]+)"', source)
        if revision:
            for lang in LANGUAGES:
                for scope, book in [('shared', None), ('shelf', None)] + [('book', b) for b in FREE]:
                    query = dict(scope=scope, lang=lang, v=revision[1])
                    if book:
                        query['book'] = book
                    add(SITE + 'api/assets?' + urlencode(query), catalog=True)
    refs = set()
    if local.endswith('.html'):
        refs.update(re.findall(r'(?:href|src|poster)=[\"\']([^\"\']+)', source))
    if local.endswith(('.js', '.mjs')) or url.endswith('/+esm'):
        refs.update(re.findall(r'(?:from\s*|import\s*\(?\s*)[\"\']([^\"\']+)[\"\']', source))
    refs.update(re.findall(r'url\(\s*[\"\']?([^\s)\"\']+)', source))
    refs.update(re.findall(r'[\"\']((?:https?://|(?:\.?\.?/)?(?:src|public|books)/)[^\"\'`\s<>$]+\.' + EXT + r'(?:\?[^\"\'\s]*)?)[\"\']', source))
    if local.endswith('.xml'):
        refs.update(re.findall(r'<loc>([^<]+)</loc>', source))
    for ref in refs:
        if ref.startswith('three/addons/'):
            ref = 'https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/' + ref[len('three/addons/'):]
        elif ref == 'three':
            ref = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js'
        elif ref == '@supabase/supabase-js':
            ref = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm'
        elif not ref.startswith(('.', '/', 'http', 'public/', 'src/', 'books/')):
            continue
        if '${' in ref or '<' in ref or ref.startswith(('#', 'data:')):
            continue
        # Source strings public/books are resolved from the site's base URL.
        base = SITE if ref.startswith(('public/', 'src/', 'books/')) else url
        add(urljoin(base, ref))

def save():
    ordered = sorted(records.values(), key=lambda r: r['localPath'])
    catalog_sizes = {}
    for path in (OUT / 'catalogs').glob('*.json'):
        catalog_sizes.update(json.loads(path.read_text('utf-8')).get('bytes', {}))
    covered = sum((OUT / logical).is_file() and (OUT / logical).stat().st_size == size for logical, size in catalog_sizes.items())
    obj = dict(source=SITE, capturedAt=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), assets=ordered,
               summary=dict(discovered=len(ordered), downloaded=sum(x['status'] == 200 and not x.get('error') for x in ordered), bytes=sum(x['bytes'] for x in ordered if x['status'] == 200 and not x.get('error')),
                            catalogAssets=len(catalog_sizes), catalogBytes=sum(catalog_sizes.values()), catalogLocalCovered=covered))
    temporary = MANIFEST.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(obj, ensure_ascii=False, indent=2), 'utf-8')
    temporary.replace(MANIFEST)

def materialize_aliases():
    """A content URL may represent several logical names or an HTML vendor URL."""
    for path in (OUT / 'catalogs').glob('*.json'):
        for logical, url in json.loads(path.read_text('utf-8')).get('assets', {}).items():
            rec = records.get(urljoin(SITE, url))
            if not rec or rec['status'] != 200:
                continue
            source, target = ROOT / rec['localPath'], OUT / logical
            if '..' in Path(logical).parts or not source.exists():
                continue
            if source != target:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            rec['logicalPaths'] = sorted(set(rec.get('logicalPaths', [])) | {logical})

def main():
    for path in ['', 'robots.txt', 'sitemap.xml', 'books/index.json', 'src/runtime-config.js']:
        add(SITE + path)
    count = 0
    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        running = {}
        while pending or running:
            while pending and len(running) < 6:
                item = pending.pop(0)
                running[pool.submit(download, item)] = item
            done, _ = futures.wait(running, return_when=futures.FIRST_COMPLETED)
            for future in done:
                running.pop(future)
                item, rec, data = future.result()
                records[rec['url']] = rec
                discover(item, rec, data)
                count += 1
                if count % 50 == 0:
                    save()
                    print(f"{count} processed; {len(pending)} queued; {sum(x['bytes'] for x in records.values() if x['status']==200)/1e6:.1f} MB", flush=True)
    materialize_aliases()
    save()
    print(json.loads(MANIFEST.read_text('utf-8'))['summary'], flush=True)

if __name__ == '__main__':
    main()
