"""Collect fixed-revision Jiangsu B/C papers, retaining small questions only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,json,re,hashlib,time
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'data/papers/bc'
DEST.mkdir(parents=True,exist_ok=True)
REV='9ebfb7ca9ec8473391445bde3758945d8b3337a8'
API='https://api.github.com/repos/ProfessorZhi/gwy-zhenti'

def get(url):
    for attempt in range(3):
        try:
            r=requests.get(url,timeout=45);r.raise_for_status();return r
        except requests.RequestException:
            if attempt==2:raise
            time.sleep(1)

sha=REV
for name in ['省考','江苏']:
    tree=get(f'{API}/git/trees/{sha}').json()['tree']
    sha=next(x['sha'] for x in tree if x['path']==name and x['type']=='tree')
inventory=get(f'{API}/git/trees/{sha}?recursive=1').json()
assert not inventory.get('truncated'), 'Jiangsu subtree truncated'
paths=[x['path'] for x in inventory['tree'] if x['path'].endswith('.md') and '申论' in x['path'] and re.match(r'20(?:1[6-9]|2[0-5])/',x['path'])]
selected=[p for p in paths if re.search(r'申论-[BC](?:类|卷)?\.md$',p)]
(DEST/'仓库目录.json').write_text(json.dumps({'revision':REV,'all_shenlun_paths':paths,'selected_paths':selected},ensure_ascii=False,indent=2),encoding='utf-8')
print('Selected:',len(selected),flush=True)
if len(selected)!=20:
    print('\n'.join(paths),flush=True)
    raise ValueError('Expected one B and one C paper per year; inspect inventory before collecting')

def collect(p):
    year=int(p[:4]);category=re.search(r'申论-([BC])',p)[1]
    source_path='省考/江苏/'+p
    raw=get('https://raw.githubusercontent.com/ProfessorZhi/gwy-zhenti/'+REV+'/'+quote(source_path)).content
    text=raw.decode('utf-8-sig')
    title=re.search(r'^# ([^\n]+)',text,re.M)[1]
    if not re.search(r'[(（][^\n]*'+category,title):raise ValueError('Paper heading mismatch: '+title)
    mats={int(n):s.strip() for n,s in re.findall(r'^### 材料\s*(\d+)\s*\n(.*?)(?=^### 材料|^## 题目|\Z)',text,re.M|re.S)}
    question_blocks=re.findall(r'^### 第 (\d+) 题\s*\n(.*?)(?=^### 第 \d+ 题|\Z)',text.split('## 题目',1)[1],re.M|re.S)
    kept=[];excluded=[];scopes=set()
    for n,body in question_blocks:
        n=int(n);top=body.split('<details>',1)[0]
        prompt=top.strip().split('\n\n',1)[0].replace('**','').replace('\\-','-')
        requirements=top.split('作答要求：',1)[1].strip()
        length=re.search(r'(\d+)字',requirements)
        assert length, f'No length: {p} Q{n}'
        limit=int(length[1])
        # Large articles include long speeches/letters: exclude by scope and length,
        # not merely by final question number. All candidates are reviewed afterward.
        if limit>=800:
            excluded.append({'number':n,'limit':limit,'prompt':prompt,'reason':'长篇写作题，非本次小题收录范围'})
            continue
        assert limit<=600, f'Ambiguous writing length: {p} Q{n}'
        scope=re.search(r'关联材料：([^\n]+)',top)
        assert scope, f'Missing scope: {p} Q{n}'
        nums=[int(v) for v in re.findall(r'材料\s*(\d+)',scope[1])]
        assert nums and all(v in mats for v in nums), f'Broken scope {p} Q{n}'
        assert '**参考答案' in body,f'No reference {p} Q{n}'
        scopes.update(nums)
        # Image answer scans are not needed for the existing offline text reader.
        body=re.sub(r'!\[[^\]]*\]\([^)]*\)','',body)
        kept.append({'number':n,'limit':limit,'scope':nums,'prompt':prompt,'requirements':requirements,'body':body.strip()})
    assert kept, f'No small questions found: {p}'
    url='https://github.com/ProfessorZhi/gwy-zhenti/blob/'+REV+'/'+quote(source_path)
    output=f'# {year}年江苏申论{category}类小题及参考解析\n\n原卷标题：{title}\n\n[GitHub固定版本来源]({url})\n\n仅保留本次小题及其关联材料，未收录长篇写作题。题库整理版本及第三方解析，非官方评分细则。\n\n## 给定材料\n\n'
    output+='\n\n'.join(f'### 材料 {n}\n\n{mats[n]}' for n in sorted(scopes))
    output+='\n\n## 题目\n\n'+'\n\n'.join(f'### 第 {q["number"]} 题\n\n{q["body"]}' for q in kept)+'\n'
    file=f'{year}/{year}年江苏申论{category}类小题及参考解析.md'
    target=DEST/file;target.parent.mkdir(exist_ok=True)
    target.write_text(output,encoding='utf-8')
    return {'year':year,'category':category,'original_title':title,'local_file':file,'source_url':url,'source_path':source_path,'commit':REV,'original_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'questions':[{k:v for k,v in q.items() if k!='body'} for q in kept],'excluded':excluded}

with ThreadPoolExecutor(max_workers=4) as pool:
    sources=list(pool.map(collect,selected))
sources.sort(key=lambda s:(s['year'],s['category']))
assert {(s['year'],s['category']) for s in sources}=={(y,c) for y in range(2016,2026) for c in 'BC'}
(DEST/'来源清单.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf-8')
for s in sources:
    print(f"{s['year']}-{s['category']} {s['original_title']}",flush=True)
    for q in s['questions']:print(f"  KEEP Q{q['number']} {q['limit']} {q['prompt']}",flush=True)
    for q in s['excluded']:print(f"  OMIT Q{q['number']} {q['limit']} {q['prompt']}",flush=True)
