#!/usr/bin/env python3
"""Measure reference books without treating measurements as quality approval."""
import argparse
import json
import statistics
from pathlib import Path

from quality_audit import duration_seconds, image_info, load_data, sha256, text_units

BOOKS = ('otto-shy-moon', 'nia-runaway-kite', 'fin-glowing-sea')


def extract(app):
    result = {'scope': 'reference-measurements-only', 'books': []}
    for book_id in BOOKS:
        folder = app / 'books' / book_id
        story = load_data(folder / 'story.json')
        art = load_data(folder / 'art/manifest.json')
        paths = [folder / 'story.json', folder / 'scenes.js', folder / 'art/manifest.json',
                 folder / 'art/cover.jpg', folder / 'art/logo.png',
                 app / 'public/bookmarks' / f'{book_id}.png']
        paths += sorted((folder / 'pins').glob('*.png'))
        paths += [folder / 'art' / item['file'] for item in art['cards']]
        item = {'id': book_id, 'pages': len(story['pages']),
                'quizQuestions': len(story['quiz']['questions']), 'pins': len(story['pins']),
                'heroModel': story.get('hero', {}).get('model'),
                'backgrounds': sum(c.get('cutout') is False for c in art['cards']),
                'cutouts': sum(c.get('cutout') is True for c in art['cards']),
                'configuredTts': story['narrator'].get('openai'),
                'assets': [], 'languages': {}}
        for path in dict.fromkeys(paths):
            if not path.is_file():
                raise FileNotFoundError(path)
            item['assets'].append({'path': path.relative_to(app).as_posix(),
                                   'sha256': sha256(path), 'size': image_info(path)})
        for lang in ('en', 'zh', 'ja'):
            data_path = folder / 'story.json' if lang == 'en' else folder / 'lang' / f'{lang}.json'
            data = load_data(data_path)
            voice_dir = folder / 'voice' if lang == 'en' else folder / 'lang' / lang / 'voice'
            rows = []
            for n, page in enumerate(data['pages'], 1):
                voice = voice_dir / f'page-{n}.mp3'
                duration = duration_seconds(voice) if voice.is_file() else None
                units = text_units(page['text'], lang)
                rows.append({'page': n, 'units': units, 'seconds': duration,
                             'unitsPerSecond': units / duration if duration else None,
                             'audioSha256': sha256(voice) if voice.is_file() else None})
            rates = [r['unitsPerSecond'] for r in rows if r['unitsPerSecond'] is not None]
            complete = len(rates) == len(rows)
            item['languages'][lang] = {'measurementComplete': complete,
                'textSha256': sha256(data_path), 'unit': {'en': 'words', 'zh': 'Han characters', 'ja': 'kana+Han characters'}[lang],
                'medianPageUnits': statistics.median(r['units'] for r in rows),
                'pageUnitsRange': [min(r['units'] for r in rows), max(r['units'] for r in rows)],
                'medianPageRate': statistics.median(rates) if rates else None,
                'wholeBookRate': sum(r['units'] for r in rows) / sum(r['seconds'] for r in rows) if complete else None,
                'pages': rows}
        result['books'].append(item)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app-root', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    report = extract(Path(args.app_root).resolve())
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for book in report['books']:
        print(json.dumps({k: v for k, v in book.items() if k not in ('assets', 'configuredTts', 'languages')}))
        for language, data in book['languages'].items():
            print(language, {k: v for k, v in data.items() if k not in ('pages', 'textSha256')})
