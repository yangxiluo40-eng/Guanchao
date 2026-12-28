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
                    click('[data-page=mine]')
                    click('[data-hub=access]')
                    click('#h-default')
                    self.assertEqual(js("return document.querySelector('#h-default').options.length"),3)
                    click('[data-do=close]')
                    click('[data-hub=extensions]')
                    click('[data-hub=gallery]')
                    click('[data-hub=install]')
                    click('[data-hub=details]')
                    self.assertTrue(js("return document.querySelector('#panel').innerText.includes('gc.vision')"))
                    click('[data-do=close]')
                    click('[data-work=list]')
                    click('[data-work=demo]')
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
                    click('#faceReset')
                    js("document.querySelector('#gc-request').value='做摘要，最多5条'")
                    click('[data-studio=preparePlan]')
                    self.assertIn('最多5条',js("return document.querySelector('.gc-thread').innerText"))
                    click('[data-do=close]')
                    click('#sunDock')
                    click('#gc-request')
                    self.assertIn('请指明',js("return document.querySelector('.gc-thread').innerText"))
                    js("document.querySelector('#gc-request').value='微博'")
                    click('[data-studio=preparePlan]')
                    click('[data-studio=revise]')
                    self.assertIn('微博',js("return document.querySelector('.gc-thread').innerText"))
                    click('[data-studio=newChat]')
                    click('[data-do=close]')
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
                    click('#sunProfile')
                    js("document.querySelector('#gc-remember').click()")
                    click('[data-do=close]')
                    click('.platforms [data-platform=github]')
                    self.assertEqual(js("return JSON.parse(localStorage.getItem('gc341.boardMemory')).counts.github"),1)
                    click('#sunDock')
                    click('#gc-attach')
                    js("document.querySelector('#gc-remember').click()")
                    self.assertFalse(js("return !!localStorage.getItem('gc341.boardMemory')"))
                    js("toast('提示测试')")
                    self.assertLess(js("return document.querySelector('#toast').getBoundingClientRect().top"),55)
                    # Mock the providers, not the UI, API, policy or quota checks.
                    click('[data-do=close]')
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
                finally:
                    if session:call(session,method='DELETE')
                    driver.terminate()
                    driver.wait(timeout=8)
                    service.shutdown()
