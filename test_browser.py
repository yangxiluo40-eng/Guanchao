"""Optional real browser smoke test with ChromeDriver, using only loopback services."""
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
from unittest.mock import patch

import server

@unittest.skipUnless(shutil.which('chromedriver') and shutil.which('google-chrome'), 'Requires Chrome and ChromeDriver')
class ChromeSmoke(unittest.TestCase):
    def test_web(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(server,'DB',Path(folder)/'test.db'):
            server.setup()
            server.record('github',[dict(title='demo/alpha',url='https://github.com/demo/alpha',desc='Vision',rank=1,heat='20')])
            server.record('weibo',[dict(title='other',url='https://weibo.com/',desc='Vision',rank=1,heat='10')])
            with server.http.server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as service:
                threading.Thread(target=service.serve_forever,daemon=True).start()
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1',0))
                    port=sock.getsockname()[1]
                driver=subprocess.Popen(['chromedriver','--port='+str(port)],stdout=subprocess.DEVNULL)
                client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                def call(path,body=None,method=None):
                    r=urllib.request.Request('http://127.0.0.1:'+str(port)+path,
                        data=json.dumps(body).encode() if body is not None else None,
                        headers={'Content-Type':'application/json'},method=method)
                    try:
                        with client.open(r,timeout=25) as response:return json.load(response)['value']
                    except urllib.error.HTTPError as err:raise AssertionError(err.read()[:500])
                session=''
                try:
                    for _ in range(60):
                        try:call('/status');break
                        except OSError:time.sleep(.1)
                    session='/session/'+call('/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':{'args':['--headless=new','--disable-dev-shm-usage','--disable-background-networking','--window-size=1400,900']}}}})['sessionId']
                    call(session+'/url',{'url':'http://127.0.0.1:'+str(service.server_port)+'/'})
                    def js(code):return call(session+'/execute/sync',{'script':code,'args':[]})
                    def click(selector):
                        for _ in range(60):
                            if js('const b=document.querySelector('+json.dumps(selector)+');if(b && !b.disabled && b.getClientRects().length){b.click();return true}return false'):return
                            time.sleep(.08)
                        self.fail(selector+' missing '+js('return document.body.innerText').strip()[:340])
                    click('[data-page=bell]')
                    click('[data-stream=new]')
                    click('#sc-editor input[value=github]')
                    js("const f=document.querySelector('#sc-editor').elements;f.namedItem('name').value='视觉';f.namedItem('any').value='vision';f.namedItem('folders').value='科研';f.namedItem('any').dispatchEvent(new Event('input',{bubbles:true}))")
                    self.assertIn('1 条',js("return document.querySelector('#sc-preview').textContent"))
                    click('#sc-editor [type=submit]')
                    self.assertEqual(js("return document.querySelectorAll('#content .line').length"),1)
                    self.assertIn('demo/alpha',js("return document.querySelector('#content').innerText"))
                    click('[data-stream=folder][data-key=科研]')
                    click('[data-page=mine]')
                    click('[data-hub=tab][data-ref=followed]')
                    click('#content details summary')
                    self.assertIn('+40',js("return document.querySelector('#content').innerText"))
                    click('#content [data-stream=less]')
                    click('#content details summary')
                    self.assertIn('-60',js("return document.querySelector('#content').innerText"))
                    click('#content [data-stream=hide]')
                    self.assertEqual(js("return document.querySelectorAll('#content .line').length"),0)
                    click('[data-hub=taste]')
                    click('#panel [data-stream=reset]')
                    click('#panel [data-hub=saveTaste]')
                    click('#content [data-stream=goto]')
                    click('[data-stream=edit]')
                    click('#sc-editor [name=feed]')
                    click('#sc-editor [type=submit]')
                    self.assertEqual(js("return document.querySelectorAll('#content .line').length"),1)
                    click('[data-page=mine]')
                    self.assertEqual(js("return document.querySelectorAll('#content .line').length"),0)
                    click('[data-hub=tab][data-ref=all]')
                    self.assertEqual(js("return document.querySelectorAll('#content .line').length"),2)
                    click('[data-hub=access]')
                    click('#h-default')
                    self.assertEqual(js("return document.querySelector('#h-default').options.length"),3)
                    def choose(selector,value):
                        js('const e=document.querySelector('+json.dumps(selector)+');e.value='+json.dumps(value)+';e.dispatchEvent(new Event("change",{bubbles:true}))')
                    def wait_closed():
                        for _ in range(80):
                            if not js("return document.querySelector('dialog').open"):return
                            time.sleep(.05)
                        self.fail(js("return document.querySelector('#h-error')?.textContent"))
                    self.assertFalse(js("return !!document.querySelector('#token-github').getClientRects().length"))
                    choose('#h-default','mixed')
                    click('#token-github')
                    self.assertIsNone(js("return document.querySelector('#token-bili')"))
                    choose('[data-site=gitlab] select','account')
                    click('#token-gitlab')
                    js("document.querySelector('#token-github').value='not-a-real-token'")
                    choose('#h-default','anonymous')
                    self.assertEqual(js("return document.querySelector('#token-github').value"),'')
                    click('[data-site=gitlab] [value=stars]')
                    js("const t=document.querySelector('#token-gitlab');t.value='browser-test-token';t.dispatchEvent(new Event('input',{bubbles:true}));window.confirm=()=>true")
                    self.assertEqual(js("return document.querySelector('[data-hub=saveAccess]').textContent"),'绑定并保存')
                    click('[data-hub=saveAccess]')
                    wait_closed()
                    click('[data-hub=access]')
                    click('#token-gitlab')
                    self.assertEqual(js("return document.querySelector('#token-gitlab').value"),'')
                    self.assertEqual(js("return document.querySelector('[data-site=gitlab] .h-binding').dataset.status"),'pending')
                    self.assertTrue(js("return document.querySelector('[data-site=gitlab] [value=stars]').checked"))
                    self.assertFalse(js("return JSON.stringify(localStorage).includes('browser-test-token')"))
                    click('[data-site=gitlab] [name=remove]')
                    choose('[data-site=gitlab] select','anonymous')
                    click('[data-hub=saveAccess]')
                    wait_closed()
                    js('delete window.confirm')
                    click('[data-hub=extensions]')
                    click('[data-hub=gallery]')
                    click('[data-hub=install]')
                    click('[data-hub=details]')
                    self.assertTrue(js("return document.querySelector('#panel').innerText.includes('gc.vision')"))
                    click('[data-do=close]')
                    # Authorize once, with a fixture injected through the extension handoff.
                    self.assertEqual(js("return Object.keys(state.boards).filter(s=>Reader.provider(new URL(state.boards[s].home).hostname)===s).length"),13)
                    click('[data-reader=choose]')
                    click('[data-reader=bili]')
                    def send_page(host):
                        js("window.postMessage({type:'gc-visible-links',data:{host:"+json.dumps(host)+",rows:[{title:'Private sample',url:'https://www.bilibili.com/video/test?secret=hide'},{title:'bad',url:'javascript:void(0)'}]}},location.origin)")
                    send_page('bilibili.com.example.org')
                    for _ in range(40):
                        if js("return document.querySelector('#r-status').textContent.includes('不匹配')"):break
                        time.sleep(.05)
                    self.assertTrue(js("return document.querySelector('#r-import').disabled"))
                    capture=(Path(__file__).parent/'browser-addon'/'capture.js').read_text(encoding='utf8')
                    # A dynamically created link, a hidden link and a forbidden protocol.
                    js("const location=new URL('https://www.bilibili.com/');const node=document.createElement('article');document.body.append(node);node.innerHTML='<a href=\"https://www.bilibili.com/video/test?secret=hide\">Private sample</a><a hidden href=\"https://www.bilibili.com/hidden\">hidden</a><a href=\"javascript:void(0)\">bad</a>';"+capture+";const pkt=captureLinks();node.remove();pkt.rows=pkt.rows.filter(t=>['Private sample','bad','hidden'].includes(t.title));window.postMessage({type:'gc-visible-links',data:pkt},window.location.origin)")
                    click('#gc-reader .r-filters summary')
                    js("const i=document.querySelector('#r-any');i.value='sample';i.dispatchEvent(new Event('input',{bubbles:true}))")
                    click('#r-save')
                    click('#r-forget')
                    click('#r-all')
                    self.assertEqual(js("return document.querySelectorAll('#r-list input').length"),1)
                    click('#r-import')
                    self.assertIn('Private sample',js("return document.querySelector('#content').innerText"))
                    self.assertNotIn('?',js("return document.querySelector('#content a').href"))
                    self.assertFalse(js("return JSON.stringify(localStorage).includes('Private sample')"))
                    click('[data-hub=clear]')
                    click('[data-hub=tab][data-ref=all]')
                    click('[data-work=list]')
                    click('#panel [data-work=new]')
                    js("const e=document.querySelector('#w-url');e.value='https://www.kuaishou.com';e.dispatchEvent(new Event('input',{bubbles:true}))")
                    self.assertIn('快手',js("return document.querySelector('#w-mode').innerText"))
                    choose('#w-access','account')
                    self.assertTrue(js("return document.querySelector('[data-work=detect]').hidden"))
                    click('[data-work=render]')
                    click('#r-close')
                    click('#panel [data-work=list]')
                    click('[data-work=demo]')
                    click('[data-work=map][data-key=a]')
                    click('#w-assist summary')
                    js("document.querySelector('#w-request').value='只看潮汐，最多 5 条，每小时'")
                    click('[data-work=suggest]')
                    self.assertEqual(js("return document.querySelector('#w-include').value"),'潮汐')
                    self.assertEqual(js("return document.querySelector('#w-minutes').value"),'60')
                    click('[data-work=preview]')
                    click('[data-work=save]')
                    click('[data-work=items]')
                    click('#panel [data-work=list]')
                    click('[data-work=refresh]')
                    click('[data-work=edit]')
                    click('[data-work=detect]')
                    click('#w-private')
                    js("const s=document.querySelector('#w-private');s.value='no';s.dispatchEvent(new Event('input',{bubbles:true}))")
                    click('[data-work=preview]')
                    click('[data-work=save]')
                    click('[data-work=export]')
                    click('#panel [data-work=list]')
                    click('[data-work=edit]')
                    click('[data-do=close]')
                    click('#sunDock')
                    click('[data-studio=chatPrefs]')
                    click('#faceReset')
                    js("document.querySelector('#gc-request').value='做摘要，最多5条'")
                    click('[data-studio=preparePlan]')
                    self.assertIn('最多5条',js("return document.querySelector('.gc-thread').innerText"))
                    click('[data-studio=minimize]')
                    click('#sunDock')
                    click('#gc-request')
                    self.assertIn('请指明',js("return document.querySelector('.gc-thread').innerText"))
                    js("document.querySelector('#gc-request').value='微博'")
                    click('[data-studio=preparePlan]')
                    self.assertTrue(js("return !!document.querySelector('.gc-plan') && !document.querySelector('dialog').open"))
                    self.assertIn('微博',js("return document.querySelector('.gc-thread').innerText"))
                    click('[data-studio=subscribePlan]')
                    self.assertTrue(js("return document.querySelector('#sc-editor input[value=weibo]').checked"))
                    click('#sc-editor [data-do=close]')
                    click('[data-studio=newChat]')
                    click('[data-studio=minimize]')
                    click('[data-page=boards]')
                    click('[data-layout=sticky]')
                    self.assertTrue(js("return document.querySelector('#switcher').classList.contains('fixed-bar')"))
                    click('[data-layout=manage]')
                    click('[data-layout=pin][data-id=github]')
                    click('[data-layout=hide][data-id=github]')
                    click('[data-layout=restore][data-id=github]')
                    click('[data-do=close]')
                    self.assertEqual(js("return document.querySelector('.platforms [data-board]').dataset.board"),'github')
                    click('.platforms [data-platform=github]')
                    self.assertFalse(js("return !!localStorage.getItem('gc341.boardMemory')"))
                    click('#sunDock')
                    click('[data-studio=chatPrefs]')
                    js("document.querySelector('#gc-remember').click()")
                    click('[data-studio=minimize]')
                    click('.platforms [data-platform=github]')
                    self.assertEqual(js("return JSON.parse(localStorage.getItem('gc341.boardMemory')).counts.github"),1)
                    click('#sunDock')
                    click('[data-studio=chatPrefs]')
                    self.assertTrue(js("return document.querySelector('#gc-attach').disabled"))
                    js("document.querySelector('#gc-remember').click()")
                    self.assertFalse(js("return !!localStorage.getItem('gc341.boardMemory')"))
                    js("toast('提示测试')")
                    self.assertLess(js("return document.querySelector('#toast').getBoundingClientRect().top"),55)
                    # Mock the providers, not the UI, API, policy or quota checks.
                    click('[data-studio=minimize]')
                    fixtures=dict(localOnly=True,models=[
                        dict(id='local1',model='demo',url='http://127.0.0.1:11434/v1/chat/completions'),
                        dict(id='cloud1',model='demo',url='https://example.org/v1/chat/completions',inputPrice=1,outputPrice=1),
                        dict(id='nokey',model='demo',url='http://localhost:1234/v1/chat/completions',keyEnv='GC_KEY_BROWSER_TEST_MISSING')
                    ])
                    def wait_status(mid,status):
                        for _ in range(70):
                            if js("return document.querySelector('#check-"+mid+" [data-status]')?.dataset.status")==status:return
                            time.sleep(.06)
                        self.fail(mid+' expected '+status+' '+js("return document.querySelector('#panel').innerText").strip()[:900])
                    with patch.object(server.engine,'settings',return_value=fixtures),patch.object(server.engine,'invoke',side_effect=['OK',OSError('offline'),'OK']) as invoke:
                        js("window.confirm=()=>true")
                        def open_models():
                            click('[data-studio=home]')
                            click('[data-studio=models]')
                        open_models()
                        click('[data-studio=modelTest][data-id=cloud1]')
                        wait_status('cloud1','skip')
                        click('[data-studio=modelTest][data-id=nokey]')
                        wait_status('nokey','skip')
                        invoke.assert_not_called()
                        click('[data-studio=modelTest][data-id=local1]')
                        wait_status('local1','ok')
                        self.assertIn('连接成功',js("return document.querySelector('#check-local1').innerText"))
                        click('[data-studio=modelTest][data-id=local1]')
                        wait_status('local1','bad')
                        self.assertNotIn('连接成功',js("return document.querySelector('#check-local1').innerText"))
                        fixtures['localOnly']=False
                        click('[data-do=close]')
                        open_models()
                        click('[data-studio=modelTest][data-id=cloud1]')
                        wait_status('cloud1','ok')
                        wait_status('local1','bad')
                        self.assertEqual(invoke.call_count,3)
                        self.assertTrue(js("return !!document.querySelector('#check-cloud1').innerText.includes('ms')"))
                        click('[data-studio=modelEdit][data-id=cloud1]')
                        self.assertTrue(js("return !!document.querySelector('[data-studio=modelSaveTest]')"))
                        click('[data-do=close]')
                        click('#sunDock')
                        click('#gc-planner')
                        js("const s=document.querySelector('#gc-planner');s.value='api-cloud1';s.dispatchEvent(new Event('change',{bubbles:true}));window.confirm=()=>{throw Error('unexpected dialog')}")
                        self.assertIn('example.org',js("return document.querySelector('#gc-send-hint').innerText"))
                        self.assertTrue(js("const b=document.querySelector('#gc-chat').getBoundingClientRect();return b.left>innerWidth/2 && b.top===0 && b.height>innerHeight-5"))
                        plan=dict(goal='总结 GitHub 目标检测项目',name='项目摘要',plugin='digest',sources=['github'],any=['yolo'],limit=5)
                        invoke.side_effect=[json.dumps(dict(question='哪个视觉方向？')),json.dumps(dict(question='最多几条？')),json.dumps(plan),json.dumps(dict(plan,limit=3))]
                        def say(message,expected):
                            js("const t=document.querySelector('#gc-request');t.value="+json.dumps(message)+";t.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))")
                            for _ in range(70):
                                self.assertFalse(js("return document.querySelector('dialog').open"))
                                if js("return !document.querySelector('.gc-thinking') && document.querySelector('#gc-log').innerText.includes("+json.dumps(expected)+")"):return
                                time.sleep(.08)
                            self.fail(js("return document.querySelector('#gc-chat').innerText")[:800])
                        say('总结 GitHub 上好的视觉训练模型项目','哪个视觉方向？')
                        say('目标检测','最多几条？')
                        say('5条','最多 5 条')
                        say('改为3条','最多 3 条')
                        self.assertEqual(invoke.call_count,7)
                        for part in ['GitHub','哪个视觉方向','目标检测','最多几条','5条','改为3条']:
                            self.assertIn(part,invoke.call_args.args[2])
                        self.assertEqual(js("return document.querySelectorAll('.gc-plan').length"),1)
                        click('[data-studio=applyProposal]')
                        self.assertTrue(js("return !!document.querySelector('dialog[open] #st-form') && !document.querySelector('#gc-chat')"))
                finally:
                    if session:call(session,method='DELETE')
                    driver.terminate()
                    driver.wait(timeout=8)
                    service.shutdown()
