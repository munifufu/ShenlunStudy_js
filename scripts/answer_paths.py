"""Load the authored reading, reasoning and writing steps for each question."""
import re


def add_answer_paths(directory, questions):
    question_map = {q['id']: q for q in questions}
    authored = {}
    aliases = {}
    for file in sorted(directory.glob('[0-9][0-9][0-9][0-9].md')):
        sections = re.split(r'^## (.+)$', file.read_text(encoding='utf-8-sig'), flags=re.M)
        for header, body in zip(sections[1::2], sections[2::2]):
            question_id, _, alias = header.strip().partition(' = ')
            if question_id in authored or question_id in aliases:
                raise ValueError(f'Duplicate answer path: {question_id}')
            if alias:
                aliases[question_id] = alias
                continue
            plan, *rows = body.strip().splitlines()
            points = []
            for row in rows:
                if not row.strip():
                    continue
                if not row.startswith('- '):
                    raise ValueError(f'Invalid answer point for {question_id}: {row}')
                sources, title, reading, reasoning, sentence = map(str.strip, row[2:].split('|'))
                evidence = []
                for position in sources.split('+'):
                    material, paragraph = map(int, position.split('.'))
                    evidence.append({'material': material, 'paragraph': paragraph - 1})
                points.append({'evidence': evidence, 'title': title, 'reading': reading,
                               'reasoning': reasoning, 'sentence': sentence})
            authored[question_id] = {'plan': plan, 'points': points}
    if set(authored) | set(aliases) != set(question_map):
        raise ValueError(f'Answer path coverage differs: {(set(authored) | set(aliases)) ^ set(question_map)}')
    errors = []
    for question_id, question in question_map.items():
        original_id = aliases.get(question_id, question_id)
        original = question_map[original_id]
        if original_id != question_id:
            if question['prompt'] != original['prompt'] or question['materials'] != original['materials']:
                errors.append(f'{question_id}: question or materials differ from {original_id}')
        path = authored[original_id]
        materials = {m['id']: m['paragraphs'] for m in question['materials']}
        for point in path['points']:
            for loc in point['evidence']:
                paragraphs = materials.get(loc['material'], [])
                if not 0 <= loc['paragraph'] < len(paragraphs):
                    errors.append(f"{question_id}: invalid evidence {loc['material']}.{loc['paragraph'] + 1}")
        question['answerPath'] = path
    if errors:
        raise ValueError('\n'.join(errors))
