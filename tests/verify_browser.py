"""Exercise the offline learning flow in an isolated headless browser profile."""
from pathlib import Path
import subprocess, tempfile, time, json, base64, urllib.request, shutil
import websocket
import http.server
import threading

APP=Path(__file__).resolve().parents[1]
release=(APP/'VERSION').read_text().strip()
QA=APP/'.local/qa'/release; QA.mkdir(parents=True,exist_ok=True)
browser=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
profile=Path(tempfile.mkdtemp(prefix='shenlun-qa-')).resolve()
process=None; ws=None; counter=0; errors=[]; results=[]
server=None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))

def cmd(method,params=None):
    global counter
    counter+=1; ident=counter
    ws.send(json.dumps({'id':ident,'method':method,'params':params or {}}))
    while True:
        msg=json.loads(ws.recv())
        if msg.get('method')=='Runtime.exceptionThrown': errors.append(msg['params'])
        if msg.get('id')==ident:
            if 'error' in msg: raise RuntimeError(msg['error'])
            return msg.get('result',{})

def js(expression):
    r=cmd('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
    if 'exceptionDetails' in r:raise RuntimeError(r['exceptionDetails'])
    return r.get('result',{}).get('value')

def check(name,expression):
    value=js(expression)
    assert value, f'{name}: {value}'
    results.append(name)


def navigate(url, expression):
    cmd('Page.navigate', {'url': url})
    deadline = time.time() + 20
    while not js("document.readyState==='complete' && (" + expression + ")"):
        if time.time() > deadline:
            raise TimeoutError(f'Page failed to initialize: {url}')
        time.sleep(.1)


class PagesHandler(http.server.SimpleHTTPRequestHandler):
    """Serve only dist, at the project-style subpath used by GitHub Pages."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP / 'dist'), **kwargs)

    def do_GET(self):
        if not self.path.startswith('/shenlun-study/'):
            self.send_error(404)
            return
        self.path = self.path[len('/shenlun-study'):]
        super().do_GET()

    def handle(self):
        try:
            super().handle()
        except ConnectionResetError:
            pass

    def log_message(self, *args):
        pass

try:
    process=subprocess.Popen([str(browser),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',f'--user-data-dir={profile}','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    until=time.time()+30
    while not (profile/'DevToolsActivePort').exists():
        if time.time()>until:raise TimeoutError('Chrome debugging endpoint unavailable')
        time.sleep(.2)
    port=(profile/'DevToolsActivePort').read_text().splitlines()[0]
    targets=json.load(opener.open(f'http://127.0.0.1:{port}/json'))
    target=next(x for x in targets if x['type']=='page')
    ws=websocket.create_connection(target['webSocketDebuggerUrl'],timeout=20,suppress_origin=True)
    cmd('Runtime.enable');cmd('Page.enable')
    cmd('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1100,'deviceScaleFactor':1,'mobile':False})
    cmd('Page.navigate',{'url':(APP/'index.html').as_uri()})
    until=time.time()+20
    while not js("document.readyState==='complete' && !!document.querySelector('.question-item')"):
        if time.time()>until:raise TimeoutError('App failed to initialize')
        time.sleep(.1)
    check('105题可选择',"document.querySelectorAll('.question-item').length===105")
    check('五步导航和逐题审题维度', "document.querySelectorAll('[data-stage]').length===5 && document.querySelectorAll('.task-dimensions dt').length===5")
    check('初始题目与材料范围准确',"current.id==='2021-1' && document.querySelectorAll('[data-material]').length===3 && document.querySelector('#question-prompt').textContent.includes('服务理念')")
    js("document.querySelector('#depth-filter').value='deep';listQuestions()")
    check('20道逐步精讲筛选',"document.querySelectorAll('.question-item').length===20")
    js("document.querySelector('#depth-filter').value='all';document.querySelector('#year-filter').value='2025';listQuestions()")
    check('年份筛选',"document.querySelectorAll('.question-item').length===10")
    js("document.querySelector('#family-filter').value='词句与比喻理解';document.querySelector('#family-filter').dispatchEvent(new Event('change'))")
    check('年份与题型联合筛选', "[...document.querySelectorAll('.question-item')].map(b=>b.dataset.question).join(',')==='2025-C-2'")
    js("document.querySelector('#family-filter').value='';listQuestions()")
    js("document.querySelector('#year-filter').value='';document.querySelector('#search').value='流量经济';listQuestions()")
    check('关键词搜索',"document.querySelectorAll('.question-item').length===1")
    js("document.querySelector('#search').value='';listQuestions()")
    js("document.querySelector('#category-filter').value='B';listQuestions()")
    check('B卷31道小题筛选',"document.querySelectorAll('.question-item').length===31 && [...document.querySelectorAll('.question-item')].every(x=>x.dataset.question.includes('-B-'))")
    js("document.querySelector('#category-filter').value='C';listQuestions()")
    check('C卷30道小题筛选',"document.querySelectorAll('.question-item').length===30")
    js("document.querySelector('#year-filter').value='2025';listQuestions()")
    check('卷别与年份联合筛选',"document.querySelectorAll('.question-item').length===3")
    js("document.querySelector('#category-filter').value='';document.querySelector('#year-filter').value='';listQuestions()")
    check('长篇写作已排除且200字短评保留',"QUESTIONS.filter(q=>q.category!=='A').length===61 && QUESTIONS.filter(q=>q.category!=='A').every(q=>q.limit<=400) && QUESTIONS.some(q=>q.id==='2022-B-4'&&q.limit===200) && !QUESTIONS.some(q=>q.id==='2022-B-5'||q.id==='2025-C-4')")
    check('旧A卷题号保持兼容',"QUESTIONS.filter(q=>q.category==='A').length===44 && QUESTIONS.filter(q=>q.category==='A').every(q=>q.id===q.year+'-'+q.number)")
    js("choose('2025-B-1');setStage('write');document.querySelector('#answer-editor').value='B卷独立草稿';document.querySelector('#answer-editor').dispatchEvent(new Event('input',{bubbles:true}));choose('2025-C-1');setStage('write');document.querySelector('#answer-editor').value='C卷独立草稿';document.querySelector('#answer-editor').dispatchEvent(new Event('input',{bubbles:true}));choose('2025-1')")
    check('同年同题号的ABC草稿互不覆盖',"state().draft==='' && saved.questions['2025-B-1'].draft==='B卷独立草稿' && saved.questions['2025-C-1'].draft==='C卷独立草稿'")
    js("document.querySelector('#year-filter').value='2026';listQuestions()")
    check('2026年四道A卷可筛选', "document.querySelectorAll('.question-item').length===4 && [...document.querySelectorAll('.question-item')].every(x=>x.dataset.question.startsWith('2026-'))")
    js("choose('2026-3')")
    check('2026材料范围和OCR来源可见', "current.scope.join(',')==='6' && document.querySelector('.source-note').textContent.includes('回忆版OCR') && document.querySelector('#question-meta a').textContent==='查看回忆版整理稿'")
    js("setStage('write');document.querySelector('#reveal-answer').click()")
    check('2026纠错提示与示范分开', "document.querySelector('#answer-panel .reference-note').textContent.includes('无材料依据') && !document.querySelector('#sample-answer').textContent.includes('系列科普讲座')")
    (QA/'2026桌面答案.png').write_bytes(base64.b64decode(cmd('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    check('2026教学树状路线完整', "QUESTIONS.filter(q=>q.year===2026).every(q=>q.lesson.tree.includes('learning-tree')&&q.bridges.length===3)")
    check('同题回忆和本题核对建议可见', "document.querySelector('.sample-comparison').textContent.includes('现场答疑') && document.querySelector('.sample-comparison').textContent.includes('整卷自述')")
    js("document.querySelector('#answer-editor').value='2026新题草稿';document.querySelector('#answer-editor').dispatchEvent(new Event('input',{bubbles:true}));choose('2021-1')")
    check('新增题目不覆盖旧题草稿', "!state().draft && saved.questions['2026-3'].draft==='2026新题草稿'")
    js("choose('2026-2');document.querySelector('[data-go=extract]').click();document.querySelector('.reading-cues').closest('details').open=true;document.querySelector('[data-reading-source]').click()")
    check('精读线索定位材料', "stage==='extract' && document.querySelector('#p-4-0.focused') && document.querySelector('[data-stage=extract]').getAttribute('aria-current')==='step'")
    js("document.querySelector('[data-go=learn]').click();document.querySelector('[data-go=write]').click();document.querySelector('[data-go=transfer]').click()")
    check('五步可连贯操作且保留独立作答', "stage==='transfer' && document.querySelector('.learning-tree').textContent.includes('词句与比喻理解') && document.querySelectorAll('[data-related]').length===2")
    js("const transferNote=document.querySelector('[data-field=transfer]');transferNote.value='先拆比喻，再校准视角';transferNote.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('[data-related]').click()")
    check('跨筛选可进入同题型新题', "current.id!=='2026-2' && current.method.family==='词句与比喻理解' && stage==='read' && !!document.querySelector('.question-item.active')")
    check('备份兼容新旧迁移笔记', "validBackup(saved)['2026-2'].transfer==='先拆比喻，再校准视角' && validBackup({version:1,questions:{'2026-2':{draft:'原草稿'}}})['2026-2'].transfer===''")
    js("document.querySelector('#year-filter').value='';listQuestions()")
    js("choose('2025-C-3')")
    check('题目头部显示正确卷别',"document.querySelector('#question-meta').textContent.includes('江苏 C 类')")
    check('105题材料、引导与答案均可用',"(()=>{for(const q of QUESTIONS){choose(q.id);if(document.querySelectorAll('[data-material]').length!==q.scope.length)return false;setStage('learn');if(!document.querySelector('#stage-content').textContent.trim())return false;setStage('write');if(document.querySelector('#sample-answer'))return false;document.querySelector('#reveal-answer').click();if(!document.querySelector('#sample-answer').textContent.trim())return false;}return true;})()")
    check('105题均有可展开的逐项推导', """(() => {
        for (const q of QUESTIONS) {
            choose(q.id);
            setStage('learn');
            const cards = [...document.querySelectorAll('.answer-point')];
            if (cards.length !== q.answerPath.points.length || cards.length < 3) return false;
            if (document.querySelectorAll('.point-outline button').length !== cards.length) return false;
            for (const [i, point] of q.answerPath.points.entries()) {
                if (cards[i].querySelectorAll('.bridge-steps .step').length !== 3) return false;
                if (cards[i].querySelectorAll('[data-point-source]').length !== point.evidence.length) return false;
            }
        }
        return true;
    })()""")
    js("choose('2025-B-3');setStage('learn');document.querySelector('.point-outline [data-open-point=\"2\"]').click()")
    check('目录可打开相应要点', "document.querySelector('#answer-point-2').open")
    js("document.querySelector('#answer-point-2 [data-point-source]').click()")
    check('跳到本要点引用的材料段', "document.querySelector('#p-5-3.focused .material-paragraph').textContent.includes('变通手段')")
    js("document.querySelector('.paragraph.focused [data-open-point]').click()")
    check('从原文返回同一要点', "document.activeElement === document.querySelector('#answer-point-2 summary')")
    check('49处证据均能定位到本题原文',"(()=>{let n=0;for(const q of QUESTIONS.filter(q=>q.lesson)){choose(q.id);setStage('learn');for(let i=0;i<q.bridges.length;i++){document.querySelector('[data-jump=\"'+i+'\"]').click();const b=q.bridges[i];const p=document.querySelector('.paragraph.focused .material-paragraph');if(!p||!p.textContent.includes(b.needle))return false;n++;}}return n===49;})()")
    js("choose('2021-1');document.querySelector('[data-capture=\"0\"]').click()")
    check('材料摘录',"state().evidence.length===1 && document.querySelectorAll('.evidence-item').length===1")
    js("(()=>{const p=document.querySelector('.material-paragraph');const range=document.createRange();range.setStart(p.firstChild,0);range.setEnd(p.firstChild,12);const sel=window.getSelection();sel.removeAllRanges();sel.addRange(range);document.dispatchEvent(new MouseEvent('mouseup'));document.querySelector('#capture-selection').click();})()")
    check('选中文字摘录',"state().evidence.length===2 && state().evidence[1].text.length===12")
    js("setStage('write');const input=document.querySelector('#answer-editor');input.value='数字赋能、精准服务。';input.dispatchEvent(new Event('input',{bubbles:true}));")
    check('草稿与计数',"state().draft==='数字赋能、精准服务。' && document.querySelector('#word-count strong').textContent==='10'")
    js("document.querySelector('[data-editor=\"revision\"]').click();const revise=document.querySelector('#answer-editor');revise.value='分类建库，提供定向服务。';revise.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('[data-editor=\"draft\"]').click()")
    check('初稿与修改稿相互独立',"document.querySelector('#answer-editor').value==='数字赋能、精准服务。' && state().revision==='分类建库，提供定向服务。'")
    cmd('Page.reload')
    time.sleep(.5)
    check('刷新后草稿与摘录保留',"current.id==='2021-1' && state().draft==='数字赋能、精准服务。' && state().evidence.length===2")
    js("setStage('write');document.querySelector('#reveal-answer').click();document.querySelector('[data-check=\"0\"]').click()")
    check('展开示范与逐项自检',"!!document.querySelector('#sample-answer') && state().checks.includes(0)")
    js("choose('2024-3');setStage('write');document.querySelector('#reveal-answer').click()")
    check('参考答案冲突提示',"document.querySelector('.reference-note').textContent.includes('全体党员干部')")
    check('备份验证拒绝不合法输入',"(()=>{try{validBackup({version:1,questions:{'2021-1':{draft:42}}});return false;}catch{return true;}})()")
    # Downloads are real browser actions, without a server or external assets.
    downloads=Path(tempfile.mkdtemp(prefix='export-', dir=QA))
    cmd('Page.setDownloadBehavior',{'behavior':'allow','downloadPath':str(downloads)})
    js("choose('2025-B-1');document.querySelector('#export-note').click();document.querySelector('#export-backup').click()")
    deadline=time.time()+10
    while not list(downloads.glob('*.md')) or not list(downloads.glob('*.json')):
        if time.time()>deadline:raise TimeoutError('Export did not download')
        time.sleep(.2)
    assert '江苏B类' in next(downloads.glob('*.md')).read_text(encoding='utf-8')
    assert 'B卷独立草稿' in next(downloads.glob('*.md')).read_text(encoding='utf-8')
    results.append('Markdown笔记与JSON备份可导出')
    backup=QA/'导入测试.json'
    backup.write_text(json.dumps({'version':1,'questions':{'2025-C-3':{'draft':'测试导入的草稿','revision':'','task':'','outline':'','review':'','evidence':[],'checks':[]}}},ensure_ascii=False),encoding='utf-8')
    js("delete saved.questions['2025-C-3'];document.querySelector('#open-settings').click()")
    root=cmd('DOM.getDocument')['root']['nodeId']
    file_node=cmd('DOM.querySelector',{'nodeId':root,'selector':'#import-backup'})['nodeId']
    cmd('DOM.setFileInputFiles',{'nodeId':file_node,'files':[str(backup)]})
    time.sleep(.3)
    check('备份可通过文件选择恢复',"saved.questions['2025-C-3'].draft==='测试导入的草稿' && document.querySelector('#backup-result').textContent.includes('已导入')")
    js("document.querySelector('#close-settings').click();document.querySelector('#category-filter').value='B';choose('2022-B-4');setStage('learn');window.scrollTo(0,0);document.querySelector('#toast').style.display='none'")
    time.sleep(.5)
    check('桌面页面无横向溢出',"document.documentElement.scrollWidth<=window.innerWidth")
    (QA/'桌面学习.png').write_bytes(base64.b64decode(cmd('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    cmd('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
    js("document.querySelector('#category-filter').value='C';choose('2025-C-3');window.scrollTo(0,0)")
    time.sleep(.3)
    check('手机页面无横向溢出',"document.documentElement.scrollWidth<=window.innerWidth")
    js("document.querySelector('#library-toggle').click()")
    check('手机题库可展开',"document.querySelector('#library-content').classList.contains('open')")
    js("document.querySelector('#library-toggle').click();setStage('write');document.querySelector('#reveal-answer').click()")
    check('手机写作与对照可用',"document.querySelector('#answer-editor') && document.querySelector('#sample-answer') && document.documentElement.scrollWidth<=window.innerWidth")
    js("setStage('read');window.scrollTo(0,0)")
    (QA/'手机学习.png').write_bytes(base64.b64decode(cmd('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    # Exercise migration using only this disposable browser profile.
    legacy = (APP / '申论学习工具/index.html').as_uri()
    navigate(legacy, "!!document.querySelector('#export-legacy')")
    old_data = {'version':1,'current':'2021-1','questions':{'2021-1':{'draft':'旧入口迁移测试草稿','revision':'保留修改稿','task':'保留审题','outline':'','review':'','evidence':[],'checks':[]}}}
    js('localStorage.setItem(KEY,' + json.dumps(json.dumps(old_data, ensure_ascii=False)) + ')')
    cmd('Page.reload');time.sleep(.5)
    check('旧入口检测原版本记录', "!document.querySelector('#export-legacy').disabled && document.querySelector('#status').textContent.includes('1 道题')")
    check('旧入口链接指向根目录', "document.querySelector('#new-entry').href===" + json.dumps((APP/'index.html').as_uri()))
    legacy_downloads = Path(tempfile.mkdtemp(prefix='migration-', dir=QA))
    cmd('Page.setDownloadBehavior', {'behavior':'allow','downloadPath':str(legacy_downloads)})
    js("document.querySelector('#export-legacy').click()")
    deadline = time.time() + 10
    while not list(legacy_downloads.glob('*.json')):
        if time.time() > deadline:raise TimeoutError('Legacy backup did not download')
        time.sleep(.1)
    legacy_backup = next(legacy_downloads.glob('*.json'))
    assert json.loads(legacy_backup.read_text(encoding='utf-8')) == old_data
    results.append('旧入口完整导出草稿且未清空旧存储')
    check('旧数据导出后仍保留', "JSON.parse(localStorage.getItem(KEY)).questions['2021-1'].draft==='旧入口迁移测试草稿'")
    # The clean HTTP origin models moving to a published project URL.
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), PagesHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    navigate(f'http://127.0.0.1:{server.server_port}/shenlun-study/', "!!document.querySelector('.question-item')")
    check('Pages项目子路径加载105题', "QUESTIONS.length===105 && document.querySelectorAll('.question-item').length===105 && DATA.releaseVersion===" + json.dumps(release))
    check('新网址与本地草稿隔离', "Object.values(saved.questions).every(q=>!q.draft&&!q.revision&&!q.task&&!q.outline&&!q.review&&!q.evidence.length)")
    js("document.querySelector('#open-settings').click()")
    root=cmd('DOM.getDocument')['root']['nodeId']
    file_node=cmd('DOM.querySelector',{'nodeId':root,'selector':'#import-backup'})['nodeId']
    cmd('DOM.setFileInputFiles',{'nodeId':file_node,'files':[str(legacy_backup)]})
    time.sleep(.3)
    check('旧入口备份可迁入Pages地址', "saved.questions['2021-1'].draft==='旧入口迁移测试草稿' && saved.questions['2021-1'].revision==='保留修改稿' && saved.questions['2021-1'].task==='保留审题'")
    cmd('Page.reload');time.sleep(.5)
    check('Pages地址刷新后保留迁入记录', "state().draft==='旧入口迁移测试草稿'")
    js("document.querySelector('#category-filter').value='B';listQuestions()")
    check('Pages子路径卷别筛选', "document.querySelectorAll('.question-item').length===31")
    check('Pages子路径手机布局', "document.documentElement.scrollWidth<=window.innerWidth")
    js("choose('2026-3');window.scrollTo(0,0)")
    check('2026来源提示在手机上无溢出', "document.querySelector('.source-note').textContent.includes('回忆版OCR') && document.documentElement.scrollWidth<=window.innerWidth")
    (QA/'2026手机来源.png').write_bytes(base64.b64decode(cmd('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']))
    assert not errors, errors
    results.append('无未处理浏览器脚本异常')
    (QA/'验证结果.json').write_text(json.dumps({'passed':True,'checks':results},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':True,'checks':len(results),'screenshots':['桌面学习.png','手机学习.png']},ensure_ascii=False))
finally:
    if server:
        server.shutdown()
        server.server_close()
    if ws:ws.close()
    if process:
        process.terminate()
        try:process.wait(timeout=10)
        except subprocess.TimeoutExpired:process.kill()
    # Only this newly-created, resolved temp profile is eligible for cleanup.
    assert profile.parent==Path(tempfile.gettempdir()).resolve() and profile.name.startswith('shenlun-qa-')
    try:shutil.rmtree(profile)
    except OSError:pass
