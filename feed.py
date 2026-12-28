"""Trusted, operator-configured upstream. Never forward user preferences."""
import urllib.parse, urllib.request, json, time, os
from sources import SOURCES,item
from engine import NoRedirect
MODE=os.environ.get('GC_SOURCE','independent')
URL=os.environ.get('GC_FEED','')
def check():
    if MODE not in ('independent','official','mixed'):raise ValueError('Unknown GC_SOURCE')
    if MODE=='independent':return
    u=urllib.parse.urlsplit(URL)
    if not (u.hostname and (u.scheme=='https' or (u.scheme=='http' and u.hostname=='127.0.0.1')) and not (u.username or u.password or u.query or u.fragment) and u.path.endswith('/api/feed')):
        raise ValueError('GC_FEED must be an HTTPS /api/feed endpoint')
def get():
    check()
    with urllib.request.build_opener(NoRedirect()).open(URL,timeout=12) as r:
        x=json.loads(r.read(5000000))
    if x.get('version')!=1:raise ValueError()
    return x
def rows(payload,s):
    part=payload['boards'][s]
    tm=part['stamp']
    if type(tm)!=int or not time.time()-86400<tm<time.time()+60:raise ValueError()
    return tm,clean_rows(part['rows'],s)
def clean_rows(data,s,pool=False):
    results=[]
    for row in data[:180 if pool else 50]:
        link=row['url']
        u=urllib.parse.urlsplit(link)
        if u.scheme not in ('https','http') or not u.hostname or u.username or '\\' in link:continue
        t=item(s,row['title'],row.get('heat'),link,row.get('desc'))
        if not t:continue
        t['rank']=len(results)+1
        if s=='github':
            t.update(stars=int(row.get('stars',0)),language=str(row.get('language',''))[:80])
            if pool:t.update(pool=True,license=str(row.get('license',''))[:80],pushed=str(row.get('pushed',''))[:10])
        results.append(t)
    if not results:raise ValueError()
    return results
