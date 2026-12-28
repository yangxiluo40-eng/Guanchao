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
        self.assertEqual(app.state()['boards']['hn']['rows'],rows)
    def test_private(self):
        for address in ['https://127.0.0.1','https://localhost','file:///etc/hosts','https://a.com/a.zip']:
            with self.assertRaises(public_sites.Rejected):public_sites.normalize(address)
    def test_model(self):
        with self.assertRaises(ValueError):engine.validate([])
    def test_feed(self):
        with self.assertRaises(ValueError):feed.clean_rows([dict(url='javascript:alert(1)')],'hn')
    def test_no_public_mode(self):
        self.assertNotIn('/api/feed',Path('server.py').read_text(encoding='utf8'))
