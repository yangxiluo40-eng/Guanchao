"""Restricted, anonymous reading of public HTTPS pages and feeds."""
import http.client
import ipaddress
import re
import socket
import ssl
import threading
import time
import urllib.parse as urls
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

LIMIT=2*1024*1024
SLOTS=threading.BoundedSemaphore(3)
HTML_TYPES={'text/html','application/xhtml+xml'}
XML_TYPES={'application/rss+xml','application/atom+xml','application/xml','text/xml','application/rdf+xml'}
LOCAL={'local','localhost','localdomain','internal','test','invalid','example','arpa','lan','home','corp','onion','alt','intranet'}
DENY=[ipaddress.ip_network(x) for x in (
    '0.0.0.0/8','100.64.0.0/10','192.0.0.0/24','192.88.99.0/24','198.18.0.0/15',
    '168.63.129.16/32','2001::/23','2001:db8::/32','2002::/16','3fff::/20')]
BAD_EXT=re.compile(r'\.(?:exe|zip|apk|rar|7z|cmd|bat|msi|iso|pdf|docx?|xlsx?|jpg|png|webp|gif|ico|svg|mp[34]|mov|css|js|mjs|json|woff2?|tar|gz)/?$',re.I)

class Rejected(ValueError):
    pass

def normalize(address,article=False,*,allow_json=False,allow_image=False):
    if not isinstance(address,str) or not address or len(address)>1536 or re.search(r'[\x00-\x20\x7f\\]',address):
        raise Rejected('请输入完整网址，不能包含空格或反斜杠。')
    try:
        u=urls.urlsplit(address)
        domain=(u.hostname or '').encode('idna').decode('ascii').lower()
        if u.scheme!='https' or not domain:
            raise Rejected('只支持 https:// 开头的公开网站。')
        if u.username is not None or u.password is not None or u.port not in (443,None) or u.netloc.endswith(':'):
            raise Rejected('不接受含账号、密码或非标准端口的地址。')
    except Rejected: raise
    except (ValueError,UnicodeError):raise Rejected('网址格式无效。') from None
    labels=domain.split('.')
    if (len(domain)>253 or len(labels)<2 or labels[-1] in LOCAL or
        not re.fullmatch('[a-z]{2,63}|xn--[a-z0-9-]{2,59}',labels[-1]) or
        any(not re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',v) for v in labels)):
        raise Rejected('请使用公网域名，不支持 IP、本机或内网地址。')
    if not article and ('?' in address or '#' in address):
        raise Rejected('请去掉问号、锚点及其后的内容，避免提交个人参数。')
    path=urls.unquote(u.path)
    if (BAD_EXT.search(path) and not (allow_json and path.lower().endswith(".json")) and not (allow_image and path.lower().endswith((".jpg",".jpeg",".png",".webp",".gif")))) or re.search(r'[\x00-\x1f\x7f\\]',path):
        raise Rejected('请使用网页或 RSS/Atom 订阅地址，不能是下载文件。')
    if not article and (re.search(r'(?i)(?:token|session|password|api[_-]?key|auth|secret)[=_/-]',path) or
                        re.search(r'[a-zA-Z0-9_-]{40,}',path)):
        raise Rejected('路径疑似包含访问凭证，请改用公开入口。')
    clean=urls.quote(u.path or '/',safe="/%~-._:@!$&'()*+,;=")
    query=u.query if article else ''
    return urls.urlunsplit(('https',domain,clean,query,''))

def public_ips(host):
    # Absolute DNS name: do not append local search suffixes.
    records=socket.getaddrinfo(host+'.',443,type=socket.SOCK_STREAM)
    addresses=[]
    for family,_,_,_,sa in records:
        ip=ipaddress.ip_address(sa[0])
        if (not ip.is_global or ip.is_multicast or ip.is_unspecified or ip.is_reserved or
            ip.is_loopback or ip.is_link_local or any(ip in block for block in DENY) or
            (ip.version==6 and (ip.ipv4_mapped or ip not in ipaddress.ip_network('2000::/3')))):
            raise Rejected('域名解析到非公网或保留地址，已拒绝连接。')
        if (family,sa) not in addresses: addresses.append((family,sa))
    if not addresses: raise Rejected('没有可用的公网地址。')
    return sorted(addresses,key=lambda row:row[0]!=socket.AF_INET)

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,family,sa):
        super().__init__(host,443,timeout=6,context=ssl.create_default_context())
        self.family,self.address=family,sa
    def connect(self):
        # No second name lookup, proxy, implicit redirect or browser credential jar.
        raw=socket.socket(self.family,socket.SOCK_STREAM)
        try:
            raw.settimeout(self.timeout)
            raw.connect(self.address)
            self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except Exception:
            raw.close()
            raise

def read_page(address,*,workshop=False):
    u=urls.urlsplit(normalize(address,allow_json=workshop))
    addresses=public_ips(u.hostname)
    for family,sa in addresses[:2]:
        conn=PinnedHTTPS(u.hostname,family,sa)
        try:
            conn.request('GET',u.path,headers={'User-Agent':'Guanchao/2.0 (personal feed reader)',
                'Accept':'text/html,application/rss+xml,application/atom+xml,application/xml,text/xml'+(',application/json,text/plain' if workshop else ''),
                'Accept-Encoding':'identity','Connection':'close'})
            r=conn.getresponse()
            if 300<=r.status<400:raise Rejected('网站要求跳转。请在浏览器核实后填写最终 HTTPS 地址。')
            if r.status in (401,403):raise Rejected(f'HTTP {r.status} · 网站要求授权或拒绝直连。请在原站核实访问权限，或使用已支持的授权方式。')
            if r.status==429:raise Rejected('HTTP 429 · 访问过于频繁。请降低频率，等待平台允许后再试。')
            if r.status!=200:raise Rejected('网站返回 HTTP '+str(r.status)+'，无法读取。')
            if r.getheader('Content-Disposition'):raise Rejected('返回了下载附件。请填写内容列表页面。')
            if r.getheader('Content-Encoding','identity').lower()!='identity':raise Rejected('站点返回压缩数据。请尝试浏览器读取。')
            mime=r.headers.get_content_type() if r.getheader('Content-Type') else ''
            flexible=workshop and (mime in ('','text/plain','application/json','application/octet-stream','text/json') or mime.endswith('+json'))
            if mime not in HTML_TYPES|XML_TYPES and not flexible:
                raise Rejected('返回类型 '+(mime[:70] or '未知')+'，请换用网页或订阅源。JSON 请使用采集工坊。')
            if r.length is not None and r.length>LIMIT:raise Rejected('网页超过 2 MB 限制。')
            raw=bytearray()
            until=time.monotonic()+8
            while len(raw)<=LIMIT:
                block=r.read1(32768)
                if not block: break
                raw.extend(block)
                if time.monotonic()>until:raise Rejected('网站响应超时。')
            if len(raw)>LIMIT: raise Rejected('网页超过 2 MB 限制。')
            charset=(r.headers.get_content_charset() or 'utf-8').lower()
            if charset not in ('utf-8','utf8','us-ascii','gbk','gb2312','gb18030','big5','iso-8859-1'):
                raise Rejected('网站编码暂不支持。')
            body=raw.decode('gb18030' if charset in ('gbk','gb2312') else charset,'replace').lstrip('\ufeff')
            if '\0' in body:raise Rejected('响应包含二进制内容。')
            if workshop:
                head=body.lstrip()[:600].lower()
                if not head:raise Rejected('响应为空，请检查原站是否提供公开内容。')
                if head.startswith(('[','{')):mime='application/json'
                elif re.match(r'^(?:<\?xml[^>]*>\s*)?<(?:feed|rss|rdf:rdf)\b',head):mime='application/xml'
                elif re.search(r'<(?:!doctype html|html|body|article|div|ul|main|a|script)\b',head):mime='text/html'
                elif flexible:raise Rejected('返回类型 '+(mime[:70] or '未声明')+'，未识别到 HTML、订阅源或 JSON。请在浏览器核对实际页面。')
            return mime,body
        except ssl.SSLError:raise Rejected('HTTPS 证书校验失败，已拒绝。') from None
        except (OSError,http.client.HTTPException):continue
        finally: conn.close()
    raise Rejected('无法直接连接公开网站，请检查地址和网络。')

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip=None
        self.href=None
        self.parts=[]
        self.links=[]
    def handle_starttag(self,tag,attrs):
        if self.skip:return
        if tag in ('script','style','noscript','svg','template','form','nav','footer','iframe'):
            self.skip=tag
        elif tag=='a':
            self.href=dict(attrs).get('href')
            self.parts=[]
    def handle_data(self,data):
        if self.href and not self.skip:self.parts.append(data)
    def handle_endtag(self,tag):
        if self.skip:
            if self.skip==tag:self.skip=None
        elif tag=='a' and self.href:
            self.links.append((''.join(self.parts),self.href))
            self.href=None

def parse_site(address,mime,body):
    host=urls.urlsplit(address).hostname
    if mime in HTML_TYPES:
        if not re.search(r'<(?:html|body|main|article|head)\b',body,re.I):
            raise Rejected('没有识别到有效的 HTML 网页。')
        parser=Links()
        parser.feed(body)
        parser.close()
        pairs=parser.links
        kind='网页'
    else:
        if re.search(r'<!DOCTYPE|<!ENTITY',body,re.I):
            raise Rejected('不接受包含文档类型声明或外部实体的订阅源。')
        root=ET.fromstring(body)
        fmt=root.tag.split('}')[-1].lower()
        if fmt not in ('rss','rdf','feed'):raise Rejected('XML 不是 RSS 或 Atom。')
        kind='Atom' if fmt=='feed' else 'RSS'
        pairs=[]
        for node in root.iter():
            if node.tag.split('}')[-1] not in ('item','entry'):continue
            name=node.find('{*}title')
            if name is None:continue
            for link in node.findall('{*}link'):
                if link.get('rel','alternate')=='alternate':
                    pairs.append((''.join(name.itertext()),link.get('href') or link.text))
                    break
    rows=[]
    seen=set()
    for title,link in pairs:
        title=' '.join(re.sub(r'<[^>]{1,180}>','',title).split())[:240]
        if not link or link.startswith('#') or len(title)<(6 if kind=='网页' else 2):continue
        try:
            target=normalize(urls.urljoin(address,link),article=True)
            u=urls.urlsplit(target)
        except ValueError:continue
        if kind=='网页' and u.hostname!=host:continue
        if re.search(r'/(login|signup|register|account|logout|privacy|terms|contact|auth)(?:/|$)',u.path,re.I): continue
        if target==address or target in seen or title in seen:continue
        seen.update([title,target])
        rows.append(dict(title=title,url=target,rank=len(rows)+1,heat='',desc=''))
        if len(rows)>=40:break
    if len(rows)<(3 if kind=='网页' else 1):
        raise Rejected('未找到足够的文章。请使用公开 RSS/Atom，或至少含 3 个同域文章链接的静态网页。')
    return kind,rows

def inspect_site(address):
    address=normalize(address)
    if not SLOTS.acquire(blocking=False):raise Rejected('正在检查其他网站，请稍后再试。')
    try:
        try:kind,rows=parse_site(address,*read_page(address))
        except Rejected:raise
        except (OSError,ValueError,http.client.HTTPException,ET.ParseError,AssertionError):
            raise Rejected('无法解析域名或页面，未读取到有效内容。') from None
        return address,kind,rows
    finally:SLOTS.release()

