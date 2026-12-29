"""Local collection recipes. No executable selectors or credential input."""
import hashlib, json, re, secrets, threading, time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET
from public_sites import normalize, read_page, HTML_TYPES, SLOTS, Rejected
from extensions import check

DEMO='https://example.org/guanchao-demo'
FIELDS=('title','url','author','date','heat','image')
SAMPLES=['潮汐观测站开放数据','沿海城市的夜间灯光','本周开源项目精选']
LOCK=threading.RLock()
CACHE={}
BUSY=set()

def setup(c):
    c.execute('CREATE TABLE IF NOT EXISTS recipes(id TEXT PRIMARY KEY, config TEXT, items TEXT, last INTEGER, attempt INTEGER, error TEXT, rev TEXT)')

def address(url):
    return normalize(url,allow_json=True)

class Groups(dict):
    def __init__(self,rows,kind,**meta):
        super().__init__(rows)
        self.meta=dict(kind=kind,**meta)

class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.groups={}
        self.count=0
        self.scripts=False
        self.login=False
        self.feeds=[]

    def handle_starttag(self,tag,attrs):
        if not re.fullmatch(r'[a-z0-9-]{1,50}',tag):return
        a=dict(attrs)
        if tag=='script':self.scripts=True
        if tag=='input' and (a.get('type') or '').lower()=='password':self.login=True
        if tag=='link' and a.get('type') in ('application/rss+xml','application/atom+xml') and a.get('href'):
            self.feeds.append(a['href'])
        if tag=='img' and a.get('src'):
            for frame in self.stack[-8:]:
                if frame[4] is not None:frame[4].setdefault('image',a['src'][:500])
        if tag in 'area base br col embed hr img input link meta param source track wbr'.split():return
        check(len(self.stack)<100,'网页嵌套过深')
        cls=(a.get('class') or '').split()
        key='.'+cls[0] if cls and re.fullmatch(r'[\w-]{1,40}',cls[0]) else ''
        block=tag in ('article','li','tr','section','a') or tag=='div' and key
        self.stack.append((tag,key,a.get('href'),a.get('datetime'),{} if block else None,[]))

    def handle_data(self,data):
        if any(x[0] in ('script','style','noscript','nav','svg','template') for x in self.stack):return
        for frame in self.stack[-6:]:
            if len(frame[-1])<16:frame[-1].append(data[:240])

    def handle_endtag(self,tag):
        if not any(x[0]==tag for x in self.stack):return
        while self.stack:
            t,k,href,dt,row,parts=self.stack.pop()
            value=' '.join(' '.join(parts).split())[:240]
            for parent in self.stack[-8:]+[(None,None,None,None,row,None)]:
                r=parent[4]
                if r is None or len(r)>35:continue
                if t=='a' and href and (value or 'image' in r) and 'href' not in r:r.update(a=value,href=href[:800])
                if dt:r.setdefault('datetime',dt[:80])
                if value:
                    r.setdefault(t,value)
                    if k:r.setdefault(k,value)
            if row and 'href' in row and self.count<1500:
                for group in [t,k]:
                    if group and (group in self.groups or len(self.groups)<60):
                        bucket=self.groups.setdefault(group,[])
                        if len(bucket)<150:bucket.append(row)
                self.count+=1
            if t==tag:break

def structured(body):
    check(not re.search('<!DOCTYPE|<!ENTITY',body,re.I),'不支持含实体声明的 XML')
    root=ET.fromstring(body)
    rows=[]
    for item in root.iter():
        if item.tag.split('}')[-1] not in ('item','entry'):continue
        row={}
        for field in item:
            key=field.tag.split('}')[-1]
            if key in ('thumbnail','enclosure','content') and field.get('url'):row.setdefault('image',field.get('url')[:500])
            if key in ('link','title','author','creator','published','updated','pubDate'):
                row.setdefault(key,(field.get('href') or ''.join(field.itertext())).strip()[:500])
        rows.append(row)
        if len(rows)>=150:break
    return {'feed':rows}

def json_groups(raw):
    out={}
    def walk(obj,path,depth):
        if depth>4 or len(out)>=12:return
        if isinstance(obj,list):
            rows=[]
            for item in obj[:150]:
                if isinstance(item,dict):
                    row={k:str(v)[:400] for k,v in list(item.items())[:35] if re.fullmatch(r'[\w-]{1,50}',k) and type(v) in (str,int,float)}
                    if row:rows.append(row)
            if rows:out[path]=rows
        elif isinstance(obj,dict):
            for k,v in list(obj.items())[:40]:
                if re.fullmatch(r'[\w-]{1,32}',k):walk(v,path+'.'+k,depth+1)
    walk(json.loads(raw),'$',0)
    return out

def fetch(url):
    check(SLOTS.acquire(False),'请稍后重试，正在读取其他页面')
    try:
        if url==DEMO:
            body=''.join(f'<article><a href="/news/{i}">{s}</a><span class="author">观潮编辑部</span><time>周{i+1}</time><b class="heat">{930-i*128}</b></article>' for i,s in enumerate(SAMPLES))
        else:
            mime,body=read_page(url,workshop=True)
            if mime=='application/json':
                groups=json_groups(body)
                check(groups,'JSON 中没有对象列表。请核对公开接口，确认返回了数据数组。')
                return Groups(groups,'JSON',mime=mime)
            if mime not in HTML_TYPES:
                groups=structured(body)
                check(groups.get('feed'),'XML 中没有文章，请检查 RSS 或 Atom 地址。')
                return Groups(groups,'RSS / Atom',mime=mime)
        parser=Cards()
        parser.feed(body)
        parser.close()
        feeds=[]
        for link in parser.feeds[:6]:
            try:
                target=address(urljoin(url,link))
                if urlsplit(target).hostname==urlsplit(url).hostname:feeds.append(target)
            except Rejected:continue
        return Groups(parser.groups,'HTML',feeds=feeds,login=parser.login,scripts=parser.scripts)
    except Rejected:raise
    except (json.JSONDecodeError,RecursionError):raise Rejected('JSON 解析失败。请核对返回内容是否为完整的数据列表。') from None
    except ET.ParseError:raise Rejected('XML 解析失败，请检查订阅地址是否完整。') from None
    except OSError:raise Rejected('域名解析或连接失败。请核对域名和本机网络。') from None
    except Exception:raise Rejected('页面结构解析失败，请改用浏览器读取或其他公开列表。') from None
    finally:SLOTS.release()

def schema(groups):
    result=[]
    for region,rows in groups.items():
        if not rows:continue
        keys=list(dict.fromkeys(k for row in rows[:8] for k in row))[:45]
        suggestions=['title h2 h3 .title a name','href link url html_url','.author author creator user','datetime time date pubDate published updated','.heat heat score points','image thumbnail cover img']
        mapping={f:next((k for k in s.split() if k in keys),'') for f,s in zip(FIELDS,suggestions)}
        result.append(dict(region=region,count=len(rows),keys=keys,mapping=mapping,examples=[{k:v[:100] for k,v in row.items()} for row in rows[:3]],sample={k:v[:90] for k,v in rows[0].items()}))
    check(result,'未找到列表。请改用静态文章列表、RSS、Atom 或公开 .json 地址。')
    return sorted(result,key=lambda r:(r['count']<2,r['region']=='a',-sum(map(bool,r['mapping'].values()))))[:24]

def shape(c):
    check(type(c)==dict and set(c)=={'url','region','mapping'})
    check(address(c['url'])==c['url'] and isinstance(c['region'],str) and re.fullmatch(r'[\w.$-]{1,150}',c['region']))
    m=c['mapping']
    check(type(m)==dict and set(m) in (set(FIELDS),set(FIELDS[:-1])) and m['title'] and m['url'] and all(isinstance(v,str) and re.fullmatch(r'[\w.-]{0,52}',v) for v in m.values()),'请选择标题和链接字段。')

def validate_share(m):
    c=m['config']
    shape(c)
    check(m['permissions']==['network:'+urlsplit(c['url']).hostname])
    return m

def validate(c):
    check(type(c)==dict and set(c)==set('url region mapping name include exclude minutes limit private ai'.split()))
    shape({k:c[k] for k in ('url','region','mapping')})
    check(all(isinstance(c[k],str) and len(c[k])<=100 for k in ('include','exclude','name')) and 0<len(c['name'].strip())<=42,'请填写 1 至 42 字的规则名称。')
    check(type(c['minutes'])==int and c['minutes'] in [0,15,30,60,360,1440])
    check(type(c['limit'])==int and 1<=c['limit']<=50,'条数须在 1 到 50 之间')
    check(type(c['private'])==type(c['ai'])==bool and not (c['ai'] and (c['private'] or c['url']==DEMO)),'私人规则及样本不允许发送给 AI。')

def extract(c,groups):
    raw=groups.get(c['region'])
    check(raw,'原区域已找不到，请重新检测。')
    rows=[]
    seen=set()
    def matches(key,title):
        return any(w.casefold() in title.casefold() for w in map(str.strip,re.split('[,，]',c[key])) if w)
    valid=0
    for item in raw:
        r={k:item.get(v,'').strip() if v else '' for k,v in c['mapping'].items()}
        if not r['title'] or not r['url'] or r['url'].startswith('#'):continue
        try:url=normalize(urljoin(c['url'],r['url']),article=True)
        except (ValueError,Rejected):continue
        if url in seen:continue
        seen.add(url)
        valid+=1
        if c['include'].strip() and not matches('include',r['title']) or matches('exclude',r['title']):continue
        if r.get('image'):
            try:r['image']=normalize(urljoin(c['url'],r['image']),article=True,allow_image=True)
            except Rejected:r['image']=''
        r['url']=url
        rows.append(r)
        if len(rows)>=c['limit']:break
    check(valid,'没有有效的标题和 HTTPS 链接，请重新选择字段。')
    return rows

def remember(kind,value):
    with LOCK:
        now=time.monotonic()
        for k in list(CACHE):
            if CACHE[k][0]<now:del CACHE[k]
        while len(CACHE)>=8:del CACHE[next(iter(CACHE))]
        key=secrets.token_hex(16)
        CACHE[key]=(now+300,kind,value)
        return key

def recall(key,kind):
    obj=CACHE.get(key)
    check(obj and obj[1]==kind and obj[0]>=time.monotonic(),'预览已过期，请重新检测。')
    return obj[2]

def refresh(db,key,auto=False):
    with LOCK,db() as c:
        row=c.execute('SELECT * FROM recipes WHERE id=?',(key,)).fetchone()
        if not row or key in BUSY:
            if auto:return
            raise Rejected('规则不存在或正在刷新')
        cfg=json.loads(row['config'])
        now=int(time.time())
        if auto and (not cfg['minutes'] or now-row['attempt']<60*cfg['minutes']):return
        check(now-row['attempt']>=15 or cfg['url']==DEMO,'请至少间隔 15 秒再手动刷新。')
        BUSY.add(key)
    try:
        try:
            items=extract(cfg,fetch(cfg['url']))
            args=(json.dumps(items),now,'')
        except Rejected as e:args=(row['items'],row['last'],str(e))
        with db() as c:
            c.execute('UPDATE recipes SET items=?,last=?,error=?,attempt=? WHERE id=? AND rev=?',(*args,now,key,row['rev']))
        return {'ok':not args[-1]}
    finally:
        with LOCK:BUSY.discard(key)

def scheduler(db):
    while True:
        time.sleep(30)
        with db() as c:keys=[r[0] for r in c.execute('SELECT id FROM recipes')]
        for key in keys:refresh(db,key,True)

def route(action,b,db):
    key=b.get('id','')
    check(isinstance(key,str))
    if action in ('detect','inspect'):
        meta={}
        stage='网址检查'
        try:
            url=address(b['url'])
            stage='匿名请求与格式识别'
            groups=fetch(url)
            meta=getattr(groups,'meta',{})
            stage='内容区域'
            if not groups and meta.get('login'):raise Rejected('检测到登录表单，未发现公开列表。请在原站登录后按次授权。')
            if not groups and meta.get('scripts'):raise Rejected('页面包含脚本，静态内容中没有文章列表。可尝试浏览器渲染。')
            regions=schema(groups)
            return dict(url=url,regions=regions,meta=meta,scan=remember('scan',(url,groups)))
        except Rejected as e:
            if action=='detect':raise
            return dict(error=str(e),stage=stage,meta=meta)
    if action=='refresh':return refresh(db,key)
    with LOCK,db() as c:
        if action=='public':
            result=[]
            for row in c.execute('SELECT * FROM recipes ORDER BY rowid DESC'):
                cfg=json.loads(row['config'])
                if cfg.get('private') is not False or cfg['url']==DEMO:continue
                rows=[{k:v for k,v in item.items() if k in ('title','url','author','date','heat')}
                      for item in json.loads(row['items'])]
                result.append(dict(id=row['id'],name=cfg['name'],stamp=row['last'],error=row['error'],rows=rows))
            return result
        if action=='list':
            return [dict(id=r['id'],config=json.loads(r['config']),last=r['last'],error=r['error'],count=len(json.loads(r['items']))) for r in c.execute('SELECT * FROM recipes ORDER BY rowid DESC')]
        row=c.execute('SELECT * FROM recipes WHERE id=?',(key,)).fetchone()
        if key:check(row,'找不到这条规则')
        if action=='preview':
            url,groups=recall(b['scan'],'scan')
            cfg=b['config']
            validate(cfg)
            check(cfg['url']==url)
            items=extract(cfg,groups)
            return dict(items=items,ticket=remember('save',(key,row and row['rev'],cfg,items)) if items else '')
        if action=='save':
            old,rev,cfg,items=recall(b['ticket'],'save')
            check(old==key and rev==(row and row['rev']),'规则已更改，请重新预览')
            check(row or c.execute('SELECT COUNT(*) FROM recipes').fetchone()[0]<30,'最多保存 30 条规则')
            key=key or secrets.token_hex(10)
            now=int(time.time())
            c.execute('INSERT OR REPLACE INTO recipes VALUES(?,?,?,?,?,?,?)',(key,json.dumps(cfg),json.dumps(items),now,now,'',secrets.token_hex(8)))
            del CACHE[b['ticket']]
            return dict(id=key)
        check(row)
        cfg=json.loads(row['config'])
        if action=='items':return dict(items=json.loads(row['items']),config=cfg)
        if action=='delete':
            c.execute('DELETE FROM recipes WHERE id=?',(key,))
            return dict(ok=True)
        if action=='export':
            check(not cfg['private'],'私人规则不可导出')
            config={k:cfg[k] for k in ('url','region','mapping')}
            if config['url']!=DEMO:config['url']='https://'+urlsplit(config['url']).hostname+'/'
            digest=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()[:12]
            return validate_share(dict(api=1,id='recipe.'+digest,version='1.0.0',name='采集规则 '+urlsplit(cfg['url']).hostname[:32],type='recipe',permissions=['network:'+urlsplit(cfg['url']).hostname],config=config))
        raise Rejected('未知操作')
