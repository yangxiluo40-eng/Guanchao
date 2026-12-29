"""Guanchao. Run with Python 3.10+; all dependencies are in the standard library."""
import argparse
import engine,feed,access,extensions,workshop
import secrets
from public_sites import inspect_site, Rejected
from sources import Source,active_projects
import contextlib
import http.server
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import asdict
from pathlib import Path

from sources import SOURCES, download, item, SourceError

ROOT = Path(__file__).resolve().parent
EDITION=(ROOT/'edition.txt').read_text('utf-8-sig').strip() if (ROOT/'edition.txt').exists() else 'windows'
if os.name=='nt' and os.getenv('GC_CONTAINER')!='1':EDITION='windows'
if EDITION not in ('docker','windows'): raise ValueError('Unknown edition')
CONTAINER=EDITION=='docker' and os.getenv('GC_CONTAINER')=='1'
DB=ROOT/'data'/'guanchao.sqlite3'
feed.check()
ACTIVE = set()
PENDING = {}
MAX_SITES = 12
SITE_WORKERS = threading.BoundedSemaphore(2)
LOCK = threading.RLock()
CHANGE = threading.Event()
STATIC = {'/reader.js':('reader.js','text/javascript'),'/streams.js':('streams.js','text/javascript'),'/workshop.js':('workshop.js','text/javascript'),'/hub.js':('hub.js','text/javascript'),'/hub.css':('hub.css','text/css'),'/catalog.json':('catalog.json','application/json'),'/sun.png':('sun.png','image/png'),'/assistant.js':('assistant.js','text/javascript'),'/guide.txt':('guide.txt','text/plain'),'/assistant-prompt.txt':('assistant-prompt.txt','text/plain'),'/plugins.js':('plugins.js','text/javascript'),'/criteria.js':('criteria.js','text/javascript'),'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),
          '/style.css':('style.css','text/css'),'/coast.svg':('coast.svg','image/svg+xml'),
          '/mark.svg':('mark.svg','image/svg+xml')}

def dump(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))

@contextlib.contextmanager
def db():
    with contextlib.closing(sqlite3.connect(DB,timeout=12)) as c:
        c.row_factory=sqlite3.Row
        with c:
            yield c

def setup():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with db() as c:
        c.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA secure_delete=ON;
        CREATE TABLE IF NOT EXISTS github_pool (id INTEGER PRIMARY KEY, stamp INTEGER, entries TEXT);
        CREATE TABLE IF NOT EXISTS sites(id TEXT PRIMARY KEY,url TEXT UNIQUE,kind TEXT);
        CREATE TABLE IF NOT EXISTS prior(source TEXT PRIMARY KEY, stamp INTEGER, entries TEXT);
        CREATE TABLE IF NOT EXISTS snapshots(source TEXT, stamp INTEGER, entries TEXT, PRIMARY KEY(source,stamp));
        CREATE TABLE IF NOT EXISTS status(source TEXT PRIMARY KEY, last INTEGER, error TEXT);
        CREATE TABLE IF NOT EXISTS intervals(source TEXT PRIMARY KEY,seconds INTEGER);
        CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY, minutes INTEGER, enabled TEXT);
        """)
        access.setup(c)
        workshop.setup(c)
        engine.setup(c)
        c.execute('INSERT OR IGNORE INTO config VALUES(1,15,?)',(dump(list(SOURCES)),))

def catalog(c):
    result=dict(SOURCES)
    if feed.MODE=='official':return result
    for sid,url,kind in c.execute('SELECT * FROM sites'):
        result[sid]=Source(urllib.parse.urlsplit(url).hostname,kind,'自定义',url,url,'')
    return result

def preview_site(body):
    if feed.MODE=='official':raise Rejected('官方模式仅使用总站数据。')
    if body.get('direct') is not True:raise Rejected('请先阅读并确认直连说明。')
    address,kind,rows=inspect_site(body.get('url'))
    ticket=secrets.token_urlsafe(24)
    with LOCK:
        clear_expired()
        if len(PENDING)>=12:PENDING.pop(next(iter(PENDING)))
        PENDING[ticket]=(time.time(),address,kind,rows)
    return dict(ticket=ticket,url=address,kind=kind,count=len(rows),titles=[t['title'] for t in rows[:5]])

def clear_expired():
    for ticket in list(PENDING):
        if time.time()-PENDING[ticket][0]>180:PENDING.pop(ticket,None)

def add_site(ticket):
    with LOCK,db() as c:
        clear_expired()
        if ticket not in PENDING:raise Rejected('验证已过期，请重新验证。')
        stamp,address,kind,rows=PENDING.pop(ticket)
        if c.execute('SELECT count(*) FROM sites').fetchone()[0]>=MAX_SITES:
            raise Rejected('最多添加 12 个自定义来源。')
        if any(s.home==address or s.endpoint==address for s in catalog(c).values()):
            raise Rejected('该网址已经存在。')
        sid='custom_'+secrets.token_hex(8)
        c.execute('INSERT INTO sites VALUES(?,?,?)',(sid,address,kind))
        c.execute('INSERT INTO snapshots VALUES(?,?,?)',(sid,int(stamp),dump(rows)))
        c.execute('INSERT INTO status VALUES(?,?,?)',(sid,int(stamp),''))
        c.execute('UPDATE config SET enabled=? WHERE id=1',(dump(config(c)['enabled']+[sid]),))
        c.commit()
        CHANGE.set()
        return {'source':sid}

def purge(sid):
    with LOCK,workshop.LOCK,db() as c:
        if sid!='all' and not c.execute('SELECT 1 FROM sites WHERE id=?',(sid,)).fetchone():
            raise Rejected('找不到这个自定义来源。')
        if sid in ACTIVE or (sid=='all' and ACTIVE):
            raise Rejected('正在采集，请等采集结束后再清除。')
        c.execute('PRAGMA secure_delete=ON')
        if sid=='all':
            PENDING.clear()
            workshop.CACHE.clear()
            if not access.GATE.acquire(False):raise Rejected('请先等待账号操作结束。')
            try:
                for s, in list(c.execute('SELECT provider FROM bindings')):
                    access.bind(c,s,dict(action='remove',confirmed=True))
                c.execute('DELETE FROM access_config')
            finally:access.GATE.release()
            for table in ('prior','intervals','sites','snapshots','status','github_pool','journal','jobs','recipes'):c.execute('DELETE FROM '+table)
            c.execute('UPDATE config SET minutes=0,enabled=? WHERE id=1',(dump(list(SOURCES)),))
        else:
            cfg=access.config(c)
            cfg['sites'].pop(sid,None)
            cfg['revision']+=1
            c.execute('INSERT OR REPLACE INTO access_config VALUES(1,?)',(dump(cfg),))
            c.execute('DELETE FROM intervals WHERE source=?',(sid,))
            c.execute('DELETE FROM sites WHERE id=?',(sid,))
            c.execute('DELETE FROM status WHERE source=?',(sid,))
            c.execute('DELETE FROM prior WHERE source=?',(sid,))
            c.execute('DELETE FROM snapshots WHERE source=?',(sid,))
            left=[v for v in config(c)['enabled'] if v!=sid]
            if not left:
                c.execute('DELETE FROM intervals')
                c.execute('UPDATE config SET minutes=0 WHERE id=1')
            c.execute('UPDATE config SET enabled=? WHERE id=1',(dump(left or list(SOURCES)),))
        c.commit()
        c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    CHANGE.set()
    return {'ok':True}

def config(c):
    row=c.execute('SELECT * FROM config WHERE id=1').fetchone()
    intervals=dict(c.execute('SELECT source,seconds FROM intervals'))
    enabled=json.loads(row['enabled'])
    if feed.MODE=='official':enabled=[i for i in enabled if i in SOURCES] or list(SOURCES)
    return dict(minutes=row['minutes'],enabled=enabled,intervals=intervals)

def save_config(body):
    minutes=body['minutes']
    enabled=body['enabled']
    if type(minutes)!=int or not 0<=minutes<=10080 or not isinstance(enabled,list) or not enabled :
        raise ValueError()
    with LOCK,db() as c:
        if not set(enabled)<=catalog(c).keys():raise ValueError()
        intervals=body.get('intervals',{})
        if not isinstance(intervals,dict) or not intervals.keys()<=catalog(c).keys():raise ValueError()
        if any(type(v)!=int or not 0<=v<=604800 for v in intervals.values()):raise ValueError()
        c.execute('DELETE FROM intervals')
        c.executemany('INSERT INTO intervals VALUES(?,?)',intervals.items())
        c.execute('UPDATE config SET minutes=?,enabled=? WHERE id=1',(minutes,dump(list(dict.fromkeys(enabled)))))
    CHANGE.set()

def record(src,entries,error='',stamp=None):
    upstream=stamp is not None
    stamp=stamp or int(time.time())
    with db() as c:
        if entries:
            encoded=dump(entries)
            last=c.execute('SELECT stamp,entries FROM snapshots WHERE source=? ORDER BY stamp DESC LIMIT 1',(src,)).fetchone()
            if last and upstream and stamp<last[0]:return
            if last and stamp-last[0]<=7*86400 and not (upstream and stamp==last[0] and encoded==last[1]):
                c.execute('INSERT OR REPLACE INTO prior VALUES(?,?,?)',(src,last[0],last[1]))
            c.execute('DELETE FROM prior WHERE source=? AND stamp<?',(src,stamp-7*86400))
            if last and stamp>=last[0] and (encoded==last[1] or stamp//60==last[0]//60):
                c.execute('DELETE FROM snapshots WHERE source=? AND stamp=?',(src,last[0]))
            c.execute('INSERT OR REPLACE INTO snapshots VALUES(?,?,?)',(src,stamp,encoded))
            c.execute('DELETE FROM snapshots WHERE source=? AND stamp<?',(src,stamp-7*86400))
        c.execute('INSERT OR REPLACE INTO status VALUES(?,?,?)',(src,stamp,error))

def refresh_projects():
    with db() as c:
        last=c.execute('SELECT stamp FROM github_pool WHERE id=1').fetchone()
        if last and time.time()-last[0]<21600:return
    try:rows=active_projects()
    except Exception:return
    with db() as c:
        c.execute('INSERT OR REPLACE INTO github_pool VALUES(1,?,?)',(int(time.time()),dump(rows)))

def collect(src):
    entries=None
    error=''
    try:
        try:
            if src in SOURCES:
                entries=download(src)
            else:
                with db() as c:source=catalog(c)[src]
                with SITE_WORKERS:
                    _,kind,entries=inspect_site(source.home)
                if kind!=source.label:
                    entries=None
                    raise Rejected('页面类型发生变化，请重新验证。')
        except Rejected as e:
            error=str(e)
        except urllib.error.HTTPError as e:
            error=f'来源返回 HTTP {e.code}'
        except TimeoutError:
            error='请求超时，请稍后重试'
        except (OSError,urllib.error.URLError) as exc:
            error='连接失败 · '+type(getattr(exc,'reason',exc)).__name__
        except ValueError as exc:
            error=str(exc) if isinstance(exc,SourceError) else '返回内容格式异常，未解析到有效榜单'
        except Exception:
            error='未读到榜单，来源可能已改版或需要登录'
        record(src,entries,error)
        if src=='github':refresh_projects()
    finally:
        with LOCK:
            ACTIVE.discard(src)

def sync_official(ids):
    try:
        try:payload=feed.get()
        except Exception:payload={}
        for sid in ids:
            try:
                stamp,rows=feed.rows(payload,sid)
                record(sid,rows,stamp=stamp)
                with db() as c:c.execute('UPDATE status SET last=? WHERE source=?',(int(time.time()),sid))
            except Exception:record(sid,None,'未收到有效的总站数据')
        if 'github' in ids and time.time()-86400<payload.get('projectTime',0)<=time.time()+60:
            entries=feed.clean_rows(payload.get('projects',[]),'github',True)
            with db() as c:c.execute('INSERT OR REPLACE INTO github_pool VALUES(1,?,?)',(payload['projectTime'],dump(entries)))
    except Exception:pass
    finally:
        with LOCK:ACTIVE.difference_update(ids)

def start(ids=None):
    with LOCK, db() as c:
        enabled=config(c)['enabled']
        if ids is None: ids=enabled
        if not set(ids)<=set(enabled): raise ValueError()
        cfg=access.config(c)
        bad=access.invalid(c)
        tasks=[s for s in dict.fromkeys(ids) if s not in ACTIVE and access.public_allowed(cfg,s,bad)]
        ACTIVE.update(tasks)
        remote=[s for s in tasks if s in SOURCES and feed.MODE!='independent']
        if remote:threading.Thread(target=sync_official,args=(remote,),daemon=True).start()
        for s in tasks:
            if s in remote:continue
            threading.Thread(target=collect,args=(s,),daemon=True).start()
        return {'started':tasks,'active':list(ACTIVE)}

def periods(cfg):
    return {sid:cfg['intervals'].get(sid,cfg['minutes']*60) for sid in cfg['enabled']}

def schedule():
    due={}
    previous={}
    while True:
        with LOCK,db() as c:
            CHANGE.clear()
            rates=periods(config(c))
            now=time.monotonic()
            due={s:due[s] if s in due and previous.get(s)==n else now
                 for s,n in rates.items() if n}
            ready=[s for s,t in due.items() if t<=now]
            if ready:
                start(ready)
                for s in ready:due[s]=now+rates[s]
            previous=rates
        CHANGE.wait(max(0,min(due.values())-time.monotonic()) if due else None)

def samples():
    out={}
    for s,rows in json.loads((ROOT/'sample.json').read_text('utf-8')).items():
        out[s]=[dict(item(s,title,heat,'https://github.com/'+title if s=='github' else ''),rank=i+1)
                for i,(title,heat,*more) in enumerate(rows)]
        if s=='github':
            for t,row in zip(out[s],rows):t.update(row[2])
    return out

def state():
    with LOCK:
        clear_expired()
        active=list(ACTIVE)
    boards={}
    with db() as c:
        c.execute('BEGIN')
        cfg=config(c)
        policy=access.config(c)
        bad=access.invalid(c)
        cfg['accessRevision']=policy['revision']
        pool=c.execute('SELECT stamp,entries FROM github_pool WHERE stamp>?',(int(time.time())-86400,)).fetchone()
        if not access.public_allowed(policy,'github',bad):pool=None
        status={s:(stamp,err) for s,stamp,err in c.execute('SELECT * FROM status')}
        for s,source in catalog(c).items():
            last,error=status.get(s,(0,''))
            if not access.public_allowed(policy,s,bad):
                boards[s]=dict(**asdict(source),last=0,error='',stamp=0,rows=[],previousStamp=0,paused=True)
                continue
            snapshots=c.execute('SELECT stamp,entries FROM snapshots WHERE source=? ORDER BY stamp DESC LIMIT 2',(s,)).fetchall()
            rows=[]
            stamp=0
            previous=None
            if snapshots:
                stamp,data=snapshots[0]
                rows=json.loads(data)
                previous=c.execute('SELECT stamp,entries FROM prior WHERE source=? AND stamp>=?',(s,int(time.time())-7*86400)).fetchone()
                if previous is None and len(snapshots)>1 and snapshots[1][0]>=time.time()-7*86400:previous=snapshots[1]
                if previous:
                    prev={t['title']:t['rank'] for t in json.loads(previous[1])}
                    for t in rows:
                        t['previousRank']=prev.get(t['title'])
                        t['delta']=prev[t['title']]-t['rank'] if t['title'] in prev else 'new'
            boards[s]=dict(**asdict(source),access='fallback' if access.rule(policy,s)['mode']=='account' else 'anonymous',last=last,error=error,stamp=stamp,rows=rows,previousStamp=previous[0] if previous else 0)
    return dict(boards=boards,active=active,version='3.6.0-beta',edition=EDITION,mode=feed.MODE,projects=json.loads(pool[1]) if pool else [],projectTime=pool[0] if pool else 0,**cfg)

def history(src,title):
    with db() as c:
        if src not in catalog(c) or not access.public_allowed(access.config(c),src,access.invalid(c)):raise ValueError()
        data=c.execute('SELECT stamp,entries FROM snapshots WHERE source=? AND stamp>? ORDER BY stamp',
                       (src,int(time.time())-7*86400))
        return [[stamp,t['rank'],t['heat']] for stamp,row in data for t in json.loads(row) if t['title']==title]

class Handler(http.server.BaseHTTPRequestHandler):
    timeout=20
    def log_message(self,*a): pass

    def reply(self,obj,code=200,mime='application/json'):
        body=obj if isinstance(obj,bytes) else dump(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Security-Policy',"default-src 'self'; form-action 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def handle_route(self,post):
        host=self.headers.get('Host')
        if host!='127.0.0.1:'+str(self.server.server_port) or self.headers.get('Origin','http://'+host)!='http://'+host:
            return self.reply({},403)
        if post and (self.headers.get('Origin')!='http://'+host or self.headers.get('X-Guanchao')!='local'):
            return self.reply({},403)
        u=urllib.parse.urlsplit(self.path)
        if not post:
            if u.path in STATIC:
                name,mime=STATIC[u.path]
                return self.reply((ROOT/'static'/name).read_bytes(),mime=mime)
            if u.path=='/api/state': return self.reply(state())
            if u.path=='/api/sample': return self.reply(samples())
            if u.path=='/api/studio':return self.reply(engine.info(db))

        else:
            length=int(self.headers.get('Content-Length',0))
            if self.headers.get_content_type()!='application/json' or not 0<length<=(120000 if u.path.startswith(('/api/work/','/api/studio/','/api/ext/','/api/access/')) else 8192):
                return self.reply({},400)
            body=json.loads(self.rfile.read(length))
            if not isinstance(body,dict): raise ValueError()
            if u.path.startswith('/api/work/'):return self.reply(workshop.route(u.path[10:],body,db))
            if u.path.startswith('/api/access/'):return self.reply(access.route(u.path[12:],body,db,catalog,ACTIVE,LOCK,CHANGE))
            if u.path.startswith('/api/ext/'):return self.reply(extensions.route(u.path[9:],body))
            if u.path=='/api/history':return self.reply(history(body['source'],body['title']))
            if u.path.startswith('/api/site/') or u.path=='/api/purge':
                if self.headers.get('Origin')!='http://'+host or self.headers.get('X-Guanchao')!='local':
                    return self.reply({},403)
                if u.path=='/api/site/preview':return self.reply(preview_site(body))
                if u.path=='/api/site/add':return self.reply(add_site(body['ticket']))
                if u.path=='/api/site/discard':
                    with LOCK:PENDING.pop(body.get('ticket'),None)
                    return self.reply({'ok':True})
                if u.path=='/api/purge':return self.reply(purge(body['source']))
            if u.path=='/api/refresh':
                return self.reply(start([body['source']] if body.get('source') else None))
            if u.path=='/api/config':
                save_config(body)
                return self.reply({'ok':True})
            if u.path.startswith('/api/studio/'):
                if self.headers.get('Origin')!='http://'+host or self.headers.get('X-Guanchao')!='local':return self.reply({},403)
                return self.reply(engine.route(u.path.split('/')[-1],body,db,state))
        self.reply({},404)

    def route(self,post=False):
        try: self.handle_route(post)
        except Rejected as e:self.reply({'error':str(e)},422)
        except (KeyError,TypeError,ValueError,IndexError): self.reply({},400)
        except (ConnectionError,TimeoutError): pass
    def do_GET(self): self.route()
    def do_POST(self): self.route(True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8768 if EDITION=='docker' else 8771)
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--offline',action='store_true',help='Skip automatic polling')
    args=parser.parse_args()
    addr=f'http://127.0.0.1:{args.port}/'
    try:
        server=http.server.ThreadingHTTPServer(('0.0.0.0' if CONTAINER else '127.0.0.1',args.port),Handler)
    except OSError:
        print('Port busy: '+addr+' Close the previous Guanchao window first. No new service started.')
        return
    setup()
    if not args.offline:
        threading.Thread(target=workshop.scheduler,args=(db,),daemon=True).start()
        threading.Thread(target=engine.scheduler,args=(db,state),daemon=True).start()
        threading.Thread(target=schedule,daemon=True).start()
    print('Guanchao 3.6.0-beta '+EDITION+' | '+addr+' | Ctrl+C to stop',flush=True)
    if not args.no_browser and not CONTAINER: webbrowser.open(addr)
    with server:
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()

