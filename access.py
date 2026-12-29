"""Platform credentials never enter the public state, plugin runtime or AI job inputs."""
import http.client
import html
import json
import os
from pathlib import Path
import re
import secrets
import threading
import urllib.parse
import time

import model_store
from public_sites import Rejected

MODES=('anonymous','account','mixed')
PROVIDERS={
    'v2ex':('www.v2ex.com','www.v2ex.com',{
        'notifications':('我的提醒','/api/v2/notifications')}),
    'github':('api.github.com','github.com',{
        'public':('公共高星项目','/search/repositories?q=stars:%3E1000+is:public&sort=stars&per_page=30'),
        'stars':('我的星标','/user/starred?per_page=30'),
        'watch':('我的订阅','/user/subscriptions?per_page=30')}),
    'gitlab':('gitlab.com','gitlab.com',{
        'public':('公开项目','/api/v4/projects?visibility=public&order_by=star_count&per_page=30'),
        'stars':('我的星标','/api/v4/projects?starred=true&per_page=30'),
        'member':('我参与的项目','/api/v4/projects?membership=true&per_page=30')})
}
DEFAULT={'mode':'inherit','public':True,'private':[],'fallback':False}
GATE=threading.Lock()

def require(ok,msg='访问配置无效'):
    if not ok:raise Rejected(msg)

def setup(c):
    c.execute('CREATE TABLE IF NOT EXISTS access_config(id INTEGER PRIMARY KEY, value TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS bindings(provider TEXT PRIMARY KEY, ref TEXT, state TEXT, expires TEXT)')

def config(c):
    row=c.execute('SELECT value FROM access_config WHERE id=1').fetchone()
    return json.loads(row[0]) if row else dict(default='anonymous',sites={},revision=0)

def rule(cfg,s):
    value=cfg['sites'].get(s,DEFAULT)
    return {**value,'mode':cfg['default'] if value['mode']=='inherit' else value['mode']}

def public_allowed(cfg,s,invalid=()):
    r=rule(cfg,s)
    return r['public'] and (r['mode']!='account' or (r['fallback'] and s in invalid))

def save(c,b,sites):
    old=config(c)
    require(old['revision']==b.get('revision'),'配置已变化，请重新打开')
    require(b.get('default') in MODES and type(b.get('sites')) is dict)
    result={}
    for s,v in b['sites'].items():
        require(s in sites and type(v) is dict and set(v)==set(DEFAULT))
        require(v['mode'] in (*MODES,'inherit') and type(v['fallback']) is bool and type(v['public']) is bool)
        choices=set(PROVIDERS[s][2])-{'public'} if s in PROVIDERS else set()
        require(type(v['private']) is list and set(v['private'])<=choices and len(v['private'])==len(set(v['private'])))
        result[s]=v
    require(b.get('confirmed') is True)
    cfg=dict(default=b['default'],sites=result,revision=old['revision']+1)
    c.execute('INSERT OR REPLACE INTO access_config VALUES(1,?)',(json.dumps(cfg),))
    return cfg

def secret(ref,s):
    if ref=='mount':
        try:return Path('/run/secrets/gc_'+s).read_text().strip()
        except OSError:return ''
    return model_store.credential('get',ref)

def invalid(c):
    available=set()
    for s,ref,status in c.execute('SELECT provider,ref,state FROM bindings'):
        if status=='expired':continue
        if ref=='mount':
            if Path('/run/secrets/gc_'+s).is_file():available.add(s)
        elif model_store.WINDOWS or ref in model_store.TEMP:available.add(s)
    return set(PROVIDERS)-available

def overview(c):
    records={}
    for s,ref,status,expires in c.execute('SELECT * FROM bindings'):
        records[s]=dict(status=status if secret(ref,s) else 'missing',expires=expires,mount=ref=='mount')
    return dict(config=config(c),bindings=records,windows=model_store.WINDOWS,
                providers={s:{k:v[0] for k,v in info[2].items()} for s,info in PROVIDERS.items()})

def validate_token(token):
    require(isinstance(token,str) and re.fullmatch(r'[A-Za-z0-9_.-]{12,1024}',token),'请检查令牌格式或挂载文件。无需输入密码或 Cookie。')

def bind(c,s,b):
    require(s in PROVIDERS and b.get('confirmed') is True)
    row=c.execute('SELECT ref FROM bindings WHERE provider=?',(s,)).fetchone()
    cfg=config(c)
    cfg['revision']+=1
    c.execute('INSERT OR REPLACE INTO access_config VALUES(1,?)',(json.dumps(cfg),))
    if b['action']=='remove':
        if row and row[0]!='mount':model_store.credential('delete',row[0])
        c.execute('DELETE FROM bindings WHERE provider=?',(s,))
        return
    mount=b.get('mount') is True
    require(not mount or os.environ.get('GC_CONTAINER')=='1')
    token=secret('mount',s) if mount else b.get('token','')
    validate_token(token)
    ref='mount' if mount else secrets.token_hex(16)
    if not mount:model_store.credential('set',ref,token)
    if row and row[0]!='mount':model_store.credential('delete',row[0])
    c.execute('INSERT OR REPLACE INTO bindings VALUES(?,?,?,?)',(s,ref,'pending',''))

def fetch(s,channel,token):
    host,domain,channels=PROVIDERS[s]
    conn=http.client.HTTPSConnection(host,timeout=12)
    try:
        headers={'User-Agent':'Guanchao/3.4','Accept':'application/json'}
        if s in ('github','v2ex'):headers['Authorization']='Bearer '+token
        else:headers['PRIVATE-TOKEN']=token
        conn.request('GET',channels[channel][1],headers=headers)
        r=conn.getresponse()
        if r.status==401:return None,'expired',''
        require(r.status==200,'平台返回 HTTP %d，请检查权限或频率限制。'%r.status)
        raw=r.read(4000001)
        require(len(raw)<=4000000,'返回内容过大')
        data=json.loads(raw)
        if s=='v2ex':
            entries=data.get('result') if isinstance(data,dict) else data
            require(isinstance(entries,list),'未识别到 V2EX 提醒列表，请检查令牌和接口。')
            rows=[]
            for item in entries[:30]:
                if not isinstance(item,dict):continue
                caption=item.get('text') or item.get('payload') or item.get('payload_rendered') or ''
                title=' '.join(html.unescape(re.sub('<[^>]*>',' ',str(caption))).split())[:200]
                if not title:continue
                rows.append(dict(title=title,url='https://www.v2ex.com/notifications',desc='',channel=channel,source=s))
            require(not entries or rows,'V2EX 提醒字段已变化，请更新适配器。')
            return rows,'ok',''
        if s=='github' and channel=='public':data=data.get('items')
        require(type(data) is list,'平台格式已变化')
        rows=[]
        for x in data[:30]:
            link=x.get('html_url' if s=='github' else 'web_url','')
            u=urllib.parse.urlsplit(link)
            if u.scheme!='https' or u.netloc!=domain or '\\' in link:continue
            if channel=='public' and (x.get('private',False) or x.get('visibility','public')!='public'):continue
            rows.append(dict(title=str(x.get('full_name') or x.get('path_with_namespace') or '')[:200],
                             url=link[:1500],desc=str(x.get('description') or '')[:300],channel=channel,source=s))
        return rows,'ok',r.getheader('github-authentication-token-expiration','')[:90]
    finally:conn.close()

def save_access(b,db,sites,active,change):
    """Keep secrets out of the config and stage new references before retiring old ones."""
    require(not active,'请待当前采集结束后保存。')
    credentials=b.get('credentials',{})
    require(type(credentials) is dict and credentials.keys()<=PROVIDERS.keys())
    created=[]
    retired=[]
    try:
        with db() as c:
            cfg=save(c,b,sites(c))
            for s,entry in credentials.items():
                require(s in cfg['sites'] and type(entry) is dict)
                method=entry.get('method')
                require(method in ('token','mount','remove'))
                require(set(entry)==({'method','token'} if method=='token' else {'method'}))
                old=c.execute('SELECT ref FROM bindings WHERE provider=?',(s,)).fetchone()
                if old and old[0]!='mount':retired.append(old[0])
                if method=='remove':
                    c.execute('DELETE FROM bindings WHERE provider=?',(s,))
                    continue
                require(rule(cfg,s)['mode']!='anonymous','匿名模式不能绑定新凭证。')
                mount=method=='mount'
                require(not mount or os.environ.get('GC_CONTAINER')=='1')
                token=secret('mount',s) if mount else entry['token']
                validate_token(token)
                ref='mount' if mount else secrets.token_hex(16)
                if not mount:
                    model_store.credential('set',ref,token)
                    created.append(ref)
                c.execute('INSERT OR REPLACE INTO bindings VALUES(?,?,?,?)',(s,ref,'pending',''))
            result=overview(c)
    except Exception:
        for ref in created:model_store.credential('delete',ref)
        raise
    change.set()
    for ref in retired:
        try:model_store.credential('delete',ref)
        except (Rejected,OSError):
            result['cleanupWarning']=True
    return result

def route(action,b,db,sites,active,lock,change):
    require(GATE.acquire(False),'有账号操作正在进行，请稍后再试。')
    try:
        if action=='save':
            with lock:return save_access(b,db,sites,active,change)
        with lock,db() as c:
            if action=='info':return overview(c)
            s=b['provider']
            require(s in PROVIDERS)
            if action in ('bind','remove'):
                bind(c,s,{**b,'action':action})
                return overview(c)
            require(action=='read' and b.get('confirmed') is True)
            cfg=config(c)
            require(b.get('revision')==cfg['revision'],'设置已更新，请重新打开')
            v=rule(cfg,s)
            require(v['mode']!='anonymous','匿名模式不发送令牌')
            channels=list(v['private'])
            if v['mode']=='account' and v['public'] and 'public' in PROVIDERS[s][2]:channels.insert(0,'public')
            require(channels,'未勾选授权内容')
            record=c.execute('SELECT ref,state FROM bindings WHERE provider=?',(s,)).fetchone()
            require(record and record[1]!='expired','请先绑定有效令牌')
            token=secret(record[0],s)
            require(token,'本次会话缺少令牌，请重新绑定。')
        rows=[]
        expiry=''
        errors=[]
        for category in channels:
            try:
                part,status,exp=fetch(s,category,token)
                if status=='expired':
                    with db() as c:c.execute("UPDATE bindings SET state='expired' WHERE provider=?",(s,))
                    raise PermissionError()
                rows.extend(part)
                expiry=exp or expiry
            except Rejected as exc:errors.append(PROVIDERS[s][2][category][0]+' · '+str(exc))
        with db() as c:c.execute('UPDATE bindings SET state=?,expires=? WHERE provider=?',('error' if errors else 'ok',expiry,s))
        return dict(rows=rows,errors=errors,stamp=int(time.time()))
    except PermissionError:raise Rejected('令牌失效或被拒绝，请重新授权。') from None
    except (OSError,http.client.HTTPException,json.JSONDecodeError,AttributeError):raise Rejected('读取失败，请检查网络、凭据存储或平台响应。') from None
    finally:GATE.release()
