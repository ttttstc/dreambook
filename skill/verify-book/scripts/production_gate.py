"""Fail-closed stage gates. Evidence is supplied by actual reviewers, never invented here."""
import argparse
import json
from pathlib import Path

from quality_audit import load_data, manifest_asset_path, resolve_output, sha256
from yaml import YAMLError


def check_gate(book_dir, stage, evidence_path=None, page_numbers=None, baseline_path=None):
    book = Path(book_dir).resolve()
    app = book.parents[1]
    spec = load_data(book / 'source/book-spec.yaml')
    errors = []

    def finish():
        report = result(stage, errors)
        report['specSha256'] = sha256(book / 'source/book-spec.yaml')
        report['pages'] = sorted(selected)
        if evidence_path:
            report['evidence'] = {'path': str(Path(evidence_path).resolve()), 'sha256': sha256(Path(evidence_path))}
        return report

    def require(condition, message):
        if not condition:
            errors.append(message)

    def artifact(record):
        if not isinstance(record, dict) or not record.get('path'):
            return False
        path = resolve_output(book, app, record['path'])
        return path.is_file() and record.get('sha256') == sha256(path)

    brief = load_data(book / '.dreambook/production-brief.yaml')
    require(brief.get('bookId') == (spec.get('book') or {}).get('id'), 'production brief bookId mismatch')
    require(brief.get('acceptanceScope') in ('full-book', 'single-page', 'page-range'), 'acceptanceScope missing')
    pages = spec.get('pages') or []
    numbers = [p.get('number') for p in pages]
    selected = set(page_numbers or numbers)
    if brief.get('acceptanceScope') != 'full-book':
        require(bool(brief.get('pages')) and selected <= set(brief.get('pages', [])), 'requested pages exceed authorized scope')
    require(bool(pages) and all(isinstance(n, int) and n > 0 for n in numbers) and len(set(numbers)) == len(numbers), 'pages must be nonempty and uniquely numbered')
    require(bool(selected) and selected <= set(numbers), 'requested pages must exist')
    direction = spec.get('artDirection') or {}
    selection = direction.get('selection') or {}
    for field in ('id', 'rationale', 'illustration', 'palette', 'motionLanguage', 'typography'):
        require(bool(direction.get(field)), f'artDirection.{field} missing')
    for field in ('optionId', 'revision', 'decision'):
        require(bool(selection.get(field)), f'artDirection.selection.{field} missing')
    refs = direction.get('references') or []
    require(bool(refs) and all(artifact(r) and r.get('role') for r in refs), 'style references must have role, path and current hash')
    require(artifact(selection.get('evidence')), 'direction selection evidence missing or stale')
    for page in pages:
        visual = page.get('visual') or {}
        continuity = page.get('continuity') or {}
        require(bool((page.get('text') or {}).get('en')), f'page {page.get("number")}: clean design text missing')
        require(all(visual.get(k) for k in ('primaryFocus', 'changes', 'colorPhase', 'motionIntent')),
                f'page {page.get("number")}: visual intent incomplete')
        require(all(continuity.get(k) for k in ('startsFrom', 'immediateGoal', 'observableChange', 'leadsTo')),
                f'page {page.get("number")}: continuity incomplete')
        require(bool(page.get('assetNeeds')), f'page {page.get("number")}: assetNeeds missing')
    # No fixed beat count, runtime fields, media or generated manifest required in preflight.
    if stage == 'preflight':
        return finish()

    manifest = load_data(book / 'source/asset-manifest.yaml')
    require(manifest.get('bookId') == (spec.get('book') or {}).get('id'), 'manifest bookId mismatch')
    require(manifest.get('specSha256') == sha256(book / 'source/book-spec.yaml'), 'manifest design hash stale')
    assets = manifest.get('assets') or []
    ids = [a.get('id') for a in assets]
    require(bool(assets) and all(ids) and len(set(ids)) == len(ids), 'asset IDs missing or duplicated')
    needs = {a for p in pages if p.get('number') in selected for a in p.get('assetNeeds', [])}
    require(needs <= set(ids), 'page assetNeeds not covered by manifest')
    scoped = [a for a in assets if a.get('id') in needs or
              (a.get('required', True) and (not a.get('pages') or selected.intersection(a['pages'])))]
    for asset in scoped:
        key = asset.get('id')
        output = {'path': manifest_asset_path(asset), 'sha256': asset.get('sha256')}
        require(artifact(output), f'{key}: output missing or hash mismatch')
        require(asset.get('lifecycle') in ('generated', 'integrated', 'verified'), f'{key}: not generated')
        source = asset.get('source') or {}
        require(all(source.get(k) for k in ('provider', 'model', 'promptRef')), f'{key}: source incomplete')
        require(artifact(asset.get('selfCheck')), f'{key}: selfCheck evidence missing or stale')
        if artifact(asset.get('selfCheck')):
            review = load_data(resolve_output(book, app, asset['selfCheck']['path']))
            require(review.get('result') == 'PASS' and review.get('assetSha256') == asset.get('sha256')
                    and review.get('reviewer') and review.get('method'), f'{key}: selfCheck not passed for this output')
        require(asset.get('artDirectionId') == direction.get('id'), f'{key}: direction mismatch')
    if stage == 'generated' and len(selected) > 1:
        baseline = load_data(Path(baseline_path)) if baseline_path else {}
        require(baseline.get('stage') == 'representative' and baseline.get('status') == 'PASS'
                and baseline.get('specSha256') == sha256(book / 'source/book-spec.yaml')
                and artifact(baseline.get('evidence')), 'bulk generation requires current representative gate evidence')
        if artifact(baseline.get('evidence')):
            proof = load_data(resolve_output(book, app, baseline['evidence']['path']))
            require(bool(proof.get('dependencies')) and all(artifact(d) for d in proof.get('dependencies', [])),
                    'representative runtime dependencies stale')
            require(bool(proof.get('checks')) and all(valid_check(c, artifact) for c in proof.get('checks', [])),
                    'representative review artifacts stale')
            current_hashes = {a.get('id'): a.get('sha256') for a in assets}
            require(bool(proof.get('loadedAssets')) and all(current_hashes.get(a.get('id')) == a.get('sha256')
                    for a in proof.get('loadedAssets', [])), 'representative assets changed; recheck affected sample')
    if stage == 'generated':
        return finish()

    evidence = load_data(Path(evidence_path)) if evidence_path else {}
    require(evidence.get('specSha256') == sha256(book / 'source/book-spec.yaml'), 'evidence design hash stale')
    require(evidence.get('manifestSha256') == sha256(book / 'source/asset-manifest.yaml'), 'evidence manifest hash stale')
    require(bool(evidence.get('revision')), 'evidence revision missing')
    dependencies = evidence.get('dependencies') or []
    require(bool(dependencies) and all(artifact(d) for d in dependencies), 'runtime dependencies missing or stale')
    dependency_paths = {d.get('path') for d in dependencies}
    require({'story.json', 'scenes.js'} <= dependency_paths, 'story.json and scenes.js evidence required')
    loaded = evidence.get('loadedAssets') or []
    for asset in scoped:
        require(any(a.get('id') == asset.get('id') and a.get('sha256') == asset.get('sha256') for a in loaded),
                f'{asset.get("id")}: runtime loaded hash not confirmed')
    checks = evidence.get('checks') or []
    required = {'runtime-load'}
    if stage in ('representative', 'final'):
        required |= {'visual-style', 'actions', 'reading-flow'}
    if stage == 'final':
        required |= {'book-shell', 'localization'}
        if (spec.get('quiz') or {}).get('enabled'):
            required.add('quiz-flow')
        if (spec.get('collectibles') or {}).get('pins'):
            required.add('pin-flow')
        required |= {r['id'] if isinstance(r, dict) else r for r in (spec.get('acceptance') or {}).get('requiredScenarios', [])}
        require(selected == set(numbers) and brief.get('acceptanceScope') == 'full-book' and evidence.get('acceptanceScope') == 'full-book', 'final requires full-book scope')
        require(artifact(evidence.get('staticAudit')), 'current static audit missing')
        if artifact(evidence.get('staticAudit')):
            audit = load_data(resolve_output(book, app, evidence['staticAudit']['path']))
            require(audit.get('status') == 'PASS' and audit.get('scope') == 'static-contract', 'static audit not passed')
            require(audit.get('specSha256') == evidence.get('specSha256') and
                    audit.get('manifestSha256') == evidence.get('manifestSha256'), 'static audit stale')
    for check_id in required:
        coverage = selected if check_id in {'visual-style', 'actions'} else {None}
        for number in coverage:
            require(any(valid_check(c, artifact) and c.get('id') == check_id
                        and (number is None or number in c.get('pages', [])) for c in checks),
                    f'{check_id}: scope {number or stage} evidence missing')
    if stage in ('representative', 'final'):
        languages = (spec.get('book') or {}).get('voiceLanguages') or []
        for language in languages:
            require(any(valid_check(c, artifact) and c.get('id') == 'listening' and c.get('language') == language
                        and selected.intersection(c.get('pages', [])) for c in checks), f'{language}: listening evidence missing')
    return finish()


def valid_check(check, artifact):
    return (check.get('result') == 'PASS' and check.get('reviewer') and check.get('method')
            and check.get('observation') and artifact(check.get('artifact')))


def result(stage, errors):
    return {'stage': stage, 'status': 'FAIL' if errors else 'PASS',
            'releaseStatus': 'NOT_EVALUATED', 'findings': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book-dir', required=True)
    parser.add_argument('--stage', required=True, choices=['preflight', 'generated', 'integrated', 'representative', 'final'])
    parser.add_argument('--evidence')
    parser.add_argument('--baseline', help='Saved representative gate PASS for bulk generation')
    parser.add_argument('--pages', nargs='+', type=int)
    args = parser.parse_args()
    try:
        report = check_gate(args.book_dir, args.stage, args.evidence, args.pages, args.baseline)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, YAMLError) as error:
        report = result(args.stage, [f'invalid or unavailable input: {error}'])
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
