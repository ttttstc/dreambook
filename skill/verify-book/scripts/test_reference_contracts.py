import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path

from quality_audit import (
    check_runtime_parser,
    clean_text,
    load_data,
    manifest_alignment,
    manifest_asset_path,
    marker_issues,
    merged_quiz,
    runtime_dependency_closure,
    timing_issue,
    whole_book_rate,
)


class ReferenceContracts(unittest.TestCase):
    def test_adjacent_and_legacy_markers(self):
        source = '{云阶:path/build}。{月弯:moonwan/hold} {Otto} {sky:window}'
        self.assertEqual(clean_text(source), '云阶。月弯 Otto sky')
        self.assertEqual(marker_issues(source), [])
        for malformed in ('{妈妈:}', '{妈妈:mama/}', '{妈妈:mama/hold/extra}', '{妈妈'):
            self.assertTrue(marker_issues(malformed), malformed)

    def test_translation_inherits_identity_and_answer(self):
        base = {'quiz': {'questions': [{'q': 'Who?', 'answer': 1, 'right': 'Yes', 'wrong': 'No',
                 'options': [{'word': 'bear', 'image': 'card'}, {'word': 'fox', 'image': 'portrait'}]}]}}
        tr = {'quiz': {'questions': [{'q': '谁？', 'options': ['熊', '狐狸']}]}}
        actual = merged_quiz(base, tr)[0]
        self.assertEqual(actual['answer'], 1)
        self.assertEqual(actual['options'][1], {'word': 'fox', 'image': 'portrait', 'label': '狐狸'})
        self.assertNotIn('label', base['quiz']['questions'][0]['options'][1])

    def test_real_reference_translation_shapes(self):
        app = Path.cwd() / 'app'
        for book in ('otto-shy-moon', 'nia-runaway-kite', 'fin-glowing-sea'):
            folder = app / 'books' / book
            base = load_data(folder / 'story.json')
            for lang in ('zh', 'ja', 'fr', 'es'):
                translation = load_data(folder / 'lang' / f'{lang}.json')
                merged = merged_quiz(base, translation)
                self.assertEqual(len(merged), 5)
                for question in merged:
                    self.assertIsInstance(question['answer'], int)
                    self.assertTrue(all(isinstance(o['label'], str) for o in question['options']))

    def test_actual_reader_parser(self):
        self.assertTrue(check_runtime_parser(Path.cwd() / 'app'))

    def test_null_label_and_unavailable_translation(self):
        base = {'pages': [{}], 'quiz': {'questions': [{'q': 'Who?', 'answer': 0, 'options': [{'word': 'fox'}]}]}}
        tr = {'pages': [{}], 'quiz': {'questions': [{'q': '谁？', 'options': [{'label': None, 'word': '狐狸'}]}]}}
        self.assertEqual(merged_quiz(base, tr)[0]['options'][0]['label'], '狐狸')
        tr['pages'] = []
        self.assertEqual(merged_quiz(base, tr)[0]['q'], 'Who?')

    def test_timestamps_overlap_without_running_backwards(self):
        self.assertIsNone(timing_issue([{'start': 0, 'end': 0.6}, {'start': 0.5, 'end': 1}], 1))
        self.assertIsNotNone(timing_issue([{'start': 0.5, 'end': 0.7}, {'start': 0.4, 'end': 1}], 1))
        self.assertIsNotNone(timing_issue([{'start': 0, 'end': 2}], 1))
        self.assertIsNotNone(timing_issue([{'start': float('nan'), 'end': 1}], 1))

    def test_whole_book_rate_weights_page_duration(self):
        with patch('quality_audit.story_texts', return_value=['one two', 'one two three four']), patch('quality_audit.duration_seconds', side_effect=[1, 4]):
            self.assertAlmostEqual(whole_book_rate(Path('book'), 'en'), 1.2)

    def test_runtime_dependency_closure_counts_languages_and_public_once(self):
        with TemporaryDirectory() as root_name:
            root = Path(root_name)
            app = root / 'app'
            book = app / 'books' / 'book'
            for relative, size in (
                ('story.json', 1),
                ('scenes.js', 2),
                ('art/manifest.json', 3),
                ('words/manifest.json', 4),
                ('lang/fr.json', 5),
                ('art/scene.webp', 6),
                ('words/cards/fox.webp', 7),
                ('source/generation/hero-master.png', 10),
            ):
                path = book / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'x' * size)
            public = app / 'public' / 'textures' / 'walls' / 'book.jpg'
            public.parent.mkdir(parents=True, exist_ok=True)
            public.write_bytes(b'x' * 8)
            bookmark = app / 'public' / 'bookmarks' / 'book.png'
            bookmark.parent.mkdir(parents=True, exist_ok=True)
            bookmark.write_bytes(b'x' * 9)
            manifest = {
                'assets': [
                    {'id': 'scene', 'output': {'path': 'app/books/book/art/scene.webp'}},
                    {'id': 'scene-again', 'output': {'path': 'app/books/book/art/scene.webp'}},
                    {'id': 'wall', 'output': {'path': 'app/public/textures/walls/book.jpg'}},
                    {'id': 'source-master', 'output': {'path': 'app/books/book/source/generation/hero-master.png'}},
                ]
            }
            result = runtime_dependency_closure(
                book, app, manifest, {},
                {'cards': [{'id': 'scene', 'file': 'scene.webp'}]},
                {'folder': 'words/cards', 'format': 'webp', 'cards': ['fox']},
                10_000_000,
            )
            self.assertEqual(result['bytes'], sum(range(1, 10)))
            self.assertEqual(result['fileCount'], 9)
            self.assertTrue(result['withinBudget'])
            paths = {entry['path'] for entry in result['files']}
            self.assertIn('app/books/book/lang/fr.json', paths)
            self.assertIn('app/public/bookmarks/book.png', paths)
            self.assertEqual(sum(1 for entry in result['files'] if entry['path'].endswith('scene.webp')), 1)

    def test_compact_manifest_contract(self):
        manifest = {
            'generation': {'alignment': {'provider': 'local-whisper', 'actual': 'word-timestamps'}},
        }
        self.assertEqual(manifest_asset_path({'path': 'art/hero.webp'}), 'art/hero.webp')
        self.assertEqual(manifest_asset_path({'output': {'path': 'art/legacy.webp'}}), 'art/legacy.webp')
        self.assertEqual(manifest_alignment(manifest)['actual'], 'word-timestamps')
        self.assertEqual(manifest_alignment({'providers': {'alignment': {'actual': 'legacy'}}})['actual'], 'legacy')


if __name__ == '__main__':
    unittest.main()
