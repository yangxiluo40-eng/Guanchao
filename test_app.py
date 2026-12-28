import unittest, tempfile, time, os
from unittest.mock import patch
from pathlib import Path
import server as app
import engine, public_sites, feed

class Checks(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        original=app.DB
        self.addCleanup(setattr,app,'DB',original)
        app.DB=Path(temp.name)/'test.db'
        app.setup()
    def test_chat_context(self):
        m=dict(id='demo',ready=True,model='demo')
        body=dict(model='demo',tag=engine.digest(m),request='用户：GitHub 项目\n助手：哪类？\n'+'视觉模型 '*400+'\n用户：只要5个')
        with patch.object(engine,'profiles',return_value={'demo':m}):
            self.assertEqual(engine.build(body,'plan')[2],body['request'])
            with self.assertRaises(public_sites.Rejected):engine.build(dict(body,request='x'*16001),'plan')
            with self.assertRaises(public_sites.Rejected):engine.build(dict(body,request=body['request']+' api_key=abc'),'plan')

    def test_plan_quota(self):
        m=dict(id='demo',ready=True,model='demo')
        body=dict(model='demo',tag=engine.digest(m),request='你：摘要，最多5条。助手：哪个平台？你：微博',confirmed=True)
        with patch.object(engine,'profiles',return_value={'demo':m}),patch.object(engine,'policy',return_value=dict(calls=0,tokens=20,cost=1)),patch.object(engine,'invoke') as send:
            quote=engine.route('plan-quote',body,app.db,app.state)
            self.assertIn('调用次数',quote['warning'])
            self.assertIn('预估 token',quote['warning'])
            self.assertNotIn('用户指南',quote['system'])
            self.assertEqual(quote['user'],body['request'])
            with self.assertRaisesRegex(public_sites.Rejected,'本次未发送'):
                engine.route('plan',body,app.db,app.state)
            send.assert_not_called()

    def test_fresh_connection_each_time(self):
        import http.server, json, threading
        calls=[]
        class Provider(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                calls.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                if len(calls)==2:
                    self.send_error(401)
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"choices":[{"message":{"content":"OK"}}]}')
        with http.server.HTTPServer(('127.0.0.1',0),Provider) as endpoint:
            thread=threading.Thread(target=endpoint.serve_forever,args=(.05,),daemon=True)
            thread.start()
            try:
                model=dict(id='local1',model='demo',url=f'http://127.0.0.1:{endpoint.server_port}/v1/chat/completions')
                with patch.object(engine,'settings',return_value=dict(models=[model])):
                    m=engine.info(app.db)['models'][0]
                    def test():
                        return engine.route('model-test',dict(model=m['id'],tag=m['tag'],confirmed=True),app.db,app.state)
                    self.assertTrue(test()['matched'])
                    with self.assertRaisesRegex(public_sites.Rejected,'401'):test()
                    self.assertTrue(test()['matched'])
                    self.assertEqual(len(calls),3)
                    self.assertTrue(all(v['max_tokens']==128 for v in calls))
            finally:
                endpoint.shutdown()
                thread.join(2)

    def test_model_feedback(self):
        m=dict(id='demo',ready=True,model='demo')
        body=dict(model='demo',tag=engine.digest(m),confirmed=True)
        with patch.object(engine,'profiles',return_value={'demo':m}),patch.object(engine,'invoke',side_effect=['OK','hello',engine.urllib.error.HTTPError('https://example.org',401,'bad',{},None)]):
            self.assertTrue(engine.route('model-test',body,app.db,app.state)['matched'])
            self.assertFalse(engine.route('model-test',body,app.db,app.state)['matched'])
            with self.assertRaisesRegex(public_sites.Rejected,'401.*密钥'):
                engine.route('model-test',body,app.db,app.state)

    def test_rates(self):
        app.save_config(dict(minutes=17,enabled=['github','hn','it'],intervals={'github':9,'hn':0}))
        self.assertEqual(app.periods(app.state()),dict(github=9,hn=0,it=1020))
    def test_invalid(self):
        for value in (-1,True,1.4,604801):
            with self.assertRaises(ValueError):
                app.save_config(dict(minutes=0,enabled=['github'],intervals={'github':value}))
    def test_no_cooldown(self):
        app.record('hn',None)
        with patch('server.threading.Thread'):
            try:
                self.assertEqual(app.start(['hn','hn'])['started'],['hn'])
                self.assertEqual(app.start(['hn'])['started'],[])
            finally:app.ACTIVE.clear()
    def test_cache(self):
        t=int(time.time())
        rows=[dict(title='entry',rank=1,heat='1')]
        app.record('hn',rows,stamp=t-120)
        app.record('hn',rows,stamp=t)
        app.record('hn',None,'offline')
        self.assertEqual(len(app.history('hn','entry')),1)
        self.assertEqual(app.state()['boards']['hn']['rows'],[dict(rows[0],previousRank=1,delta=0)])
    def test_private(self):
        for address in ['https://127.0.0.1','https://localhost','file:///etc/hosts','https://a.com/a.zip']:
            with self.assertRaises(public_sites.Rejected):public_sites.normalize(address)
    def test_model(self):
        with self.assertRaises(ValueError):engine.validate([])
    def test_feed(self):
        with self.assertRaises(ValueError):feed.clean_rows([dict(url='javascript:alert(1)')],'hn')
    def test_no_public_mode(self):
        self.assertNotIn('/api/feed',Path('server.py').read_text(encoding='utf8'))
    def test_two_manual_same_second(self):
        rows=[dict(title='A',rank=1),dict(title='B',rank=2)]
        with patch('server.time.time',return_value=int(time.time())):
            app.record('hn',rows)
            app.record('hn',[dict(title='B',rank=1),dict(title='A',rank=2),dict(title='C',rank=3)])
            board=app.state()['boards']['hn']
            self.assertEqual(board['previousStamp'],board['stamp'])
            self.assertEqual([t['delta'] for t in board['rows']],[1,-1,'new'])
    def test_flat_same_minute(self):
        rows=[dict(title='A',rank=1)]
        app.record('hn',rows)
        app.record('hn',rows)
        self.assertEqual(app.state()['boards']['hn']['rows'][0]['delta'],0)
    def test_failure_keeps_comparison(self):
        app.record('hn',[dict(title='A',rank=4)])
        app.record('hn',[dict(title='A',rank=2)])
        app.record('hn',None,'error')
        self.assertEqual(app.state()['boards']['hn']['rows'][0]['previousRank'],4)
    def test_no_comparison_after_purge(self):
        app.record('hn',[dict(title='A',rank=4)])
        app.record('hn',[dict(title='A',rank=2)])
        app.purge('all')
        with app.db() as c:self.assertFalse(c.execute('select * from prior').fetchall())
