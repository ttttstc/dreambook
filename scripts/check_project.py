"""Verify public archive integrity and the local dependency closure; Python stdlib only."""
import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit, urljoin

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'app'
FREE = ['otto-shy-moon', 'nia-runaway-kite', 'fin-glowing-sea']
LANGS = ['en', 'fr', 'es', 'ja', 'zh']
errors, warnings = [], []

def require(condition, message):
    if not condition:
        errors.append(message)

def read_json(path):
    try:
        return json.loads(path.read_text('utf-8-sig'))
    except (OSError, ValueError) as exc:
        errors.append(f'{path.relative_to(ROOT)}: {exc}')
        return {}

class ResourceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'img', 'audio', 'video', 'source', 'iframe') and attrs.get('src'):
            self.refs.append(attrs['src'])
        if tag == 'link' and attrs.get('rel') in ('stylesheet', 'icon', 'preload', 'modulepreload'):
            self.refs.append(attrs.get('href', ''))
        if attrs.get('poster'):
            self.refs.append(attrs['poster'])

def check_reference(source, ref, root_based=False):
    if not ref or ref.startswith(('#', 'data:', 'blob:')) or '${' in ref:
        return
    if ref.startswith(('http:', 'https:', '//')):
        errors.append(f'External runtime resource: {source.relative_to(APP)} -> {ref}')
        return
    if ref == 'three':
        ref = '/vendor/cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js'
    elif ref.startswith('three/addons/'):
        ref = '/vendor/cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/' + ref[13:]
    elif not ref.startswith(('.', '/')) and source.suffix in ('.js', '.mjs'):
        errors.append(f'Unresolved bare import: {source.relative_to(APP)} -> {ref}')
        return
    path = unquote(urlsplit(ref).path)
    target = APP / path.lstrip('/') if path.startswith('/') or root_based else source.parent / path
    require(target.is_file() or (target / 'index.html').is_file(), f'Missing resource: {source.relative_to(APP)} -> {ref}')

def main():
    manifest = read_json(ROOT / 'download-manifest.json')
    records = manifest.get('assets', [])
    require(bool(records), 'Download manifest is empty')
    good = [item for item in records if item.get('status') == 200 and not item.get('error')]
    by_url = {item['url']: item for item in good}
    for item in good:
        path = ROOT / item['localPath']
        require(path.is_file(), f"Missing archived file: {item['localPath']}")
        if path.is_file():
            require(path.stat().st_size == item['bytes'], f"Size mismatch: {item['localPath']}")
            with path.open('rb') as stream:
                require(hashlib.file_digest(stream, 'sha256').hexdigest() == item['sha256'], f"SHA-256 mismatch: {item['localPath']}")
    failed = [item for item in records if item not in good]
    warnings.extend(f"Not downloaded ({item.get('status')}): {item['url']}" for item in failed)
    catalog_keys, scopes = set(), set()
    for item in good:
        if not item.get('catalog'):
            continue
        query = parse_qs(urlsplit(item['url']).query)
        scopes.add((query.get('scope', [''])[0], query.get('book', [''])[0], query.get('lang', [''])[0]))
        catalog = read_json(ROOT / item['localPath'])
        for logical, url in catalog.get('assets', {}).items():
            url = urljoin(manifest.get('source', 'https://storycomet.app/'), url)
            catalog_keys.add(logical)
            require(url in by_url, f'Catalog resource not downloaded: {logical}')
            require((APP / logical).is_file(), f'Catalog resource missing locally: {logical}')
            if url in by_url and logical in catalog.get('bytes', {}):
                require(by_url[url]['bytes'] == catalog['bytes'][logical], f'Catalog size mismatch: {logical}')
    for language in LANGS:
        for scope, book in [('shared', ''), ('shelf', '')] + [('book', book) for book in FREE]:
            require((scope, book, language) in scopes, f'Missing catalog scope: {scope}/{book}/{language}')
    sources = list(APP.rglob('*.js')) + list(APP.rglob('*.mjs'))
    for source in sources:
        text = source.read_text('utf-8-sig')
        # Preserve quoted strings while dropping comments (vendor docs contain sample imports).
        text = re.sub(r"(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|/\*[\s\S]*?\*/|//[^\n]*", lambda match: match[1] or ' ', text)
        # Only syntactic imports, not arbitrary strings in bundled source.
        refs = re.findall(r'(?:\b(?:import|export)\s+(?:[^;"\'`]*?\s+from\s*)?|\bimport\s*\(\s*)["\']([^"\']+)["\']', text)
        for ref in set(refs):
            check_reference(source, ref)
    for source in APP.rglob('*.css'):
        for ref in re.findall(r'url\(\s*["\']?([^\s)"\']+)', source.read_text('utf-8-sig')):
            check_reference(source, ref)
    for source in APP.rglob('*.html'):
        parser = ResourceParser()
        parser.feed(source.read_text('utf-8-sig'))
        for ref in parser.refs:
            check_reference(source, ref, root_based=True)
    books = []
    for book in FREE:
        base = APP / 'books' / book
        story = read_json(base / 'story.json')
        pages = story.get('pages', [])
        require(bool(pages), f'{book}: no story pages')
        require((base / story.get('scenes', 'scenes.js')).is_file(), f'{book}: missing scene module')
        art = read_json(base / 'art/manifest.json')
        for card in art.get('cards', []):
            require((base / 'art' / card['file']).is_file(), f"{book}: missing art/{card['file']}")
        hero = story.get('hero', {})
        if hero.get('model'):
            require((base / hero['model']).is_file(), f'{book}: missing hero model')
        for clip in hero.get('clips', []):
            require((base / f'models/anim/{clip}.glb').is_file(), f'{book}: missing animation {clip}')
        for value in story.get('audio', {}).values():
            if isinstance(value, str) and '/' in value:
                require((base / value).is_file(), f'{book}: missing audio {value}')
        language_report = {}
        bundled = story.get('narrator', {}).get('bundled', {})
        for language in LANGS:
            translation = story if language == 'en' else read_json(base / f'lang/{language}.json')
            translated_pages = translation.get('pages', [])
            require(len(translated_pages) == len(pages) and bool(pages), f'{book}/{language}: page count mismatch')
            voice = base / (bundled.get('folder', 'voice') if language == 'en' else f'lang/{language}/voice')
            present = sum((voice / f'page-{i+1}.{bundled.get("format", "mp3")}').is_file() for i in range(len(pages)))
            require(present == len(pages), f'{book}/{language}: narration {present}/{len(pages)}')
            timings = read_json(voice / 'timings.json')
            for i in range(len(pages)):
                require(bool(timings.get(f'page-{i+1}')), f'{book}/{language}: missing timing page-{i+1}')
            language_report[language] = dict(pages=len(translated_pages), narration=present)
        books.append(dict(id=book, pages=len(pages), languages=language_report))
    result = dict(downloaded=len(good), bytes=sum(x['bytes'] for x in good), httpStatuses=dict(Counter(str(x.get('status')) for x in records)), catalogResources=len(catalog_keys), catalogScopes=len(scopes), fileTypes=dict(Counter(Path(x.get('logicalPath') or x['localPath']).suffix or '(no extension)' for x in good)), books=books, errors=sorted(set(errors)), warnings=sorted(set(warnings)))
    (ROOT / 'docs/check-results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
    print(json.dumps({key: value for key, value in result.items() if key not in ('books', 'warnings', 'errors')}, ensure_ascii=False))
    for error in result['errors'][:40]:
        print('FAIL:', error)
    print(f"Errors: {len(result['errors'])}; non-downloaded requests: {len(result['warnings'])}. Details: docs/check-results.json")
    raise SystemExit(1 if errors else 0)

if __name__ == '__main__':
    main()
