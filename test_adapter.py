"""Offline response fixtures. No third-party accounts, tokens or network required."""
from email.message import Message
from unittest import TestCase
from unittest.mock import patch,MagicMock
import access,public_sites,workshop
from sources import SOURCES
import json

class AdapterTest(TestCase):
    def inspect(self,body,mime=None,status=200,url='https://example.org/stories'):
        headers=Message()
        if mime:headers['Content-Type']=mime
        r=MagicMock(status=status,length=None,headers=headers)
        r.getheader.side_effect=headers.get
        r.read1.side_effect=[body.encode(),b'']
        with patch.object(public_sites,'public_ips',return_value=[(1,())]),patch.object(public_sites,'PinnedHTTPS') as con:
            con.return_value.getresponse.return_value=r
            return workshop.route('inspect',dict(url=url),None)
    def test_content_detection(self):
        for mime in ('application/json','application/vnd.post+json','text/html','text/plain','application/octet-stream',None):
            result=self.inspect(' {"items":[{"title":"A","url":"/a"}]}',mime)
            self.assertEqual(result['meta']['kind'],'JSON')
            self.assertEqual(result['regions'][0]['region'],'$.items')
        self.assertIn('error',self.inspect('{"message":"login required"}','application/json'))
        self.assertIn('error',self.inspect('bad','application/pdf'))
        self.assertIn('error',self.inspect('no','text/plain'))
    def test_json_url_validation(self):
        self.assertEqual(workshop.address('https://example.org/data.JSON'),'https://example.org/data.JSON')
        for url in ('https://127.0.0.1/x.json','https://example.org/key.json?t=2','https://example.org/file.zip'):
            with self.assertRaises(public_sites.Rejected):workshop.address(url)
    def test_diagnostics(self):
        for code in (401,403,429):
            self.assertIn(str(code),self.inspect('',status=code)['error'])
        missing=self.inspect('<html><script>fetch()</script><link rel="alternate" type="application/rss+xml" href="/rss"></html>','text/html')
        self.assertEqual(missing['meta']['feeds'],['https://example.org/rss'])
        self.assertIn('浏览器',missing['error'])
        self.assertIn('登录',self.inspect('<html><input type=password></html>','text/html')['error'])
    def test_syndication(self):
        result=self.inspect('<feed><entry><title>One</title><link href="/story"/></entry></feed>','text/plain')
        self.assertEqual(result['meta']['kind'],'RSS / Atom')
    def test_images_and_examples(self):
        result=self.inspect('<article><a href="/story">One</a><img src="/a.jpg"></article>','text/html')
        region=result['regions'][0]
        self.assertEqual(region['examples'][0]['a'],'One')
        groups=workshop.recall(result['scan'],'scan')[1]
        row=workshop.extract(dict(url=result['url'],mapping=region['mapping'],region=region['region'],include='',exclude='',limit=5),groups)[0]
        self.assertEqual(row['image'],'https://example.org/a.jpg')
    def test_v2ex(self):
        with patch('access.http.client.HTTPSConnection') as https:
            response=https.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps({'result':[{'text':'<b>Reply</b>'}]}).encode()
            rows,status,_=access.fetch('v2ex','notifications','fake-for-unit-tests')
            self.assertEqual((rows[0]['title'],status),('Reply','ok'))
            request=https.return_value.request.call_args
            self.assertEqual(request.args,('GET','/api/v2/notifications'))
            self.assertEqual(request.kwargs['headers']['Authorization'],'Bearer fake-for-unit-tests')
            self.assertEqual(https.call_args.args[0],'www.v2ex.com')
