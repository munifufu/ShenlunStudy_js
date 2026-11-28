"""Read user-supplied OCR papers without rewriting their original bytes."""
import hashlib
import json
import re


def load_supplement(root, md, lesson, clean):
    papers = root / 'data/papers/a'
    sources = json.loads((papers / '补充来源清单.json').read_text(encoding='utf-8'))
    entries = json.loads((root / 'data/teaching/a2026_questions.json').read_text(encoding='utf-8'))
    questions = []
    for source in sources:
        path = papers / source['local_file']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == source['sha256']
        raw = path.read_text(encoding='utf-8')
        material_text = raw.split('## 给定资料', 1)[1].split('## 第一题', 1)[0]
        mats = {}
        for number, text in re.findall(r'^### 材料\s*(\d+)\s*\n(.*?)(?=^### 材料|\Z)', material_text, re.M | re.S):
            text = re.sub(r'\n---\s*$', '', text.strip())
            mats[int(number)] = [clean(p.strip()) for p in re.split(r'\n\s*\n', text) if p.strip()]
        assert sorted(mats) == list(range(1, 9))
        blocks = re.findall(r'^## 第([一二三四])题（(\d+) 分）\s*\n(.*?)(?=^## 第[一二三四]题|\Z)', raw, re.M | re.S)
        assert len(blocks) == 4
        for chinese, points, body in blocks:
            number = '一二三四'.index(chinese) + 1
            key = f"{source['year']}-{number}"
            entry = entries[key]
            sections = dict(re.findall(r'^### ([^\n]+)\n(.*?)(?=^### |\Z)', body, re.M | re.S))
            sections = {k.strip(): re.sub(r'\n---\s*$', '', v.strip()) for k, v in sections.items()}
            requirements = sections['要求']
            q = {'id': key, 'year': source['year'], 'category': 'A', 'number': number,
                 'title': entry['title'], 'type': entry['type'], 'prompt': clean(sections['题目']) + f'（{points}分）',
                 'requirements': requirements, 'requirementsHtml': md(requirements), 'scope': entry['scope'],
                 'materials': [{'id': n, 'paragraphs': mats[n]} for n in entry['scope']],
                 'limit': entry['limit'], 'strictLimit': '不超过' in requirements,
                 'orientation': entry['orientation'], 'pitfalls': entry['pitfalls'],
                 'guide': md(sections['解析（要点整理）']), 'reference': md(sections['参考答案']),
                 'source': source['source_url'], 'sourceHash': digest, 'sourceNote': source['source_note'],
                 'sourceLabel': '查看回忆版整理稿', 'referenceLabel': '整理稿所附参考答案',
                 'referenceNote': entry['referenceNote'], 'lesson': lesson(entry['lesson']), 'bridges': []}
            questions.append(q)
    assert {q['id'] for q in questions} == set(entries)
    return questions
