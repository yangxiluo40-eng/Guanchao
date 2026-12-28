"""Declarative extension SDK v1. No code loading, shell commands or archive extraction."""
import base64
import io
import json
import re
import time
import zipfile
from urllib.parse import urlsplit
from public_sites import Rejected, normalize, public_ips, PinnedHTTPS, inspect_site, SLOTS

SCHEMA={
 'source':('url','network'),
 'parser':('url list title link','network'),
 'identity':('provider channel','profile.suggest'),
 'ranking':('terms weight','public.read'),
 'ai':('instruction','prompt.suggest'),
 'notify':('terms','public.read desktop.notify'),
 'theme':('accent','theme.accent')
}

def check(test,reason='插件格式无效'):
    if not test:raise Rejected(reason)

def validate(m):
    check(type(m)==dict and set(m)==set('api id version name type permissions config'.split()),'请核对清单字段，不允许脚本或额外字段')
    check(type(m['api'])==int and m['api']==1,'只支持插件 API 1')
    for k,pattern in [('name',r'[^\x00-\x1f]{1,42}'),('id',r'[a-z][a-z0-9.-]{2,49}'),('version',r'[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}')]:
        check(isinstance(m[k],str) and re.fullmatch(pattern,m[k]),'字段无效 '+k)
    t=m['type']
    if t=='recipe':
        from workshop import validate_share
        return validate_share(m)
    check(isinstance(t,str) and t in SCHEMA,'不支持的插件类型')
    fields,perms=SCHEMA[t]
    c=m['config']
    check(type(c)==dict and set(c)==set(fields.split()),'插件参数应为 '+fields)
    required=perms.split()
    if 'url' in c:
        u=normalize(c['url'])
        check(c['url']==u,'请用规范的公开 HTTPS 地址')
        required=['network:'+urlsplit(u).hostname]
    check(m['permissions']==required,'申请权限应为 '+', '.join(required))
    if t=='parser':
        for k in ('list','title','link'):
            check(isinstance(c[k],str) and re.fullmatch(r'[a-zA-Z0-9_.]{1,60}',c[k]),'仅支持点分隔字段路径')
    if t=='identity':
        from access import PROVIDERS
        check(c['provider'] in PROVIDERS and c['channel'] in PROVIDERS[c['provider']][2] and c['channel']!='public')
    if t=='theme':check(re.fullmatch('#[a-fA-F0-9]{6}',c['accent']))
    if t=='ranking':check(type(c['weight'])==int and 1<=c['weight']<=100)
    if 'terms' in c:
        check(type(c['terms'])==list and 1<=len(c['terms'])<=20 and all(isinstance(x,str) and 0<len(x)<=48 for x in c['terms']))
    if t=='ai':check(isinstance(c['instruction'],str) and 1<=len(c['instruction'])<=1000)
    return m

def decode(raw):
    check(len(raw)<=65536,'清单超过 64 KiB')
    if raw.startswith(b'PK'):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            check(z.namelist()==['plugin.json'] and z.getinfo('plugin.json').file_size<=32768,'ZIP 根目录只能包含一个 plugin.json，最大 32 KiB')
            raw=z.read('plugin.json')
    data=json.loads(raw.decode('utf-8-sig'))
    group=data if isinstance(data,list) else [data]
    check(1<=len(group)<=20,'每个目录支持 1–20 个插件')
    return [validate(x) for x in group]

def remote(url,limit):
    # Permit static public JSON documents but no query, redirection or credentials.
    check(isinstance(url,str))
    gh=re.fullmatch(r'https://github.com/([\w.-]+/[\w.-]+)/blob/([\w./-]+)',url)
    if gh:url='https://raw.githubusercontent.com/'+gh[1]+'/'+gh[2]
    if url.endswith('.json'):
        normalize(url[:-5]+'.manifest')
        check('?' not in url and '#' not in url)
    else:normalize(url)
    u=urlsplit(url)
    check(re.fullmatch(r'/[a-zA-Z0-9_./~-]+',u.path) and '..' not in u.path)
    family,sa=public_ips(u.hostname)[0]
    conn=PinnedHTTPS(u.hostname,family,sa)
    try:
        conn.request('GET',u.path,headers={'User-Agent':'Guanchao/3.4','Accept':'application/json,text/plain'})
        r=conn.getresponse()
        check(r.status==200,'来源返回 HTTP '+str(r.status)+'，请检查公开直链')
        until=time.monotonic()+10
        raw=bytearray()
        while len(raw)<=limit:
            chunk=r.read1(16384)
            if not chunk:break
            raw.extend(chunk)
            check(time.monotonic()<until,'下载超时')
        check(len(raw)<=limit,'响应过大')
        return bytes(raw)
    finally:conn.close()

def field(obj,path):
    if path=='.':return obj
    for part in path.split('.'):
        if type(obj)!=dict:return None
        obj=obj.get(part)
    return obj

def parse_rows(raw,c):
    items=field(json.loads(raw),c['list'])
    check(type(items)==list,'列表字段未命中')
    rows=[]
    for x in items[:200]:
        title=field(x,c['title'])
        if not isinstance(title,str) or not title.strip():continue
        try:link=normalize(field(x,c['link']),article=True)
        except Rejected:continue
        rows.append(dict(title=title[:220],url=link))
        if len(rows)==50:break
    check(rows,'没有可显示的标题和 HTTPS 链接')
    return rows

def route(action,b):
    try:
        if action=='validate':return decode(base64.b64decode(b['file'],validate=True))
        if action=='check':return validate(b['manifest'])
        check(b.get('confirmed') is True,'请先确认联网')
        if action=='read':
            m=validate(b['manifest'])
            c=m['config']
            if m['type']=='source':return inspect_site(c['url'])[2]
            check(m['type']=='parser')
        if not SLOTS.acquire(False):raise Rejected('请稍后重试')
        try:
            if action=='catalog':return decode(remote(b['url'],65536))
            check(action=='read')
            return parse_rows(remote(c['url'],1000000),c)
        finally:SLOTS.release()
    except Rejected:raise
    except Exception:raise Rejected('清单、压缩包或网络响应无效。未执行插件代码。') from None
