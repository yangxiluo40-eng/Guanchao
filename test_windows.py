import unittest
from unittest.mock import patch
import sources
from email.message import Message
from io import BytesIO

def response(body):
    r=BytesIO(body.encode())
    r.headers=Message()
    return r

class FeedTests(unittest.TestCase):
    def test_atom(self):
        atom='<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>CV study</title><link href="https://arxiv.org/abs/1234.12345"/><summary>Abstract</summary></entry></feed>'
        with patch.object(sources.web,'urlopen',side_effect=[response('<rss/>'),response(atom)]) as get:
            self.assertEqual(sources.download('cv')[0]['desc'],'Abstract')
            self.assertIn('/atom/cs.CV',get.call_args.args[0].full_url)
    def test_empty(self):
        with patch.object(sources.web,'urlopen',side_effect=[response('<rss/>'),response('<feed/>')]):
            with self.assertRaisesRegex(sources.SourceError,'暂无更新'):sources.download('cv')
    def test_rss(self):
        with patch.object(sources.web,'urlopen',return_value=response('<rss><channel><item><title>Paper</title><link>https://arxiv.org/abs/1234.12345</link></item></channel></rss>')) as get:
            self.assertEqual(sources.download('cv')[0]['title'],'Paper')
            self.assertEqual(get.call_count,1)
