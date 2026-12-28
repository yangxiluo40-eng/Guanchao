"""Self-hosted profiles. Secrets are never serialized in profile files or returned via HTTP."""
import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path
import json, math, os, re, secrets, tempfile, threading
from urllib.parse import urlsplit
from public_sites import Rejected

ROOT=Path(__file__).resolve().parent
FILE=ROOT/'data'/'model-settings.json'
MUTEX=threading.RLock()
TEMP={}
WINDOWS=os.name=='nt' and os.getenv('GC_CONTAINER')!='1'
class Cred(ct.Structure):
    _fields_=[('Flags',wt.DWORD),('Type',wt.DWORD),('TargetName',wt.LPWSTR),
              ('Comment',wt.LPWSTR),('LastWritten',wt.FILETIME),('CredentialBlobSize',wt.DWORD),
              ('CredentialBlob',ct.c_void_p),('Persist',wt.DWORD),('AttributeCount',wt.DWORD),
              ('Attributes',ct.c_void_p),('TargetAlias',wt.LPWSTR),('UserName',wt.LPWSTR)]
def check(ok,msg='请检查模型配置。'):
    if not ok:raise Rejected(msg)
def credential(op,ident,value=None):
    check(re.fullmatch('[0-9a-f]{32}',ident))
    if not WINDOWS:
        if op=='set':TEMP[ident]=value
        if op=='delete':TEMP.pop(ident,None)
        return TEMP.get(ident,'')
    api=ct.WinDLL('Advapi32.dll',use_last_error=True)
    target='Guanchao/Model/'+ident
    ptr=ct.POINTER(Cred)
    api.CredWriteW.argtypes=[ptr,wt.DWORD]
    api.CredReadW.argtypes=[wt.LPCWSTR,wt.DWORD,wt.DWORD,ct.POINTER(ptr)]
    api.CredDeleteW.argtypes=[wt.LPCWSTR,wt.DWORD,wt.DWORD]
    api.CredFree.argtypes=[ct.c_void_p]
    api.CredFree.restype=None
    if op=='set':
        data=value.encode('utf8')
        buf=ct.create_string_buffer(data)
        obj=Cred(Type=1,TargetName=target,UserName='Guanchao',Persist=2,
                 CredentialBlobSize=len(data),CredentialBlob=ct.addressof(buf))
        try:ok=api.CredWriteW(ct.byref(obj),0)
        finally:ct.memset(buf,0,ct.sizeof(buf))
    elif op=='delete':ok=api.CredDeleteW(target,1,0)
    else:
        dest=ptr()
        if not api.CredReadW(target,1,0,ct.byref(dest)):return ''
        try:return ct.string_at(dest.contents.CredentialBlob,dest.contents.CredentialBlobSize).decode('utf8')
        finally:api.CredFree(dest)
    if not ok and not (op=='delete' and ct.get_last_error()==1168):
        raise Rejected('Windows 凭据管理器不可用，未回退到明文保存。')
    return ''
def token(m):
    if m.get('vault'):return credential('get',m['vault'])
    if m.get('keyFile'):
        name=m['keyFile']
        check(re.fullmatch('gc_key_[a-z0-9_]+',name))
        try:return (Path('/run/secrets')/name).read_text('utf8').strip()
        except OSError:return ''
    name=m.get('keyEnv')
    if not name:return ''
    check(re.fullmatch(r'GC_KEY_[A-Z0-9_]+',name))
    return os.environ.get(name,'')
def stored():
    if not FILE.exists():return {'models':[],'removed':[]}
    return json.loads(FILE.read_text('utf8'))
def effective(base):
    with MUTEX:
        ui=stored()
        byid={x['id']:x for x in base.get('models',[]) if x['id'] not in ui['removed']}
        for model in ui['models']:byid[model['id']]=model
        return {**base,**ui.get('limits',{}),'models':list(byid.values())}
def write(doc):
    FILE.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=FILE.parent,mode='w',encoding='utf8',delete=False) as f:
        json.dump(doc,f,ensure_ascii=False,indent=2)
    try:os.replace(f.name,FILE)
    finally:Path(f.name).unlink(missing_ok=True)
def local_url(url):
    u=urlsplit(url)
    return u.hostname in ('127.0.0.1','localhost','::1') or (os.getenv('GC_CONTAINER')=='1' and u.hostname=='host.docker.internal')
def model_spec(b):
    mid=b['id']
    check(isinstance(mid,str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,40}',mid),'标识仅支持英文、数字、短横线和下划线。')
    model=b['model']
    check(isinstance(model,str) and 0<len(model.strip())<=159 and all(c.isprintable() for c in model),'请填写模型 ID。')
    name=b.get('name') or mid
    check(isinstance(name,str) and len(name)<=48 and name.isprintable())
    url=b['url']
    check(isinstance(url,str) and 0<len(url)<=500 and not re.search(r'[\s\\?#@%\x00-\x1f]',url),'请填写不含密钥、参数或片段的完整接口地址。')
    u=urlsplit(url)
    local=local_url(url)
    check(u.hostname and u.path.startswith('/') and len(u.path)>1 and re.fullmatch(r'[A-Za-z0-9.:\[\]-]+',u.netloc),'请填写完整接口地址和路径。')
    check((u.scheme=='https' and (local or ('.' in u.hostname and not re.fullmatch('[0-9.]+',u.hostname)))) or (local and u.scheme=='http'),'云端仅支持 HTTPS 域名。本机接口可用 http://127.0.0.1。')
    check(u.port not in (0,8767,8768,8771,8780) and (not local or (u.port and u.port>=1024)),'请检查模型服务端口，不可使用观潮自身端口。')
    check(b['format'] in ('chat','gemini','messages'))
    m=dict(name=name,id=mid,model=model,url=url,format=b['format'])
    for k in ('inputPrice','outputPrice'):
        v=b.get(k,0)
        check(type(v) in (float,int) and 0<=v<=100000)
        m[k]=v
    m['maxOut']=b.get('maxOut',1024)
    check(type(m['maxOut'])==int and 128<=m['maxOut']<=4096)
    return m
def policy(b):
    d={}
    for k,lo,hi in [('dailyCalls',0,100000),('dailyTokens',0,1000000000),('dailyBudget',0,100000)]:
        n=b[k]
        check((type(n)==int or (type(n)==float and k=='dailyBudget')) and lo<=n<=hi,'请检查每日额度。')
        d[k]=n
    check(type(b['localOnly'])==bool)
    d['localOnly']=b['localOnly']
    return d
def modify(action,b,config):
    check(b.get('confirmed') is True,'尚未确认。')
    with MUTEX:
        conf=config()
        doc=stored()
        if action=='limits':
            doc['limits']=policy(b)
            write(doc)
            return {'ok':True}
        mid=b['id']
        old=next((m for m in conf['models'] if m['id']==mid),None)
        check((old or {}).get('revision','base' if old else '')==b.get('revision',''),'配置已变更或标识重名。请重新打开模型管理。')
        doc['models']=[m for m in doc['models'] if m['id']!=mid]
        previous=(old or {}).get('vault')
        new=None
        if action=='remove':
            check(old is not None)
            if mid not in doc['removed']:doc['removed'].append(mid)
        else:
            check(action=='save' and len(doc['models'])<40)
            m=model_spec(b)
            m['revision']=secrets.token_hex(12)
            key=b.get('secret','')
            check(isinstance(key,str) and len(key)<=2048 and (not key or re.fullmatch('[!-~]+',key)),'密钥不可包含空格、换行或非 ASCII 字符。')
            if key:
                new=secrets.token_hex(16)
                m['vault']=new
            elif old and not b.get('clearKey'):
                if old.get('vault') or old.get('keyEnv') or old.get('keyFile'):
                    check((old['url'],old.get('format','chat'))==(m['url'],m['format']),'接口地址或协议已更改，请重新输入密钥或选择清除旧密钥。')
                    for field in ('vault','keyEnv','keyFile'):
                        if old.get(field):m[field]=old[field]
                    new=previous
            doc['models'].append(m)
            if key:credential('set',new,key)
        try:write(doc)
        except Exception:
            if new and new!=previous:credential('delete',new)
            raise
        if previous and previous!=new:credential('delete',previous)
        return {'ok':True}
