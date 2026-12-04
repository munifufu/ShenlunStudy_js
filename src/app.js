'use strict';
const DATA=JSON.parse(document.getElementById('learning-data').textContent);
const QUESTIONS=DATA.questions;
const KEY='essay'+'-learning-local-v1';
const $=s=>document.querySelector(s);
const escapeHTML=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const blank=()=>({task:'',outline:'',draft:'',revision:'',review:'',transfer:'',evidence:[],checks:[]});
let saved={version:1,current:DATA.defaultId,questions:{}},storageOK=true;
try{const raw=localStorage.getItem(KEY);if(raw){const parsed=JSON.parse(raw);if(parsed.version===1&&parsed.questions&&typeof parsed.questions==='object')saved=parsed;}}catch{storageOK=false;}
let current=QUESTIONS.find(q=>q.id===saved.current)||QUESTIONS.find(q=>q.id===DATA.defaultId);
let stage='read',material=current.scope[0],editor='draft',showAnswer=false,focused=null,selection=null;
let chapterOpen=false,MAIN_HTML='';
function highlightNeedle(text,needle){const safe=escapeHTML(text);if(!needle)return safe;const n=escapeHTML(needle);return safe.split(n).join('<mark class="needle">'+n+'</mark>');}
let toastTimer;
function state(){if(!saved.questions[current.id])saved.questions[current.id]=blank();return saved.questions[current.id];}
function persist(){saved.current=current.id;try{localStorage.setItem(KEY,JSON.stringify(saved));storageOK=true;$('#save-status').textContent='已保存到此浏览器';}catch{storageOK=false;$('#save-status').textContent='保存不可用，请导出备份';}$('#storage-info').textContent=storageOK?'草稿、摘录和笔记保存在当前浏览器。换浏览器或清理浏览器数据前，请导出备份。网页无需联网，不会上传你的答案。':'当前浏览器不允许保存本页数据。仍可编辑，但关闭前请导出全部草稿备份，下次打开后再导入。';}
function toast(message){$('#toast').textContent=message;$('#toast').style.display='block';clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').style.display='none',2800);}
function setStage(next){stage=next;showAnswer=false;selection=null;focused=null;document.querySelectorAll('[data-stage]').forEach(b=>b.setAttribute('aria-current',b.dataset.stage===stage?'step':'false'));renderWorkspace();}
function listQuestions(){const term=$('#search').value.trim().toLowerCase(),year=$('#year-filter').value,category=$('#category-filter').value,depth=$('#depth-filter').value;const filtered=QUESTIONS.filter(q=>(!$('#family-filter').value||q.method.family===$('#family-filter').value)&&(!year||q.year===+year)&&(!category||q.category===category)&&(!term||(q.title+q.type+q.prompt).toLowerCase().includes(term))&&(depth!=='deep'||q.lesson)&&(depth!=='lecture'||q.lecture)&&(depth!=='draft'||saved.questions[q.id]?.draft||saved.questions[q.id]?.revision));$('#question-list').innerHTML=filtered.length?filtered.sort((a,b)=>b.year-a.year||a.category.localeCompare(b.category)||a.number-b.number).map(q=>`<button class="question-item ${q.id===current.id?'active':''}" data-question="${q.id}" ${q.id===current.id?'aria-current="true"':''}><small>${q.year} 年 · ${q.category}卷 · 第 ${q.number} 题</small><strong>${escapeHTML(q.title)}</strong><span class="type">${escapeHTML(q.type)}${q.lesson?' · 逐步精讲':''}${q.lecture?' · 逐字稿讲解':''}</span></button>`).join(''):'<p class="empty-state">没有匹配的题目。试试更短的关键词或清除筛选。</p>';}
function renderChapters(){const el=$('#chapter-list');if(!el||!DATA.chapters)return;el.innerHTML=DATA.chapters.map((c,i)=>`<button class="question-item" data-chapter="${i}"><small>第 ${21+i} 章 · 专题课</small><strong>${escapeHTML(c.title)}</strong></button>`).join('');}
function openChapter(i){const c=DATA.chapters[i];if(!c)return;if(!MAIN_HTML)MAIN_HTML=$('#main').innerHTML;chapterOpen=true;const jumps=(c.jumps||[]).map(id=>{const q=QUESTIONS.find(x=>x.id===id);return q?`<li><button data-related="${escapeHTML(id)}">${q.year} ${q.category} 卷第 ${q.number} 题 · ${escapeHTML(q.title)}</button></li>`:'';}).join('');$('#main').innerHTML=`<section class="question-card"><div class="question-meta"><span>专题课 · 第 ${21+i} 章</span></div><h1>${escapeHTML(c.title)}</h1></section><div class="panel"><div class="panel-body"><div class="rich">${c.tree||''}${c.steps.map(s=>`<section><h3>${escapeHTML(s.title)}</h3>${s.html}</section>`).join('')}${c.answer?`<section><h3>成稿示范</h3>${c.answer}${c.answerNote||''}</section>`:''}${c.check?`<section><h3>自检</h3>${c.check}</section>`:''}${jumps?`<section><h3>对照真题</h3><ul class="related-questions">${jumps}</ul></section>`:''}</div><div class="cta-row"><button class="primary" data-close-chapter>返回本题</button></div></div></div>`;window.scrollTo({top:0});}
function closeChapter(){if(!chapterOpen)return;chapterOpen=false;$('#main').innerHTML=MAIN_HTML;renderQuestion();listQuestions();renderWorkspace();}
function choose(id){if(chapterOpen){chapterOpen=false;$('#main').innerHTML=MAIN_HTML;}const q=QUESTIONS.find(x=>x.id===id);if(!q)return;current=q;material=q.scope[0];focused=null;editor='draft';persist();renderQuestion();listQuestions();setStage('read');$('#library-content').classList.remove('open');$('#library-toggle').setAttribute('aria-expanded','false');window.scrollTo({top:0,behavior:'smooth'});}
function renderQuestion(){$('#question-title').textContent=current.title;$('#question-prompt').textContent=current.prompt;$('#question-meta').innerHTML=`<span>${current.year}年江苏 ${current.category} 类 · 第${current.number}题</span><span>${escapeHTML(current.type)}</span><a href="${escapeHTML(current.source)}" target="_blank" rel="noopener noreferrer">${escapeHTML(current.sourceLabel||'查看真题来源')}</a>`;$('#question-requirements').innerHTML=`<div>作答范围：材料 ${current.scope.join('、')}</div>${current.requirementsHtml}${current.sourceNote?`<p class="reference-note source-note">${escapeHTML(current.sourceNote)}</p>`:''}`;}
function materialsPanel(){return `<section class="panel reader" aria-label="原题给定材料"><div class="panel-head"><div><h2>给定材料</h2><p>${current.sourceNote?'回忆版整理稿':'题库原文'} · 仅展示本题关联范围</p></div></div><div class="material-tabs" role="tablist" aria-label="选择材料">${current.materials.map(m=>`<button role="tab" aria-selected="${m.id===material}" data-material="${m.id}">材料 ${m.id}</button>`).join('')}</div><div class="material-toolbar"><span>选中关键句后摘录，或收录整段依据。</span><button id="capture-selection">摘录选中文字</button></div><div class="material-scroll" id="material-scroll">${materialParagraphs()}</div></section>`;}
function materialParagraphs(){const m=current.materials.find(x=>x.id===material);return m.paragraphs.map((p,i)=>{const needle=focused?.mat===material&&focused?.p===i?focused.needle:null;const text=needle?highlightNeedle(p,needle):escapeHTML(p);return `<article class="paragraph ${focused?.mat===material&&focused?.p===i?'focused':''}" id="p-${material}-${i}"><p class="material-paragraph" data-p="${i}" data-mat="${material}" tabindex="-1">${text}</p><div class="paragraph-tools"><small>材料${material} · 第${i+1}段</small><button data-capture="${i}" data-mat="${material}">收录这段依据</button>${focused?.mat === material && focused?.p === i && focused.point !== undefined ? `<button type="button" data-open-point="${focused.point}">回到解题要点</button>` : ''}</div></article>`;}).join('');}
function renderMaterials(){const m=current.materials.find(x=>x.id===material);if(!m)return;document.querySelectorAll('[data-material]').forEach(b=>b.setAttribute('aria-selected',String(+b.dataset.material===material)));const el=$('#material-scroll');if(el){el.innerHTML=materialParagraphs();el.scrollTop=0;}}
function field(key,title,placeholder,small=''){return `<label class="field"><span>${title}</span>${small?`<small>${small}</small>`:''}<textarea data-field="${key}" placeholder="${escapeHTML(placeholder)}">${escapeHTML(state()[key])}</textarea></label>`;}
function notesHTML(){return state().evidence.length?state().evidence.map((e,i)=>`<div class="evidence-item"><div class="evidence-actions"><button data-evidence-jump="${i}">材料${e.material} · 第${e.paragraph+1}段</button><button data-remove-evidence="${i}" aria-label="移除第${i+1}条摘录">移除摘录</button></div><blockquote>${escapeHTML(e.text)}</blockquote><label class="field"><small>这段可以用来回答什么？</small><textarea data-evidence-note="${i}" placeholder="用自己的话写出它说明什么…">${escapeHTML(e.note)}</textarea></label></div>`).join(''):'<p class="empty-state">摘录会出现在这里。<br>每条依据都可以记下自己的理解。</p>';}
function familyGuide() {
    return DATA.families[current.method.family];
}

function readPanel() {
    const {method, scope, type, limit, strictLimit, prompt, requirements} = current;
    const rows = [
        ['材料范围', `材料 ${scope.join('、')}`],
        ['作答要素', method.slots],
        ['身份或视角', method.perspective],
        ['逻辑与体裁', /一段话/.test(prompt + requirements) ? `${type}，写成一个自然段` : type],
        ['篇幅与分值', `${strictLimit ? '不超过' : '约'} ${limit} 字，${method.score} 分`],
    ];
    return `<section class="panel method-panel"><div class="panel-head"><h2>读完题干，草稿上先写什么？</h2></div>
        <div class="panel-body">
        ${field('task','我需要回答什么','圈出题干里的动词、对象和角度，用一句话写下任务。')}
        <details class="inline-details" open><summary>对照本题的五项要求</summary>
        <dl class="task-dimensions">${rows.map(([label,value]) => `<dt>${label}</dt><dd>${escapeHTML(value)}</dd>`).join('')}</dl></details>
        ${field('outline','我的答题提纲','每个要素留一行，读完材料再回来补充。')}
        <details class="inline-details"><summary>本题审题提示</summary><p>${escapeHTML(current.orientation)}</p></details>
        <details class="inline-details"><summary>我的材料摘录</summary><div id="evidence-list">${notesHTML()}</div></details>
        <div class="cta-row"><button class="primary" data-go="extract">带着要素读材料</button></div></div></section>`;
}

function extractPanel() {
    const cues = current.answerPath.points.map(point => {
        const links = point.evidence.map(loc =>
            `<button class="source-jump" data-reading-source data-mat="${loc.material}" data-paragraph="${loc.paragraph}">材料 ${loc.material} · 第 ${loc.paragraph + 1} 段</button>`).join('');
        return `<li><p>${escapeHTML(point.reading)}</p><div class="point-sources">${links}</div></li>`;
    }).join('');
    return `<section class="panel method-panel"><div class="panel-head"><h2>这道题该圈哪些事实？</h2></div>
        <div class="panel-body"><p class="hint-box">${escapeHTML(familyGuide().reading)}</p>
        <details class="inline-details"><summary>遇到不同材料怎么读</summary>
        <dl class="task-dimensions"><dt>并列案例</dt><dd>换了地区或主体就另起一行，把动作和本案例的结果写在一起。</dd>
        <dt>正反冲突</dt><dd>选择同一尺度，例如服务效果，再对齐双方做法、受益人和代价。</dd>
        <dt>多方发言</dt><dd>标说话人的身份，把诉求、顾虑、已做的事和提出的办法分开。</dd>
        <dt>政策讲话</dt><dd>圈出主题词和连接词，把方向性的判断写成分论点，再到案例中寻找证据。</dd></dl></details>
        <details class="inline-details"><summary>三删、四留、一排查</summary>
        <dl class="task-dimensions"><dt>三删</dt><dd>略去无区分作用的人名地名、寒暄和重复数字。</dd>
        <dt>四留</dt><dd>圈段首尾判断、动作与结果、与事实相符的评价、转折或因果后的解释。</dd>
        <dt>一排查</dt><dd>回扫开头和末段。保留题干需要的身份、时间、条件、活动安排和参与渠道。</dd></dl></details>
        <details class="inline-details"><summary>查看本题的段落线索</summary><ul class="reading-cues">${cues}</ul></details>
        <h3>我的材料摘录</h3><div id="evidence-list">${notesHTML()}</div>
        <div class="cta-row"><button class="primary" data-go="learn">把圈出的事实写成要点</button></div></div></section>`;
}

function sampleComparison() {
    const sample = current.method.sample;
    if (!sample) return '';
    return `<section class="sample-comparison"><h3>同题考场回忆对读</h3>
        <small>《江苏申论高分合集》 · ${escapeHTML(sample.source)}（整卷自述，未经核实）</small>
        <h4>考生怎样组织</h4><p>${escapeHTML(sample.observation)}</p>
        <h4>拿自己的稿子核对</h4><p>${escapeHTML(sample.practice)}</p></section>`;
}

function transferPanel() {
    const method = current.method;
    const guide = familyGuide();
    const branches = [['题干信号', guide.signal], ['读材', guide.reading], ['落笔', guide.writing], ['变式', guide.variation]];
    const related = method.related.map(id => {
        const q = QUESTIONS.find(item => item.id === id);
        return `<li><button data-related="${escapeHTML(id)}">${q.year} ${q.category} 卷第 ${q.number} 题 · ${escapeHTML(q.title)}</button>
            <p>${escapeHTML(q.method.slots)}</p></li>`;
    }).join('');
    return `<div class="workspace"><section class="panel"><div class="panel-head"><h2>这类题的作答树</h2></div>
        <div class="panel-body"><ul class="learning-tree"><li><span>${escapeHTML(method.family)}</span><ul>
        ${branches.map(([label,value]) => `<li><strong>${label}</strong><p>${escapeHTML(value)}</p></li>`).join('')}
        </ul></li></ul></div></section>
        <section class="panel"><div class="panel-head"><h2>换一道题试试</h2></div><div class="panel-body">
        <p>本题要答的是「${escapeHTML(method.slots)}」。读下面一道题的要素，先说出要保留的写法和需要改动的一处。</p>
        <ul class="related-questions">${related}</ul>
        ${field('transfer','我的迁移笔记','下次看到什么题干信号，我会怎样读、怎样写？')}
        <div class="cta-row"><button data-go="write">回看本题草稿</button></div></div></section></div>`;
}
function bridgeHTML(b,i){return `<details class="step-card" data-bridge="${i}" ${i===0?'open':''}><summary><span class="step-tag">材料${b.material} · 第${b.paragraph+1}段</span><br>${escapeHTML(b.label)}</summary><div class="source-view"><h4>材料${b.material} · 第${b.paragraph+1}段原文</h4><p>${highlightNeedle(b.sourceText,b.needle)}</p></div><p class="study-lead">${escapeHTML(b.ask)}</p><button class="source-jump" data-jump="${i}">定位这处原材料</button><div class="bridge-steps"><div class="step"><h4>先读成白话</h4><p>${escapeHTML(b.plain)}</p></div><div class="step"><h4>再提炼判断</h4><p>${escapeHTML(b.infer)}</p></div><div class="step sentence"><h4>写成一个答案要点</h4><p>${escapeHTML(b.sentence)}</p></div></div><p class="why"><strong>为什么这样写：</strong>${escapeHTML(b.why)}</p>${i<current.bridges.length-1?`<button data-next-bridge="${i+1}">继续看下一处材料</button>`:''}</details>`;}
function answerPointHTML(point, index) {
    const sourceButtons = point.evidence.map(({material, paragraph}) =>
        `<button type="button" class="source-jump" data-point-source="${index}" data-mat="${material}" data-paragraph="${paragraph}">材料 ${material} · 第 ${paragraph + 1} 段</button>`
    ).join('');
    return `<details class="step-card answer-point" id="answer-point-${index}" ${index === 0 ? 'open' : ''}>
        <summary>${index + 1}. ${escapeHTML(point.title)}</summary>
        <div class="point-sources" aria-label="定位原文">${sourceButtons}</div>
        <div class="bridge-steps">
            <div class="step"><h4>读材料时圈什么</h4><p>${escapeHTML(point.reading)}</p></div>
            <div class="step"><h4>怎样推成要点</h4><p>${escapeHTML(point.reasoning)}</p></div>
            <div class="step sentence"><h4>落笔示例</h4><p>${escapeHTML(point.sentence)}</p></div>
        </div>
    </details>`;
}

function learnPanel() {
    const {plan, points} = current.answerPath;
    const lesson = current.lesson;
    const additionalReading = lesson
        ? `<details class="inline-details"><summary>题型树状图与精讲</summary>
               ${lesson.tree}
               ${current.bridges.map(bridgeHTML).join('')}
               ${lesson.steps.map(step => `<section class="rich"><h3>${escapeHTML(step.title)}</h3>${step.html}</section>`).join('')}
           </details>`
        : `<details class="inline-details"><summary>审题提示与参考解析</summary><div class="rich">${current.guide}</div></details>`;
    return `<section class="panel" aria-labelledby="answer-path-title">
        <div class="panel-head"><div><h2 id="answer-path-title">从材料到答案</h2><p>点段落编号可定位原文。</p></div></div>
        <div class="panel-body">
            <details class="inline-details"><summary>四道加工工序怎样用在这题</summary>
                <ol class="processing"><li><strong>压缩去水</strong>　把一段中的主体、动作和结果圈在一起，划去重复修饰。</li>
                <li><strong>同类合并</strong>　按「${escapeHTML(current.method.slots)}」归并摘录，将同一意思写一次。</li>
                <li><strong>视角转译</strong>　${escapeHTML(current.method.perspective)}。核实动作是谁做的，再决定答案的主语。</li>
                <li><strong>逻辑组装</strong>　${escapeHTML(familyGuide().writing)}</li></ol>
            </details>
            <div class="answer-route">
                <h3>整题怎么组织</h3>
                <p>${escapeHTML(plan)}</p>
                <ol class="point-outline" aria-label="本题核心要点">${points.map((point, index) =>
                    `<li><button type="button" data-open-point="${index}">${escapeHTML(point.title)}</button></li>`
                ).join('')}</ol>
            </div>
            <div class="answer-points">${points.map(answerPointHTML).join('')}</div>
            ${current.lecture?`<details class="inline-details" open><summary>逐字稿讲解精要</summary><div class="rich">${current.lecture}</div></details>`:''}
            ${additionalReading}
            <div class="cta-row"><button class="primary" data-go="write">开始写自己的答案</button></div>
        </div>
    </section>`;
}

function openAnswerPoint(index) {
    const point = $(`#answer-point-${index}`);
    if (!point) return;
    point.open = true;
    point.querySelector('summary').focus({preventScroll:true});
    point.scrollIntoView({block:'nearest'});
}

const CHECKS=['回应了题目要求的全部任务','每个要点能找到材料依据','没有改变主体、因果或适用条件','删掉了重复、空话和无依据推断','字数与文体符合本题要求'];
function countHTML(){const n=Array.from((state()[editor]||'').replace(/\s/g,'')).length;return `<span>已写 <strong>${n}</strong> 字符（含标点，不计空白）</span><span>${current.limit?`要求${current.strictLimit?'不超过':'约'} ${current.limit} 字`:''}</span>`;}
function writePanel(){return `<section class="panel"><div class="panel-head"><h2>把刚才的理解写下来</h2><div class="editor-tabs"><button data-editor="draft" class="${editor==='draft'?'active':''}">我的初稿</button><button data-editor="revision" class="${editor==='revision'?'active':''}">修改稿</button></div></div><div class="panel-body"><p class="hint-box">${escapeHTML(familyGuide().writing)}</p><label class="sr-only" for="answer-editor">${editor==='draft'?'我的初稿':'我的修改稿'}</label><textarea class="answer-editor" id="answer-editor" placeholder="先用自己的话作答。对照材料，保留关键依据。">${escapeHTML(state()[editor])}</textarea><div class="word-count" id="word-count">${countHTML()}</div><p class="why">字数仅供写作参考，不是评分。按考场答题格填写时，还需考虑标题、换行等占格。</p><details class="inline-details"><summary>回看我的提纲和材料摘录</summary><p>${escapeHTML(state().outline||'还没有提纲。可回到读题环节记录。')}</p><div id="evidence-list">${notesHTML()}</div></details>${field('review','我这次要修改什么','例如：把做法提升为理念；补齐遗漏的群体；解释案例如何支持观点。')}<div class="cta-row"><button data-go="read">回到题目材料</button><button class="primary" data-go="transfer">用同类题检验写法</button></div></div></section>`;}
function answerHTML(){if(!showAnswer)return `<div class="reference-placeholder"><h3>先给自己一次独立作答的机会</h3><p>准备好后展开示范，对照材料核查每个要点。</p><button class="primary" id="reveal-answer">展开答案与自检</button></div>`;const l=current.lesson;const caveat=current.referenceNote?`<div class="reference-note">${escapeHTML(current.referenceNote)}</div>`:current.id==='2024-3'?'<div class="reference-note">原题库参考答案称“仅有青年人参与”，但材料写的是全体党员干部参加、青年代表分享。请以材料为准。下方教学示范已避免这一误读。</div>':'';return `<div class="answer-reveal"><span class="answer-source">${l?'教学示范 · 一种可行的组织方式':'题库参考答案 · 非官方标准答案'}</span>${caveat}${l?.answerNote?`<div class="reference-note rich">${l.answerNote}</div>`:''}<div class="rich" id="sample-answer">${l?l.answer:current.reference}</div></div>${l?`<details class="inline-details"><summary>对照${escapeHTML(current.referenceLabel||'题库参考答案')}</summary><p class="why">参考答案可能存在疏漏。出现冲突时，回到材料核验。</p><div class="rich">${current.reference}</div></details>`:''}<details class="inline-details" open><summary>本题容易写偏的地方</summary><p class="why">${escapeHTML(current.pitfalls)}</p>${l?.check?`<div class="rich">${l.check}</div>`:''}</details>${sampleComparison()}<h3>交卷前再看一遍</h3><p class="why">对照「${escapeHTML(current.method.slots)}」检查是否漏答。回看首末段的条件与补充事实，确认字数和文体。</p>${CHECKS.map((c,i)=>`<div class="comparison-question"><label><input type="checkbox" data-check="${i}" ${state().checks?.includes(i)?'checked':''}>${c}</label></div>`).join('')}<p class="why">这些勾选只记录本题的自查，没有分数或打卡统计。</p>`;}
function renderWorkspace() {
    const content = $('#stage-content');
    if (stage === 'transfer') {
        content.innerHTML = transferPanel();
    } else if (stage === 'write') {
        content.innerHTML = `<div class="workspace">${writePanel()}<section class="panel"><div class="panel-head"><h2>对照与修改</h2></div>
            <div class="panel-body" id="answer-panel">${answerHTML()}</div></section></div>`;
        updateCount();
    } else {
        const panels = {read: readPanel, extract: extractPanel, learn: learnPanel};
        content.innerHTML = `<div class="workspace stage-${stage}">${materialsPanel()}${panels[stage]()}</div>`;
    }
}
function jump(mat, paragraph, point, needle) {
    if (stage === 'write') setStage('extract');
    material = mat;
    focused = {mat, p: paragraph, point, needle};
    renderMaterials();
    const target = $(`#p-${mat}-${paragraph}`);
    if (!target) return;
    if (point !== undefined) target.querySelector('.material-paragraph').focus({preventScroll:true});
    target.scrollIntoView({behavior:'smooth', block:'nearest'});
}
function updateCount(){const el=$('#word-count');if(!el)return;el.innerHTML=countHTML();el.classList.toggle('over',Boolean(current.strictLimit&&Array.from((state()[editor]||'').replace(/\s/g,'')).length>current.limit));}
function addEvidence(mat,p,text){if(!text.trim())return;if(state().evidence.some(e=>e.material===mat&&e.paragraph===p&&e.text===text)){toast('这条依据已在笔记中');return;}state().evidence.push({material:mat,paragraph:p,text,note:''});persist();if($('#evidence-list'))$('#evidence-list').innerHTML=notesHTML();toast('已摘录，可写下它说明什么');}
document.addEventListener('mouseup',()=>{const sel=window.getSelection();if(!sel||!sel.toString().trim()||!sel.rangeCount)return;const range=sel.getRangeAt(0);const parent=n=>(n.nodeType===Node.ELEMENT_NODE?n:n.parentElement)?.closest('.material-paragraph');const a=parent(range.startContainer),b=parent(range.endContainer);if(a&&a===b)selection={material:+a.dataset.mat,paragraph:+a.dataset.p,text:sel.toString().trim()};else selection=null;});
document.addEventListener('click',event=>{const b=event.target.closest('button');if(!b)return;if (b.hasAttribute('data-reading-source')) {
    jump(+b.dataset.mat, +b.dataset.paragraph);
    return;
} if (b.dataset.related) {
    if (![...document.querySelectorAll('.question-item')].some(item => item.dataset.question === b.dataset.related)) {
        for (const id of ['search', 'year-filter', 'category-filter', 'family-filter']) $('#'+id).value = '';
        $('#depth-filter').value = 'all';
    }
    choose(b.dataset.related);
    return;
} if(b.dataset.question){choose(b.dataset.question);return;}if(b.dataset.stage||b.dataset.go){setStage(b.dataset.stage||b.dataset.go);return;}if(b.dataset.material){material=+b.dataset.material;focused=null;selection=null;renderMaterials();return;}if(b.dataset.capture!==undefined){const mat=+b.dataset.mat,p=+b.dataset.capture;addEvidence(mat,p,current.materials.find(m=>m.id===mat).paragraphs[p]);return;}if(b.id==='capture-selection'){if(!selection){toast('请先在同一段材料中选中要摘录的文字');return;}addEvidence(selection.material,selection.paragraph,selection.text);selection=null;return;}if(b.dataset.pointSource!==undefined){
    jump(+b.dataset.mat,+b.dataset.paragraph,+b.dataset.pointSource);
    return;
}if(b.dataset.openPoint!==undefined){
    openAnswerPoint(+b.dataset.openPoint);
    return;
}if(b.dataset.jump!==undefined){const bridge=current.bridges[+b.dataset.jump];jump(bridge.material,bridge.paragraph,undefined,bridge.needle);return;}if(b.dataset.evidenceJump!==undefined){const e=state().evidence[+b.dataset.evidenceJump];jump(e.material,e.paragraph);return;}if(b.dataset.removeEvidence!==undefined){state().evidence.splice(+b.dataset.removeEvidence,1);persist();$('#evidence-list').innerHTML=notesHTML();return;}if(b.dataset.nextBridge!==undefined){const item=$(`[data-bridge="${b.dataset.nextBridge}"]`);if(!item)return;const bridge=current.bridges[+b.dataset.nextBridge];material=bridge.material;focused={mat:bridge.material,p:bridge.paragraph,point:undefined,needle:bridge.needle};renderMaterials();item.open=true;item.scrollIntoView({behavior:'smooth',block:'nearest'});return;}if(b.dataset.chapter!==undefined){openChapter(+b.dataset.chapter);return;}if(b.hasAttribute('data-close-chapter')){closeChapter();return;}if(b.dataset.editor){editor=b.dataset.editor;renderWorkspace();return;}if(b.id==='reveal-answer'){showAnswer=true;$('#answer-panel').innerHTML=answerHTML();return;}if(b.id==='export-note'||b.id==='export-note-inline')exportNote();});
document.addEventListener('input',event=>{const el=event.target;if(el.dataset.field){state()[el.dataset.field]=el.value;persist();}else if(el.id==='answer-editor'){state()[editor]=el.value;persist();updateCount();}else if(el.dataset.evidenceNote!==undefined){state().evidence[+el.dataset.evidenceNote].note=el.value;persist();}});
document.addEventListener('change',event=>{const el=event.target;if(el.dataset.check!==undefined){const i=+el.dataset.check;state().checks=state().checks.filter(x=>x!==i);if(el.checked)state().checks.push(i);persist();}});
function download(name,text,type){const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);}
function exportNote(){const s=state();const lines=[`# ${current.year}年江苏${current.category}类 第${current.number}题：${current.title}`,'',current.prompt,'',current.requirements,'','## 我的审题',s.task,'','## 我的提纲',s.outline,'','## 我的材料摘录'];s.evidence.forEach(e=>lines.push('',`### 材料${e.material} · 第${e.paragraph+1}段`,'',e.text,'','我的理解：'+e.note));lines.push('','## 我的初稿',s.draft,'','## 修改稿',s.revision,'','## 修改说明',s.review,'','## 我的迁移笔记',s.transfer||'','',`[${current.sourceLabel||'题库固定版本来源'}](${current.source})`);download(`${current.id}_${current.title}_学习笔记.md`,lines.join('\n'),'text/markdown;charset=utf-8');toast('已导出本题学习笔记');}
$('#export-backup').onclick=()=>{download('申论草稿备份.json',JSON.stringify({...saved,exportedAt:new Date().toISOString()},null,2),'application/json');toast('已导出全部草稿备份');};
function validBackup(input){if(!input||input.version!==1||!input.questions||typeof input.questions!=='object'||Array.isArray(input.questions))throw Error('文件不是此工具的草稿备份');const result={};for(const [id,value]of Object.entries(input.questions)){const q=QUESTIONS.find(x=>x.id===id);if(!q)continue;if(!value||typeof value!=='object')throw Error('备份中的题目数据格式不正确');const item=blank();for(const k of ['task','outline','draft','revision','review','transfer']){if(value[k]!==undefined&&(typeof value[k]!=='string'||value[k].length>100000))throw Error('备份文字格式或长度不正确');item[k]=value[k]||'';}if(value.evidence!==undefined&&!Array.isArray(value.evidence))throw Error('摘录格式不正确');if((value.evidence||[]).length>500)throw Error('摘录数量过多');item.evidence=(value.evidence||[]).map(e=>{const mat=q.materials.find(m=>m.id===e.material);if(!mat||!Number.isInteger(e.paragraph)||!mat.paragraphs[e.paragraph]||typeof e.text!=='string'||e.text.length>30000||typeof e.note!=='string'||e.note.length>100000)throw Error('摘录内容或材料位置不正确');return{material:e.material,paragraph:e.paragraph,text:e.text,note:e.note};});item.checks=Array.isArray(value.checks)?value.checks.filter(i=>Number.isInteger(i)&&i>=0&&i<CHECKS.length):[];result[id]=item;}if(!Object.keys(result).length)throw Error('备份中没有可导入的题目');return result;}
$('#import-backup').onchange=async event=>{const file=event.target.files[0];if(!file)return;try{if(file.size>10*1024*1024)throw Error('文件过大，请选择10MB以内的草稿备份');const imported=validBackup(JSON.parse(await file.text()));const ids=Object.keys(imported);const overlaps=ids.filter(id=>saved.questions[id]&&Object.values(saved.questions[id]).some(v=>Array.isArray(v)?v.length:Boolean(v)));if(overlaps.length&&!confirm(`备份会替换其中 ${overlaps.length} 道题已有的草稿与笔记。是否继续？`))return;Object.assign(saved.questions,imported);persist();renderWorkspace();listQuestions();$('#backup-result').textContent=`已导入 ${ids.length} 道题的学习内容。`;}catch(error){$('#backup-result').textContent='未导入：'+error.message;}finally{event.target.value='';}};
$('#open-settings').onclick=()=>$('#settings').showModal();$('#close-settings').onclick=()=>$('#settings').close();
$('#library-toggle').onclick=()=>{const open=$('#library-content').classList.toggle('open');$('#library-toggle').setAttribute('aria-expanded',String(open));};
$('#search').addEventListener('input',listQuestions);$('#year-filter').addEventListener('change',listQuestions);$('#category-filter').addEventListener('change',listQuestions);$('#depth-filter').addEventListener('change',listQuestions);
$('#family-filter').addEventListener('change', listQuestions);
for (const name of Object.keys(DATA.families)) $('#family-filter').add(new Option(name, name));
$('#year-filter').insertAdjacentHTML('beforeend',[...new Set(QUESTIONS.map(q=>q.year))].sort((a,b)=>b-a).map(y=>`<option value="${y}">${y} 年</option>`).join(''));
renderQuestion();listQuestions();renderChapters();renderWorkspace();persist();
