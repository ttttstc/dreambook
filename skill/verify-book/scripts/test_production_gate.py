import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from production_gate import check_gate
from quality_audit import sha256


class ProductionGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.book = Path(self.temp.name) / 'app/books/test'
        (self.book / 'source').mkdir(parents=True)
        self.write('reference.png', 'reference')
        self.write('selection.json', {'decision': 'user selected'})
        self.spec = {
            'book': {'id': 'test', 'voiceLanguages': ['zh', 'en']},
            'artDirection': {'id': 'paint', 'rationale': 'story', 'illustration': {'medium': 'gouache'},
                'palette': ['blue'], 'motionLanguage': {'character': 'gentle'}, 'typography': {'weight': 700},
                'selection': {'optionId': 'paint', 'revision': '1', 'decision': 'selected',
                              'evidence': self.ref('selection.json')},
                'references': [dict(self.ref('reference.png'), role='material')]},
            'pages': [{'number': 1, 'text': {'en': 'A quiet day.'},
                'visual': {'primaryFocus': 'hero', 'changes': ['opens eyes'], 'colorPhase': 'morning', 'motionIntent': 'wake'},
                'continuity': dict.fromkeys(['startsFrom', 'immediateGoal', 'observableChange', 'leadsTo'], 'story'),
                'assetNeeds': ['hero']}],
            'acceptance': {'requiredScenarios': ['quiz-flow']}}
        self.save_spec()
        (self.book / '.dreambook').mkdir()
        self.write('.dreambook/production-brief.yaml', {'bookId': 'test', 'acceptanceScope': 'full-book'})
        self.write('hero.png', 'pixels')
        self.write('self-check.json', {'result': 'PASS', 'assetSha256': sha256(self.book / 'hero.png'),
                                      'reviewer': 'reviewer', 'method': 'image inspection'})
        self.manifest = {'bookId': 'test', 'specSha256': sha256(self.book / 'source/book-spec.yaml'), 'assets': [
            {'id': 'hero', 'type': 'cutout', 'path': 'hero.png', 'sha256': sha256(self.book / 'hero.png'),
             'lifecycle': 'generated', 'artDirectionId': 'paint', 'source': {'provider': 'actual', 'model': 'actual',
             'promptRef': 'prompt'}, 'selfCheck': self.ref('self-check.json')}]}
        self.write('source/asset-manifest.yaml', self.manifest)

    def write(self, path, value):
        (self.book / path).write_text(json.dumps(value), encoding='utf-8')

    def ref(self, path):
        return {'path': path, 'sha256': sha256(self.book / path)}

    def save_spec(self):
        self.write('source/book-spec.yaml', self.spec)

    def evidence(self):
        self.write('story.json', {})
        self.write('scenes.js', 'runtime')
        self.write('capture.png', 'actual-capture-placeholder-for-test')
        checks = [dict(id=key, result='PASS', pages=[1], reviewer='reviewer', method='actual inspection',
                       observation='observed result', artifact=self.ref('capture.png'))
                  for key in ['runtime-load', 'visual-style', 'actions', 'reading-flow', 'quiz-flow', 'book-shell', 'localization']]
        checks += [dict(checks[0], id='listening', language=lang) for lang in ['zh', 'en']]
        evidence = {'revision': '1', 'specSha256': sha256(self.book / 'source/book-spec.yaml'),
                    'manifestSha256': sha256(self.book / 'source/asset-manifest.yaml'),
                    'acceptanceScope': 'full-book', 'dependencies': [self.ref('story.json'), self.ref('scenes.js')],
                    'loadedAssets': [{'id': 'hero', 'sha256': sha256(self.book / 'hero.png')}], 'checks': checks}
        self.write('evidence.json', evidence)
        return evidence

    def test_preflight_needs_no_runtime_or_manifest_and_no_fixed_beat_count(self):
        (self.book / 'source/asset-manifest.yaml').unlink()
        self.assertEqual(check_gate(self.book, 'preflight')['status'], 'PASS')

    def test_selection_or_reference_changes_block_design(self):
        self.write('reference.png', 'changed')
        self.assertEqual(check_gate(self.book, 'preflight')['status'], 'FAIL')

    def test_generated_can_enter_build_without_integration(self):
        self.assertEqual(check_gate(self.book, 'generated')['status'], 'PASS')
        self.assertEqual(check_gate(self.book, 'integrated')['status'], 'FAIL')

    def test_asset_hash_and_self_check_cannot_be_reused_for_changed_image(self):
        self.write('hero.png', 'changed')
        self.assertEqual(check_gate(self.book, 'generated')['status'], 'FAIL')

    def test_missing_source_and_style_drift_are_blocked(self):
        asset = self.manifest['assets'][0]
        asset['source'] = {}
        asset['artDirectionId'] = 'different'
        self.write('source/asset-manifest.yaml', self.manifest)
        findings = check_gate(self.book, 'generated')['findings']
        self.assertTrue(any('source incomplete' in f for f in findings))
        self.assertTrue(any('direction mismatch' in f for f in findings))

    def test_representative_requires_all_voice_languages(self):
        evidence = self.evidence()
        self.assertEqual(check_gate(self.book, 'representative', self.book / 'evidence.json')['status'], 'PASS')
        evidence['checks'] = [c for c in evidence['checks'] if c.get('language') != 'en']
        self.write('evidence.json', evidence)
        self.assertEqual(check_gate(self.book, 'representative', self.book / 'evidence.json')['status'], 'FAIL')

    def test_missing_actions_cannot_be_replaced_by_style_pass(self):
        evidence = self.evidence()
        evidence['checks'] = [c for c in evidence['checks'] if c['id'] != 'actions']
        self.write('evidence.json', evidence)
        self.assertEqual(check_gate(self.book, 'representative', self.book / 'evidence.json')['status'], 'FAIL')

    def test_failed_self_check_cannot_pass_with_valid_file_hash(self):
        self.write('self-check.json', {'result': 'FAIL', 'assetSha256': sha256(self.book / 'hero.png'),
                                      'reviewer': 'reviewer', 'method': 'inspection'})
        self.manifest['assets'][0]['selfCheck'] = self.ref('self-check.json')
        self.write('source/asset-manifest.yaml', self.manifest)
        self.assertEqual(check_gate(self.book, 'generated')['status'], 'FAIL')

    def test_final_cannot_exceed_user_scope(self):
        self.evidence()
        self.write('.dreambook/production-brief.yaml', {'bookId': 'test', 'acceptanceScope': 'single-page', 'pages': [1]})
        self.assertEqual(check_gate(self.book, 'final', self.book / 'evidence.json')['status'], 'FAIL')

    def test_bulk_requires_representative(self):
        self.spec['pages'].append(dict(self.spec['pages'][0], number=2))
        self.save_spec()
        self.manifest['specSha256'] = sha256(self.book / 'source/book-spec.yaml')
        self.write('source/asset-manifest.yaml', self.manifest)
        self.assertTrue(any('bulk generation' in f for f in check_gate(self.book, 'generated')['findings']))

    def test_bulk_baseline_rechecks_underlying_capture(self):
        self.spec['pages'].append(dict(self.spec['pages'][0], number=2))
        self.save_spec()
        self.manifest['specSha256'] = sha256(self.book / 'source/book-spec.yaml')
        self.write('source/asset-manifest.yaml', self.manifest)
        self.evidence()
        baseline = check_gate(self.book, 'representative', self.book / 'evidence.json', [1])
        self.assertEqual(baseline['status'], 'PASS')
        self.write('baseline.json', baseline)
        self.assertEqual(check_gate(self.book, 'generated', baseline_path=self.book / 'baseline.json')['status'], 'PASS')
        self.write('capture.png', 'different capture')
        self.assertEqual(check_gate(self.book, 'generated', baseline_path=self.book / 'baseline.json')['status'], 'FAIL')

    def test_final_requires_current_static_report_and_does_not_issue_ready(self):
        evidence = self.evidence()
        self.assertEqual(check_gate(self.book, 'final', self.book / 'evidence.json')['status'], 'FAIL')
        self.write('static.json', {'status': 'PASS', 'scope': 'static-contract',
                                  'specSha256': evidence['specSha256'], 'manifestSha256': evidence['manifestSha256']})
        evidence['staticAudit'] = self.ref('static.json')
        self.write('evidence.json', evidence)
        report = check_gate(self.book, 'final', self.book / 'evidence.json')
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['releaseStatus'], 'NOT_EVALUATED')
        self.write('scenes.js', 'changed')
        self.assertEqual(check_gate(self.book, 'final', self.book / 'evidence.json')['status'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
