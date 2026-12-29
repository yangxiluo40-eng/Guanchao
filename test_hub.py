import unittest, json, tempfile, io, zipfile, time
from pathlib import Path
from unittest.mock import patch
import server as app, access, extensions, model_store
from public_sites import Rejected

class Modes(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj,name,value in [(app,'DB',Path(tmp.name)/'fixture.db'),(model_store,'WINDOWS',False),(model_store,'TEMP',{})]:
            ctx=patch.object(obj,name,value);ctx.start();self.addCleanup(ctx.stop)
        app.setup()
        self.token='test-only-value-no-access'
    def call(self,action,**kwargs):
        return access.route(action,dict(provider='github',confirmed=True,**kwargs),app.db,app.catalog,app.ACTIVE,app.LOCK,app.CHANGE)
    def mode(self,m,fallback=False):
        self.call('save',default='anonymous',revision=app.state()['accessRevision'],sites=dict(github=dict(mode=m,private=['stars'],public=True,fallback=fallback)))
    def read(self):
        return self.call('read',revision=app.state()['accessRevision'])
    def inline(self,credentials,mode='mixed',revision=None):
        if revision is None:revision=app.state()['accessRevision']
        return self.call('save',default=mode,sites={s:dict(access.DEFAULT,private=['stars']) for s in ('github','gitlab')},
                         credentials=credentials,revision=revision)

    def test_inline_bind_and_replace(self):
        tokens={'github':self.token,'gitlab':'dummy-gitlab-only'}
        with patch('access.fetch') as fetch:
            result=self.inline({s:dict(method='token',token=t) for s,t in tokens.items()})
            fetch.assert_not_called()
        self.assertEqual(result['config']['revision'],1)
        for s,t in tokens.items():
            self.assertEqual(result['bindings'][s]['status'],'pending')
            self.assertNotIn(t,json.dumps(result))
            self.assertNotIn(t.encode(),app.DB.read_bytes())
            with patch('access.fetch',return_value=([],'ok','')) as fetch:
                access.route('read',dict(provider=s,confirmed=True,revision=1),app.db,app.catalog,app.ACTIVE,app.LOCK,app.CHANGE)
                fetch.assert_called_once_with(s,'stars',t)
        self.inline(dict(github=dict(method='token',token='replacement-only'),gitlab=dict(method='remove')))
        self.assertEqual(list(model_store.TEMP.values()),['replacement-only'])
        self.inline(dict(github=dict(method='remove')),mode='anonymous')
        self.assertFalse(model_store.TEMP)

    def test_inline_rollback(self):
        self.call('bind',token=self.token)
        before=self.call('info')
        with self.assertRaises(Rejected):
            self.inline(dict(github=dict(method='token',token='replacement-only'),gitlab=dict(method='token',token='bad')))
        self.assertEqual(before,self.call('info'))
        self.assertEqual(list(model_store.TEMP.values()),[self.token])

    def test_inline_no_anonymous_or_unsupported(self):
        entry=dict(method='token',token=self.token)
        with self.assertRaises(Rejected):self.inline(dict(github=entry),mode='anonymous')
        with self.assertRaises(Rejected):self.inline(dict(bili=entry))
        with self.assertRaises(Rejected):self.inline(dict(github=entry),revision=1)
        self.assertFalse(model_store.TEMP)
        self.assertEqual(app.state()['accessRevision'],0)

    def test_inline_mount(self):
        with patch.dict('os.environ',{'GC_CONTAINER':'1'}),patch('access.Path.read_text',return_value=self.token):
            result=self.inline(dict(gitlab=dict(method='mount')))
        self.assertTrue(result['bindings']['gitlab']['mount'])
        self.assertFalse(model_store.TEMP)
        self.assertNotIn(self.token,json.dumps(result))

    def test_anon_no_credentials(self):
        self.call('bind',token=self.token)
        with patch('access.fetch') as fn,self.assertRaises(Rejected):self.read()
        fn.assert_not_called()
    def test_account_stops_anonymous(self):
        self.mode('account')
        self.assertEqual(app.start(['github'])['started'],[])
        self.assertTrue(app.state()['boards']['github']['paused'])
    def test_inherit(self):
        self.call('save',default='account',revision=0,sites={'bili':dict(access.DEFAULT,mode='anonymous')})
        self.assertTrue(app.state()['boards']['zhihu']['paused'])
        self.assertFalse(app.state()['boards']['bili'].get('paused'))
    def test_mixed_separate(self):
        self.mode('mixed')
        self.call('bind',token=self.token)
        with patch('access.fetch',return_value=([dict(title='private-title')],'ok','')) as fn:
            self.assertEqual(self.read()['rows'][0]['title'],'private-title')
            fn.assert_called_once_with('github','stars',self.token)
        self.assertNotIn('private-title',json.dumps(app.state()))
        self.assertNotIn(self.token,json.dumps(self.call('info')))
        self.assertNotIn(self.token,app.DB.read_bytes().decode('utf8','ignore'))
    def test_auth_public_separate(self):
        self.mode('account')
        self.call('bind',token=self.token)
        with patch('access.fetch',return_value=([],'ok','')) as fn:self.read()
        self.assertEqual([x.args[1] for x in fn.call_args_list],['public','stars'])
    def test_expiry_opt_in(self):
        self.mode('account',True)
        self.call('bind',token=self.token)
        with patch('access.fetch',return_value=(None,'expired','')),self.assertRaises(Rejected):self.read()
        self.assertEqual(app.state()['boards']['github']['access'],'fallback')
        with patch('access.fetch') as fn,self.assertRaises(Rejected):self.read()
        fn.assert_not_called()
    def test_revoke(self):
        self.mode('mixed')
        self.call('bind',token=self.token)
        self.call('remove')
        self.assertFalse(model_store.TEMP)
        with self.assertRaises(Rejected):self.read()
    def test_stale(self):
        self.mode('mixed')
        with self.assertRaises(Rejected):self.call('save',revision=0,default='anonymous',sites={})
    def test_unavailable(self):
        with self.assertRaises(Rejected):self.call('save',revision=0,default='anonymous',sites={'bili':dict(access.DEFAULT,private=['stars'])})
    def test_no_redirect(self):
        with patch('access.http.client.HTTPSConnection') as https:
            c=https.return_value
            c.getresponse.return_value.status=302
            with self.assertRaises(Rejected):access.fetch('github','stars',self.token)
            self.assertEqual(c.request.call_count,1)
            self.assertEqual(https.call_args.args[0],'api.github.com')
    def test_gitlab(self):
        with patch('access.http.client.HTTPSConnection') as https:
            c=https.return_value
            r=c.getresponse.return_value
            r.status=200;r.read.return_value=b'[{"web_url":"https://gitlab.com/abc/project","path_with_namespace":"abc/project"}]'
            r.getheader.return_value=''
            rows,_,_=access.fetch('gitlab','member',self.token)
            self.assertEqual(rows[0]['title'],'abc/project')
            self.assertEqual(c.request.call_args.kwargs['headers']['PRIVATE-TOKEN'],self.token)
    def test_clear(self):
        self.call('bind',token=self.token)
        app.purge('all')
        self.assertFalse(model_store.TEMP)
        self.assertFalse(self.call('info')['bindings'])

class Extensions(unittest.TestCase):
    def setUp(self):
        self.m=json.loads(Path('sdk/examples/ranking.json').read_text('utf8'))
    def test_catalog(self):
        data=extensions.decode(Path('static/catalog.json').read_bytes())
        self.assertEqual(set(x['type'] for x in data),set(extensions.SCHEMA))
    def test_extra_permission(self):
        with self.assertRaises(Rejected):extensions.validate(dict(self.m,permissions=['account.read']))
    def test_code(self):
        with self.assertRaises(Rejected):extensions.validate(dict(self.m,script='example.js'))
    def test_incompatible(self):
        with self.assertRaises(Rejected):extensions.validate(dict(self.m,api=2))
    def test_zip(self):
        for path in ('plugin.json','../plugin.json'):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w') as z:z.writestr(path,json.dumps(self.m))
            if path=='plugin.json':self.assertEqual(extensions.decode(buf.getvalue()),[self.m])
            else:
                with self.assertRaises(Rejected):extensions.decode(buf.getvalue())
    def test_host_mismatch(self):
        m=json.loads(Path('sdk/examples/source.json').read_text('utf8'))
        with self.assertRaises(Rejected):extensions.validate(dict(m,permissions=['network:example.org']))
    def test_private_address(self):
        with self.assertRaises(Rejected):extensions.remote('https://127.0.0.1/plugin.json',4096)
    def test_parse(self):
        c=dict(list='data.hits',title='title',link='url')
        rows=extensions.parse_rows(b'{"data":{"hits":[{"title":"valid","url":"https://example.org/item"},{"title":"unsafe","url":"javascript:bad"}]}}',c)
        self.assertEqual(len(rows),1)
    def test_source_confirmation(self):
        with self.assertRaises(Rejected):extensions.route('read',{'manifest':self.m})
