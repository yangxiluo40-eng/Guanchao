import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import server, extensions, workshop as w

class Workshop(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p=patch.object(server,'DB',Path(tmp.name)/'test.db')
        p.start()
        self.addCleanup(p.stop)
        server.setup()
        self.scan=self.call('detect',url=w.DEMO)
        r=self.scan['regions'][0]
        self.c=dict(name='private name',url=w.DEMO,region=r['region'],mapping=r['mapping'],
                    include='潮汐,开源',exclude='开源',minutes=15,limit=10,private=True,ai=False)

    def call(self,action,**b):return w.route(action,b,server.db)

    def preview(self,key=''):
        return self.call('preview',scan=self.scan['scan'],config=self.c,id=key)

    def save(self):
        return self.call('save',ticket=self.preview()['ticket'])['id']

    def test_lifecycle(self):
        p=self.preview()
        self.assertEqual(len(p['items']),1)
        self.assertEqual(p['items'][0]['heat'],'930')
        key=self.call('save',ticket=p['ticket'])['id']
        with self.assertRaises(w.Rejected):self.call('save',ticket=p['ticket'])
        self.assertTrue(self.call('refresh',id=key)['ok'])
        self.assertNotIn('private name',json.dumps(server.state()))
        with self.assertRaises(w.Rejected):self.call('export',id=key)
        self.c['ai']=True
        with self.assertRaises(w.Rejected):self.preview(key)
        self.c.update(ai=False,include='')
        self.call('save',id=key,ticket=self.preview(key)['ticket'])
        self.assertEqual(self.call('list')[0]['count'],2)
        self.call('delete',id=key)
        self.assertEqual(self.call('list'),[])

    def test_public_subscription_sources(self):
        self.c.update(private=False)
        self.save()
        self.assertEqual(self.call('public'),[])  # demonstration feed stays separate
        self.c.update(private=True,url='https://example.org/personal/list')
        with patch.object(w,'fetch',return_value=w.fetch(w.DEMO)):
            self.scan=self.call('detect',url=self.c['url'])
            key=self.save()
        self.assertEqual(self.call('public'),[])
        self.c.update(private=False)
        self.call('save',id=key,ticket=self.preview(key)['ticket'])
        entry,=self.call('public')
        self.assertEqual(set(entry),{'id','name','stamp','error','rows'})
        self.assertEqual(entry['id'],key)
        self.assertEqual(len(entry['rows']),1)
        self.assertNotIn('private name',json.dumps(server.state()))
        self.c.update(private=True)
        self.call('save',id=key,ticket=self.preview(key)['ticket'])
        self.assertEqual(self.call('public'),[])

    def test_share(self):
        self.c.update(private=False,url='https://example.org/personal/list')
        with patch.object(w,'fetch',return_value=w.fetch(w.DEMO)):
            self.scan=self.call('detect',url=self.c['url'])
            key=self.save()
        m=self.call('export',id=key)
        self.assertEqual(m['config']['url'],'https://example.org/')
        self.assertEqual(extensions.validate(m),m)
        for word in ('private name','潮汐','personal','include','minutes'):self.assertNotIn(word,json.dumps(m,ensure_ascii=False))
        m['config']['token']='no'
        with self.assertRaises(w.Rejected):extensions.validate(m)

    def test_formats(self):
        self.assertEqual(w.address('https://example.org/test.json'),'https://example.org/test.json')
        self.assertEqual(w.schema(w.json_groups('{"data":[{"title":"One","url":"/1"}]}'))[0]['region'],'$.data')
        feed=w.structured('<feed><entry><title>One</title><link href="/1"/><author><name>A</name></author></entry></feed>')
        self.assertEqual(feed['feed'][0]['author'],'A')
        self.assertEqual(w.structured('<rss><channel><item><title>Two</title></item></channel></rss>')['feed'][0]['title'],'Two')
        with self.assertRaises(w.Rejected):w.structured('<!DOCTYPE x><x/>')

    def test_failed_refresh(self):
        key=self.save()
        with patch.object(w,'fetch',side_effect=w.Rejected('offline')) as f:
            w.refresh(server.db,key,True)
            f.assert_not_called()
            with patch.object(w.time,'time',return_value=9999999999):
                w.refresh(server.db,key,True)
        self.assertEqual(self.call('list')[0]['error'],'offline')
        self.assertEqual(len(self.call('items',id=key)['items']),1)

    def test_validation(self):
        for url in ['http://example.org','https://127.0.0.1/feed','https://example.org/a?token=x','https://u:p@example.org/a.json']:
            with self.assertRaises(w.Rejected):self.call('detect',url=url)
        self.c['include']='no-match'
        self.assertFalse(self.preview()['ticket'])
        self.c['cookie']='x'
        with self.assertRaises(w.Rejected):self.preview()

    def test_purge(self):
        self.save()
        p=self.preview()
        server.purge('all')
        self.assertEqual(self.call('list'),[])
        with self.assertRaises(w.Rejected):self.call('save',ticket=p['ticket'])
