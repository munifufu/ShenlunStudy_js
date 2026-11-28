"""Load the learner-facing Markdown tables into the offline question bank."""
import re


def read_table(path, header):
    rows = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.startswith('|'):
            continue
        key, *values = [cell.strip() for cell in line.strip('|').split('|')]
        if key in (header, '---'):
            continue
        if key in rows or not all([key, *values]):
            raise ValueError(f'{path.name}: invalid or duplicate row {key}')
        rows[key] = values
    return rows


def add_five_steps(root, questions):
    handbook = root / 'content/handbook'
    families = {}
    for name, (signal, reading, writing, variation) in read_table(
        handbook / '五步作答与题型迁移.md', '题型族'
    ).items():
        families[name] = dict(signal=signal, reading=reading, writing=writing, variation=variation)
    index = read_table(root / 'data/teaching/五步审题索引.md', '题号')
    samples = read_table(handbook / '考场回忆对读.md', '题号')
    ids = {q['id'] for q in questions}
    assert set(index) == ids and set(samples) <= ids
    for q in questions:
        key = q['id']
        family, slots, perspective = index[key]
        score = re.search(r'[（(]\s*(\d+)\s*分\s*[）)]', q['prompt'])
        assert family in families and score and q['limit'], key
        method = dict(family=family, slots=slots, perspective=perspective, score=int(score[1]))
        if key in samples:
            source, observation, practice = samples[key]
            method['sample'] = dict(source=source, observation=observation, practice=practice)
        q['method'] = method
    for q in questions:
        # Across volumes some early questions have identical prompts and materials.
        peers = [other for other in questions if other['method']['family'] == q['method']['family']
                 and other['prompt'] != q['prompt'] and other['answerPath'] != q['answerPath']]
        peers.sort(key=lambda other: (other['type'] != q['type'], 'sample' not in other['method'],
                                      other['category'] == q['category'], -other['year']))
        related = []
        for peer in peers:
            if all(peer['answerPath'] != prior['answerPath'] for prior in related):
                related.append(peer)
            if len(related) == 2:
                break
        assert related, q['id']
        q['method']['related'] = [other['id'] for other in related]
    return families
