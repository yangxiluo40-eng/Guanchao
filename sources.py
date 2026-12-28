"""Public lists only. No cookies, logins, browser automation or paid aggregators."""
import html
import json
import re
import urllib.parse as url
import urllib.request as web
import xml.etree.ElementTree as ET
from dataclasses import dataclass

@dataclass(frozen=True)
class Source:
    name: str
    label: str
    category: str
    home: str
    endpoint: str
    unit: str

SOURCES = {
    'gitlab':Source('GitLab','公开高星项目','科技','https://gitlab.com/explore/projects','https://gitlab.com/api/v4/projects?visibility=public&order_by=star_count&per_page=30','星标'),
    'weibo': Source('微博','热搜榜','社交','https://s.weibo.com/top/summary','https://weibo.com/ajax/side/hotSearch','热度'),
    'zhihu': Source('知乎','热榜','社交','https://www.zhihu.com/hot','https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit=50','热度'),
    'baidu': Source('百度','热搜榜','综合','https://top.baidu.com/board?tab=realtime','https://top.baidu.com/board?tab=realtime','热搜指数'),
    'douyin': Source('抖音','热点榜','视频','https://www.douyin.com/hot','https://aweme.snssdk.com/aweme/v1/hot/search/list/','热度'),
    'bili': Source('哔哩哔哩','热搜榜','视频','https://search.bilibili.com/','https://api.bilibili.com/x/web-interface/wbi/search/square?limit=30','热度'),
    'github': Source('GitHub','今日趋势','科技','https://github.com/trending','https://github.com/trending?since=daily','今日新增星标'),
    'toutiao': Source('今日头条','热榜','综合','https://www.toutiao.com/','https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc','热度'),
    'it': Source('IT之家','最新资讯','科技','https://www.ithome.com/','https://www.ithome.com/rss/',''),
    'v2ex': Source('V2EX','热门话题','科技','https://www.v2ex.com/?tab=hot','https://www.v2ex.com/api/topics/hot.json','回复'),
    'cv': Source('arXiv','计算机视觉','科技','https://arxiv.org/list/cs.CV/recent','https://rss.arxiv.org/rss/cs.CV',''),
    'un': Source('联合国新闻','国际快讯','国际','https://news.un.org/zh/','https://news.un.org/feed/subscribe/zh/news/all/rss.xml',''),
    'hn': Source('Hacker News','热门讨论','国际','https://news.ycombinator.com/','https://news.ycombinator.com/rss',''),
}

SEARCH = {
    'weibo':'https://s.weibo.com/weibo?q=',
    'zhihu':'https://www.zhihu.com/search?type=content&q=',
    'baidu':'https://www.baidu.com/s?wd=',
    'douyin':'https://www.douyin.com/search/',
    'bili':'https://search.bilibili.com/all?keyword=',
}

def clean(x):
    return ' '.join(html.unescape(re.sub(r'<[^>]{1,300}>', ' ', str(x or ''))).split())

def item(src, title, heat='', link='', desc=''):
    title = clean(title)[:280]
    if not title:
        return
    if not link and src in SEARCH:
        link = SEARCH[src] + url.quote(title,safe='')
    if not link:
        return
    link = url.urljoin(SOURCES[src].home,html.unescape(link))
    target = url.urlsplit(link)
    if target.scheme not in ('https','http') or not target.hostname or target.username:
        return
    return dict(title=title,url=link[:3000],heat=clean(heat)[:36],desc=clean(desc)[:420])

def parse_baidu(raw):
    for match in re.finditer(r'<!--\s*s-data\s*:', raw):
        obj,_ = json.JSONDecoder().raw_decode(raw[match.end():].lstrip())
        for card in obj['data']['cards']:
            for t in card.get('content',[]):
                if t.get('isTop') or t.get('isAd'): continue
                yield item('baidu',t.get('word') or t.get('query'),t.get('hotScore'),t.get('url'),t.get('desc'))
        return
    # Some versions render plain links without s-data.
    for section in re.split(r'<div[^>]*class="[^"]*category-wrap',raw)[1:]:
        word = re.search(r'class="[^"]*c-single-text-ellipsis[^"]*"[^>]*>([^<]+)',section)
        heat = re.search(r'class="[^"]*hot-index[^"]*"[^>]*>([^<]+)',section)
        if word:
            yield item('baidu',word[1],heat[1] if heat else '')

def parse(src,raw):
    if src=='gitlab':
        for project in json.loads(raw):
            if project.get('visibility')=='public':
                yield item(src,project.get('path_with_namespace'),project.get('star_count'),project.get('web_url'),project.get('description'))
    elif src == 'baidu':
        yield from parse_baidu(raw)
    elif src == 'github':
        for row in re.findall(r'<article\b[^>]*>(.*?)</article>', raw, re.S|re.I):
            link=re.search(r'<h[12]\b.*?href="(/[\w.-]+/[\w.-]+)"',row,re.S)
            heat=re.search(r'([\d,]+)\s+stars? today',clean(re.sub(r'<svg\b.*?</svg>', ' ',row,flags=re.S)))
            desc=re.search(r'<p\b[^>]*>(.*?)</p>',row,re.S)
            if link:
                stars=re.search(r'href="[^"]+/stargazers[^"]*"[^>]*>(.*?)</a>',row,re.S)
                language=re.search(r'itemprop="programmingLanguage"[^>]*>([^<]+)',row)
                number=re.search(r'[\d,]+',clean(re.sub(r'<svg\b.*?</svg>', ' ',stars[1],flags=re.S))) if stars else None
                t=item(src,link[1][1:],heat[1] if heat else '',link[1],desc[1] if desc else '')
                yield dict(t,stars=int(number[0].replace(',','')) if number else 0,
                           language=clean(language[1]) if language else '')
    elif src in ('it','un','hn','cv'):
        if re.search(r'<!ENTITY',raw,re.I): raise ValueError()
        root=ET.fromstring(raw)
        if src=='cv':
            if root.tag.split('}')[-1].lower() not in ('rss','rdf','feed'):
                raise SourceError('未收到论文订阅内容')
            for entry in root.findall('.//{*}entry'):
                link=next((x.get('href') for x in entry.findall('{*}link') if x.get('rel','alternate')=='alternate' and x.get('href')),None) or entry.findtext('{*}id')
                yield item(src,entry.findtext('{*}title'),'',link,entry.findtext('{*}summary'))
        for node in root.findall('.//{*}item'):
            yield item(src,node.findtext('{*}title'),'',node.findtext('{*}link'),node.findtext('{*}description'))
    else:
        j=json.loads(raw)
        if src=='weibo':
            for t in j['data']['realtime']:
                if not t.get('is_ad'):
                    yield item(src,t.get('word'),t.get('num') or t.get('raw_hot'))
        elif src=='zhihu':
            for t in j['data']:
                q=t.get('target') or {}
                if q.get('id'):
                    yield item(src,q.get('title'),t.get('detail_text','').split('热度')[0],
                               'https://www.zhihu.com/question/'+str(q['id']),q.get('excerpt'))
        elif src=='toutiao':
            for t in j['data']:
                cluster=t.get('ClusterIdStr') or t.get('ClusterId')
                link='https://www.toutiao.com/trending/'+str(cluster)+'/' if cluster else t.get('Url') or t.get('ClusterUrl')
                yield item(src,t.get('Title'),t.get('HotValue'),link)
        elif src=='douyin':
            for t in j.get('word_list') or j['data']['word_list']:
                link='https://www.douyin.com/hot/'+str(t['sentence_id']) if t.get('sentence_id') else ''
                yield item(src,t.get('word'),t.get('hot_value'),link)
        elif src=='bili':
            d=j['data']
            for t in d['trending']['list'] if 'trending' in d else d['list']:
                yield item(src,t.get('keyword') or t.get('show_name'),t.get('heat_score') or t.get('hot_value'))
        elif src=='v2ex':
            for t in j:
                yield item(src,t.get('title'),str(t.get('replies','')),t.get('url'),t.get('content'))

class SourceError(ValueError):
    pass

def download(src):
    try:
        return _read(src,SOURCES[src].endpoint)
    except (ET.ParseError,ValueError) as first:
        if src!='cv':raise
        try:
            return _read(src,'https://rss.arxiv.org/atom/cs.CV')
        except (ET.ParseError,ValueError) as second:
            if str(first)==str(second)=='No rows':
                raise SourceError('arXiv 两个订阅源均无可用论文，可能暂无更新。可点原站查看近期论文。') from None
            raise SourceError('arXiv 订阅内容无法解析，请稍后重试或点击原站。') from None

def _read(src,endpoint):
    source=SOURCES[src]
    req=web.Request(endpoint,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36',
        'Accept':'*/*','Referer':source.home,'Accept-Language':'zh-CN,zh;q=0.9,en;q=0.8'})
    with web.urlopen(req,timeout=18) as r:
        data=r.read(5_000_001)
        if len(data)>5_000_000: raise ValueError()
        raw=data.decode(r.headers.get_content_charset() or 'utf-8',errors='replace')
    seen=set()
    result=[]
    for t in parse(src,raw):
        if not t or t['title'] in seen: continue
        seen.add(t['title'])
        result.append({**t,'rank':len(result)+1})
        if len(result)>=50: break
    if not result: raise ValueError('No rows')
    return result


def active_projects():
    """Fetch fixed public candidate sets. User preferences stay in the browser."""
    import datetime
    today=datetime.datetime.now(datetime.timezone.utc).date()
    recent=(today-datetime.timedelta(days=90)).isoformat()
    new=(today-datetime.timedelta(days=30)).isoformat()
    queries=[f'pushed:>={recent}',f'created:>={new} stars:<1000','stars:1000..20000']
    repos=[]
    for terms in queries:
        query=url.urlencode({'q':terms+' archived:false fork:false',
                             'sort':'stars','order':'desc','per_page':60})
        req=web.Request('https://api.github.com/search/repositories?'+query,
                        headers={'Accept':'application/vnd.github+json','User-Agent':'Guanchao-local/2.1'})
        try:
            with web.urlopen(req,timeout=18) as r:
                repos.extend(json.loads(r.read(3_000_000))['items'])
        except (OSError,ValueError,KeyError):continue
    rows=[]
    seen=set()
    for repo in repos:
        license_id=(repo.get('license') or {}).get('spdx_id')
        title=repo.get('full_name','')
        stars=repo.get('stargazers_count',0)
        pushed=repo.get('pushed_at') or ''
        if license_id=='NOASSERTION':license_id=None
        if (repo.get('fork') or repo.get('archived') or title.lower() in seen
            or not re.fullmatch(r'[\w.-]+/[\w.-]+',title)):
            continue
        seen.add(title.lower())
        t=item('github',title,link='https://github.com/'+title,desc=repo['description'])
        rows.append(dict(t,rank=len(rows)+1,stars=stars,language=clean(repo.get('language')),
                         license=clean(license_id),pushed=pushed[:10],pool=True))
    if not rows:raise ValueError()
    return rows

