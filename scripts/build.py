from pathlib import Path
import json, re, html, hashlib
import markdown
from answer_paths import add_answer_paths
from five_steps import add_five_steps
from load_supplement import load_supplement

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT
PAPERS = ROOT / 'data/papers/a'
CACHE = ROOT / '.local/cache'
DIST = ROOT / 'dist'
CACHE.mkdir(parents=True, exist_ok=True)
DIST.mkdir(exist_ok=True)
MAP = {'2021-1':1,'2024-1':2,'2021-2':3,'2023-2':4,'2019-2':5,'2025-2':6,'2024-3':7,'2022-3':8,'2023-3':9,'2025-3':10,'2021-3':11,'2019-3':12,'2020-3':13,'2018-3':14,'2023-4':15,'2022-4':16}

def clean(s):
    s=re.sub(r'\{\{PERSON_[^}]+\}\}', '〔人名已隐去〕',s)
    s=re.sub(r'\{\{ADDRESS_[^}]+\}\}', '〔地址已隐去〕',s)
    return re.sub(r'\{\{[^}]+\}\}', '〔原稿隐去信息〕',s).replace('\\-', '-').replace('\\~', '~')

def md(s):
    s=clean(s)
    s=re.sub(r'!\[[^\]]*\]\([^)]*\)', '',s)
    # Internal document links are rendered as text; source links are supplied separately.
    s=re.sub(r'\[([^\]]+)\]\((?!https?://)[^)]+\)',r'\1',s)
    s=re.sub(r'<a id="[^"]+"></a>','',s)
    return markdown.markdown(s, extensions=['tables','fenced_code','sane_lists'])

def tree(s):
    edges=re.findall(r'^\s*(\w+)\[([^\]]+)\] --> (\w+)\[([^\]]+)\]',s,re.M)
    labels={}; children={}
    for a,al,b,bl in edges:
        labels[a]=al; labels[b]=bl; children.setdefault(a,[]).append(b)
    def node(key):
        sub=''.join(node(c) for c in children.get(key,[]))
        return '<li><span>'+html.escape(labels[key])+'</span>'+ ('<ul>'+sub+'</ul>' if sub else '')+'</li>'
    return '<ul class="learning-tree">'+node('A')+'</ul>' if 'A' in labels else ''

def lesson(n):
    file=next((ROOT/'content/lessons').glob(f'{n:02}_*.md'))
    text=file.read_text(encoding='utf-8')
    chunks=re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)',text,re.M|re.S)
    result={'title':text.splitlines()[0].lstrip('# '),'steps':[], 'answer':'','answerNote':'','tree':'','check':'','jumps':[]}
    for title,content in chunks:
        if '树状图' in title: result['tree']=tree(content)
        elif '对照真题' in title: result['jumps']=re.findall(r'\b\d{4}(?:-[BC])?-\d\b', content)
        elif '成稿示范' in title:
            quotes=re.findall(r'^> ?(.*)$',content,re.M)
            result['answer']=md('\n'.join(quotes))
            nonquote='\n'.join(x for x in content.splitlines() if not x.startswith('>'))
            result['answerNote']=md(nonquote.strip())
        elif '自检' in title or '回查' in title: result['check']+=md(content)
        else: result['steps'].append({'title':title,'html':md(content)})
    return result

index={}
for line in (ROOT/'content/methods/a/40题速查表.md').read_text(encoding='utf-8').splitlines():
    m=re.match(r'\| \[(\d{4}-\d)\].*?\| ([^|]+) \| ([^|]+) \|',line)
    if m:index[m[1]]={'type':m[2].strip(),'title':m[3].strip()}

seeds=json.loads((ROOT/'data/teaching/bridges.json').read_text(encoding='utf-8'))
questions=[]
for source in json.loads((PAPERS/'来源清单.json').read_text(encoding='utf-8')):
    year=source['year']; path=PAPERS/source['local_file']; raw=path.read_text(encoding='utf-8')
    material_text=raw.split('## 给定材料',1)[1].split('## 题目',1)[0]
    mats={}
    for number,content in re.findall(r'### 材料\s*(\d+)\s*\n(.*?)(?=### 材料|\Z)',material_text,re.S):
        paras=[clean(x.strip()) for x in re.split(r'\n\s*\n',content.strip()) if x.strip()]
        mats[int(number)]=paras
    methods=(ROOT/f'content/methods/a/{year}年_逐题解题方法.md').read_text(encoding='utf-8')
    guides={int(n):s for n,s in re.findall(r'## 第 (\d+) 题[^\n]*\n(.*?)(?=## 第 \d+ 题|\Z)', methods,re.S)}
    for number,body in re.findall(r'### 第 (\d+) 题\s*\n(.*?)(?=### 第 \d+ 题|\Z)',raw.split('## 题目',1)[1],re.S):
        number=int(number); key=f'{year}-{number}'; top=body.split('<details>',1)[0]
        task=re.search(r'\*\*(.*?)\*\*',top,re.S)
        # One question contains a bold-boundary within its title. Read its whole first paragraph.
        prompt=top.strip().split('\n\n',1)[0].replace('**','')
        scope=re.search(r'关联材料：([^\n]+)',top)
        nums=[int(x) for x in re.findall(r'材料\s*(\d+)',scope[1])] if scope else list(mats)
        if not nums:nums=list(mats)
        requirements=top.split('作答要求：',1)[1].strip() if '作答要求：' in top else ''
        numlimit=re.search(r'(\d+)字',requirements)
        guide=guides[number].split('### 解题方法',1)[-1]
        orientation=re.search(r'\*\*审题定位\*\*：([^\n]+)',guide)
        pitfalls=re.search(r'\*\*易错点\*\*：([^\n]+)',guide)
        ref=body.split('**参考答案（粉笔题库参考内容）**',1)
        reference=ref[1].split('**参考答案说明**',1)[0].split('**解析**',1)[0].split('</details>',1)[0] if len(ref)>1 else ''
        reference=re.sub(r'!\[[^\]]*\]\([^)]*\)', '',reference).strip()
        q={'id':key,'year':year,'category':'A','number':number,**index[key], 'prompt':clean(prompt), 'requirements':clean(requirements),
           'requirementsHtml':md(requirements),'scope':nums,'materials':[{'id':n,'paragraphs':mats[n]} for n in nums],
           'limit':int(numlimit[1]) if numlimit else None,'strictLimit':'不超过' in requirements,
           'orientation':clean(orientation[1]) if orientation else '', 'guide':md(guide),
           'pitfalls':clean(pitfalls[1]) if pitfalls else '', 'reference':md(reference),
           'source':source['source_url'],'sourceHash':hashlib.sha256(path.read_bytes()).hexdigest(),
           'lesson':lesson(MAP[key]) if key in MAP else None,'bridges':[]}
        for seed in seeds.get(key,[]):
            matches=[(m['id'],i,p) for m in q['materials'] for i,p in enumerate(m['paragraphs']) if seed['needle'] in p]
            if not matches:raise ValueError(f'依据未在题目材料内找到: {key} {seed["needle"]}')
            mat,idx,para=matches[0]
            q['bridges'].append({**seed,'material':mat,'paragraph':idx,'sourceText':para})
        questions.append(q)
assert len(questions)==40

new_seeds=json.loads((ROOT/'data/teaching/a2026_bridges.json').read_text(encoding='utf-8'))
for q in load_supplement(ROOT, md, lesson, clean):
    for seed in new_seeds[q['id']]:
        matches=[(m['id'],i,p) for m in q['materials'] for i,p in enumerate(m['paragraphs']) if seed['needle'] in p]
        assert matches, f"Missing material evidence: {q['id']} {seed['needle']}"
        mat,idx,para=matches[0]
        q['bridges'].append({**seed,'material':mat,'paragraph':idx,'sourceText':para})
    questions.append(q)

# A question IDs remain unchanged so existing local drafts and backups still work.
# B/C questions have explicit category IDs and only curated small-question sources.
BC=ROOT/'data/papers/bc'
bc_index=json.loads((ROOT/'data/teaching/bc_questions.json').read_text(encoding='utf-8'))
bc_sources=json.loads((BC/'来源清单.json').read_text(encoding='utf-8'))
for source in bc_sources:
    path=BC/source['local_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256']
    raw=path.read_text(encoding='utf-8')
    mattext=raw.split('## 给定材料',1)[1].split('## 题目',1)[0]
    mats={int(n):[clean(p.strip()) for p in re.split(r'\n\s*\n',s.strip()) if p.strip()] for n,s in re.findall(r'^### 材料\s*(\d+)\s*\n(.*?)(?=^### 材料|\Z)',mattext,re.M|re.S)}
    blocks={int(n):s for n,s in re.findall(r'^### 第 (\d+) 题\s*\n(.*?)(?=^### 第 \d+ 题|\Z)',raw.split('## 题目',1)[1],re.M|re.S)}
    for entry in source['questions']:
        year=source['year']; category=source['category']; n=entry['number']; key=f'{year}-{category}-{n}'
        title,kind,focus=bc_index[key]
        body=blocks[n]; requirements=entry['requirements']; nums=entry['scope']
        assert entry['limit']<=600 and not any(e['number']==n for e in source['excluded'])
        ref=body.split('**参考答案（粉笔题库参考内容）**',1)[1]
        ref_parts=re.split(r'\*\*参考答案说明[：:]?\*\*',ref,maxsplit=1)
        reference=ref_parts[0].split('**解析**',1)[0].split('</details>',1)[0].strip()
        explanation=ref_parts[1].split('**解析**',1)[0].split('</details>',1)[0].lstrip('：:').strip() if len(ref_parts)>1 else ''
        if '概括' in kind:
            steps=['先在草稿上写清要提取的是做法、表现、作用还是成效。','逐个案例记录主体、关键行动与结果，再按题干要求取舍；分别概括时保留对象对应。','同类信息合并，保留能够区分案例的事实。要求一段话时用分号分层。']
            pitfall='不要把做法、成效和理念混为同一层次；不能只抄名称、数据，也不能补入自己的新建议。'
        elif kind in ['提出对策','工作思路','工作建议','问题与对策']:
            steps=['把材料里的问题、原因、已有资源列成清单。','每项措施对应一个具体问题，说明由谁做、做什么、怎样实施。','按题干任务组织答案。需要概括问题时先写问题；提出的新建议不要表述为已发生事实。']
            pitfall='不要只写加强管理等空话，不要遗漏题干的另一项任务；措施要符合给定身份与实际条件。'
        elif kind in ['语句理解','模式理解','原因分析','观点评析','事件评析','启示分析','价值分析']:
            steps=['明确被解释、评价或分析的对象，圈出题干关键词。','从材料找出行为、背景、原因与结果，说明它们怎样支持判断。','按本题任务成文：理解要解释含义，原因要说清因果，启示要转为可借鉴要求，评析要说明依据与边界。']
            pitfall='避免只有表态没有证据；不要把所有分析题机械写成同一套正反对策，也不要用题外知识替代材料。'
        else:
            steps=['明确身份、读者、用途和文种，再决定选取哪些材料。','围绕读者需要与任务要素整理事实；提纲要写具体内容，书信要体现对象与行动目的。','按要求组织结构和措辞，未知姓名、日期、联系方式依题目规定处理，不能冒充材料已经给定的信息。']
            pitfall='不要只套格式而缺少材料内容；避免写错身份、收文对象、文种或把拟定安排说成既有事实。'
        guide='### 本题审题重点\n\n'+focus+'\n\n### 从材料到作答\n\n'+'\n'.join(f'{i+1}. {v}' for i,v in enumerate(steps))
        if explanation:
            guide+='\n\n### 题库解析的结构提示\n\n以下为原题库参考解析的组织思路，非官方评分细则，使用时需回到材料核查。\n\n'+explanation
        guide+='\n\n### 写完检查\n\n'+pitfall
        questions.append({'id':key,'year':year,'category':category,'number':n,'title':title,'type':kind,'prompt':clean(entry['prompt']),
            'requirements':clean(requirements),'requirementsHtml':md(requirements),'scope':nums,
            'materials':[{'id':v,'paragraphs':mats[v]} for v in nums], 'limit':entry['limit'],'strictLimit':'不超过' in requirements,
            'orientation':focus+f'范围为材料{ "、".join(map(str,nums))}；'+clean(requirements).replace('\n',' '),
            'guide':md(guide),'pitfalls':pitfall,'reference':md(reference),'source':source['source_url'],
            'sourceHash':source['original_sha256'],'lesson':None,'bridges':[]})
assert len(questions)==105 and len({q['id'] for q in questions})==105
assert {q['id'] for q in questions if q['category']!='A'}==set(bc_index)
assert sum(q['category']=='B' for q in questions)==31
assert sum(q['category']=='C' for q in questions)==30
assert sum(bool(q['lesson']) for q in questions)==20
assert all(q['prompt'] and q['guide'] and q['materials'] and q['reference'] for q in questions)
# 逐字稿讲解精要：28 道题的 distilled lecture, keyed by question id.
# Source: user-supplied 逐字稿 docx transcripts (2023-2026 A卷, 2024-2025 B/C 小题),
# distilled in the Muse 申论研习室 space. B/C Q4 大作文 intentionally excluded.
lectures=json.loads((ROOT/'data/teaching/transcript_lectures.json').read_text(encoding='utf-8'))
assert len(lectures)==28 and set(lectures)<= {q['id'] for q in questions}
for q in questions:
    q['lecture']=lectures.get(q['id'])
# Cross-cutting chapters not bound to a single question (repo lessons 17-20 are the 2026 supplement).
chapters=[lesson(21), lesson(22)]
assert [c['title'] for c in chapters]==['21 高分合集作答思路精讲', '22 2027 名优真题讲解']
assert all(c['steps'] and c['tree'] for c in chapters)
assert all(j in {q['id'] for q in questions} for c in chapters for j in c['jumps'])
add_answer_paths(ROOT/'data/teaching/answer_paths', questions)
families = add_five_steps(ROOT, questions)
data={'version':1,'releaseVersion':(ROOT/'VERSION').read_text(encoding='utf-8').strip(),'questions':questions,'families':families,'chapters':chapters,'defaultId':'2021-1'}
encoded=json.dumps(data,ensure_ascii=False).replace('</','<\\/')
template=(APP/'src/shell.html').read_text(encoding='utf-8')
output=template.replace('/* APP_STYLE */',(APP/'src/style.css').read_text(encoding='utf-8')).replace('/* APP_SCRIPT */',(APP/'src/app.js').read_text(encoding='utf-8')).replace('"APP_DATA"',encoded)
(APP/'index.html').write_text(output,encoding='utf-8')
(DIST/'index.html').write_text(output,encoding='utf-8')
(DIST/'.nojekyll').write_text('',encoding='utf-8')
legacy=ROOT/'申论学习工具'
legacy.mkdir(exist_ok=True)
(legacy/'index.html').write_text((ROOT/'src/legacy.html').read_text(encoding='utf-8'),encoding='utf-8')
(CACHE/'data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Built {len(questions)} questions (A44/B31/C30), 20 lessons, {sum(len(q["bridges"]) for q in questions)} evidence bridges, {sum(bool(q["lecture"]) for q in questions)} transcript lectures, {len(chapters)} cross-cutting chapters; {len(output.encode("utf-8")):,} bytes')
