"""Check the release inputs, source integrity, links, and standalone output."""
from pathlib import Path
from collections import Counter
from urllib.parse import unquote, urlsplit
import hashlib
import json
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    checks = []
    page = (ROOT / 'index.html').read_bytes()
    assert page == (ROOT / 'dist/index.html').read_bytes(), 'Root and dist differ'
    assert {p.name for p in (ROOT / 'dist').iterdir()} == {'index.html', '.nojekyll'}
    text = page.decode('utf-8')
    data = json.loads(re.search(r'<script id="learning-data" type="application/json">(.*?)</script>', text, re.S)[1])
    qs = data['questions']
    assert data['releaseVersion'] == (ROOT / 'VERSION').read_text().strip()
    assert len(qs) == len({q['id'] for q in qs}) == 105
    assert Counter(q['category'] for q in qs) == {'A': 44, 'B': 31, 'C': 30}
    assert sum(bool(q['lesson']) for q in qs) == 20
    assert sum(len(q['bridges']) for q in qs) == 49
    assert sum(bool(q.get('lecture')) for q in qs) == 28
    assert len(data['chapters']) == 2
    assert [c['title'] for c in data['chapters']] == ['21 高分合集作答思路精讲', '22 2027 名优真题讲解']
    chapter_ids = {q['id'] for q in qs}
    for c in data['chapters']:
        assert c['steps'] and c['tree']
        assert all(j in chapter_ids for j in c['jumps'])
    assert not any(q.get('lecture') for q in qs if q['category'] in ('B', 'C') and q['number'] == 4)
    families = data['families']
    assert len(families) == 11 and set(families) == {q['method']['family'] for q in qs}
    indexed = {q['id']: q for q in qs}
    matched = {q['id'] for q in qs if q['method'].get('sample')}
    assert matched == {q['id'] for q in qs if q['year'] >= (2022 if q['category'] == 'A' else 2024)}
    for q in qs:
        method = q['method']
        assert method['score'] and method['slots'] and method['perspective']
        assert (method['family'] == 'A 卷文章') == (q['category'] == 'A' and q['number'] == 4)
        assert method['related'] and len(set(method['related'])) == len(method['related'])
        for other in method['related']:
            assert indexed[other]['method']['family'] == method['family']
            assert indexed[other]['prompt'] != q['prompt']
    checks.append(f'Five-step coverage for all questions, 11 families, {len(matched)} matched exam recollections')
    for q in qs:
        expected = f"{q['year']}-{q['number']}" if q['category'] == 'A' else f"{q['year']}-{q['category']}-{q['number']}"
        assert q['id'] == expected
        assert q['category'] == 'A' or q['limit'] <= 400
        assert q['prompt'] and q['reference'] and q['guide']
        assert set(q['scope']) == {m['id'] for m in q['materials']}
        path = q['answerPath']
        assert path['plan'].strip() and len(path['points']) >= 3, q['id']
        assert len({point['title'] for point in path['points']}) == len(path['points']), q['id']
        materials = {m['id']: m['paragraphs'] for m in q['materials']}
        for point in path['points']:
            assert all(point[field].strip() for field in ('title', 'reading', 'reasoning', 'sentence')), q['id']
            assert point['evidence'], q['id']
            for loc in point['evidence']:
                assert 0 <= loc['paragraph'] < len(materials[loc['material']]), (q['id'], loc)
        for b in q['bridges']:
            m = next(m for m in q['materials'] if m['id'] == b['material'])
            assert b['needle'] in m['paragraphs'][b['paragraph']]
    checks.append('105 questions, stable IDs, 20 question lessons, 2 cross-cutting chapters, 28 transcript lectures and 49 source bridges')
    checks.append(f"{sum(len(q['answerPath']['points']) for q in qs)} answer points across all 105 questions have valid material positions")
    newer = [q for q in qs if q['year'] == 2026]
    assert [q['id'] for q in newer] == ['2026-1', '2026-2', '2026-3', '2026-4']
    assert [q['scope'] for q in newer] == [[1, 2, 3], [4, 5], [6], list(range(1, 9))]
    assert [q['limit'] for q in newer] == [300, 250, 350, 1000]
    for q in newer:
        assert q['sourceNote'] and q['referenceNote'] and q['lesson']['tree'] and len(q['bridges']) == 3
        plain = re.sub('<[^>]+>', '', q['lesson']['answer'])
        length = len(re.sub(r'\s', '', __import__('html').unescape(plain)))
        if q['strictLimit']:
            assert length <= q['limit'], (q['id'], length)
        else:
            assert q['limit'] * .85 <= length <= q['limit'] * 1.15, (q['id'], length)
    checks.append('2026 OCR source, scopes, provenance labels and sample lengths')
    papers = 0
    for category in ('a', 'bc'):
        folder = ROOT / 'data/papers' / category
        for entry in json.loads((folder / '来源清单.json').read_text(encoding='utf-8')):
            digest = hashlib.sha256((folder / entry['local_file']).read_bytes()).hexdigest()
            assert digest == entry['sha256'].lower(), entry['local_file']
            papers += 1
    for entry in json.loads((ROOT / 'data/papers/a/补充来源清单.json').read_text(encoding='utf-8')):
        digest = hashlib.sha256((ROOT / 'data/papers/a' / entry['local_file']).read_bytes()).hexdigest()
        assert digest == entry['sha256']
        papers += 1
    assert papers == 31
    checks.append('31 paper files match recorded SHA-256')
    broken = []
    files = list(ROOT.glob('*.md'))
    for folder in ('docs', 'content', 'data'):
        files.extend((ROOT / folder).rglob('*.md'))
    for path in files:
        source = re.sub(r'```.*?```', '', path.read_text(encoding='utf-8'), flags=re.S)
        for raw in re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)', source):
            target = raw.strip().strip('<>')
            if target.startswith('#') or urlsplit(target).scheme:
                continue
            target = unquote(target.split('#', 1)[0].split('?', 1)[0])
            dest = (path.parent / target).resolve()
            if not dest.exists():
                broken.append(f'{path.relative_to(ROOT)} -> {raw}')
            else:
                # Windows accepts wrong case; Linux Pages checkouts do not.
                parent = ROOT
                for part in dest.relative_to(ROOT).parts:
                    assert part in {p.name for p in parent.iterdir()}, f'Case mismatch: {dest}'
                    parent = parent / part
    assert not broken, '\n'.join(broken)
    checks.append(f'Local links in {len(files)} Markdown documents resolve with exact case')
    assert not re.search(r'<script\b[^>]*\bsrc\s*=|<link\b[^>]*\bhref\s*=', text, re.I)
    assert not re.search(r'(?:file:///|[CF]:[\\/](?:Users|opc_project))', text, re.I)
    assert 'APP_DATA' not in text and '/* APP_SCRIPT */' not in text
    checks.append('Standalone HTML has no machine paths or external script/style dependencies')
    node = shutil.which('node')
    if node:
        subprocess.run([node, '--check', str(ROOT / 'src/app.js')], check=True)
        checks.append('JavaScript syntax')
    report = ROOT / '.local/qa/project-check.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps({'passed': True, 'version': data['releaseVersion'], 'checks': checks}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'passed': True, 'checks': checks}, ensure_ascii=False))


if __name__ == '__main__':
    main()
