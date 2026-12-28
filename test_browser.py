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
                finally:
                    if session:call(session,method='DELETE')
                    driver.terminate()
                    driver.wait(timeout=8)
                    service.shutdown()
