'use strict';
const $=s=>document.querySelector(s), dialog=$('dialog'), preview=!!window.DEMO;
const icons={
 mine:'M15 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0M4 20a8 7 0 0 1 16 0Z',
 boards:'M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z',
 filter:'M3 6H8M12 6H21M3 18H12M16 18H21M12 6a2 2 0 1 1-4 0a2 2 0 0 1 4 0M16 18a2 2 0 1 1-4 0a2 2 0 0 1 4 0',
 home:'M3 11L12 3L21 11V21H15V14H9V21H3Z',
 rise:'M2 17L9 10L13 14L22 5M15 5H22V12',
 bell:'M5 10a7 7 0 0 1 14 0c0 6 2 6 2 8H3c0-2 2-2 2-8M10 21q2 2 4 0',
 saved:'M6 3H18V21L12 17L6 21Z',
 search:'M18 10a8 8 0 1 1-16 0a8 8 0 1 1 16 0M16 16L22 22',
 settings:'M9 4L10 2H14L15 4L18 6H20L22 10L20 12V14L22 16L19 20L16 19L14 20L13 22H10L9 20L6 19L4 20L2 16L4 14V11L2 9L4 5L7 6Z M16 12a4 4 0 1 1-8 0a4 4 0 1 1 8 0',
 moon:'M21 14A9 9 0 0 1 10 3A9.2 9.2 0 1 0 21 14Z',
 sun:'M17 12a5 5 0 1 1-10 0a5 5 0 1 1 10 0M12 2V4M2 12H4M12 20V22M20 12H22M5 5L6 6M18 18L19 19M5 19L6 18M18 6L19 5',
 close:'M5 5L19 19M5 19L19 5',
 calendar:'M4 5H20V21H4ZM4 10H20M8 3V7M16 3V7',
 sync:'M3 10A9 9 0 0 1 19 6L21 9M21 3V9H15M21 14A9 9 0 0 1 5 18L3 15M3 21V15H9',
 grid:'M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z',
 list:'M3 5H4M8 5H21M3 12H4M8 12H21M3 19H4M8 19H21',
 open:'M9 4H4V20H20V15M11 13L21 3M13 3H21V11',
 right:'M9 5L16 12L9 19',
 plus:'M4 12H20M12 4V20',
 down:'M4 9L12 17L20 9',
 ai:'M10 3Q11 11 19 12Q11 13 10 21Q9 13 1 12Q9 11 10 3ZM19 2V8M16 5H22',
 clock:'M22 12a10 10 0 1 1-20 0a10 10 0 1 1 20 0M12 6V12L16 14',
 download:'M12 3V16M6 10L12 16L18 10M3 16V21H21V16'
};
function ico(name,cls=''){return `<svg aria-hidden="true" class="ic ${cls}" viewBox="0 0 24 24"><path d="${icons[name]}"/></svg>`}
document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=ico(el.dataset.icon));
const logos={
 weibo:'<path fill="#ea3429" d="M2 17Q3 12 10 7Q16 3 14 10Q24 6 21 14Q29 18 19 24Q9 29 3 23Q1 21 2 17"/><ellipse fill="#fff" transform="rotate(-14 12 19)" cx="12" cy="19" rx="9" ry="6"/><ellipse fill="#202327" cx="11.6" cy="19" rx="5" ry="4"/><circle cx="10" cy="20" r="1.8" fill="white"/><path d="M20 3Q30 2 28 12M21 7Q25 6 24 11" fill="none" stroke="#ff9321" stroke-linecap="round" stroke-width="2.5"/>',
 baidu:'<g fill="#3655f2"><ellipse cx="5" cy="12" rx="3" ry="4.5"/><ellipse cx="12" cy="6" rx="3" ry="5"/><ellipse cx="20" cy="6" rx="3.1" ry="4.7"/><ellipse cx="26" cy="13" rx="3" ry="4.5"/><path d="M4 24Q4 21 10 16Q15 9 20 16Q27 22 27 25Q27 30 20 28Q16 27 11 28Q4 30 4 24"/></g><text x="15" y="25" font-size="11" text-anchor="middle" font-weight="bold" fill="white">du</text>',
 bili:'<g stroke="#fa6d9c" stroke-width="3" fill="none" stroke-linecap="round"><rect x="2" y="7" width="26" height="20" rx="5"/><path d="M11 7L7 3M19 7L23 3M10 15V19M20 15V19"/></g>',
 douyin:'<rect width="30" height="30" rx="8" fill="#111"/><path id="note" d="M16 5H20Q20 10 25 10V14L20 13V20A7 7 0 1 1 13 13V17A3 3 0 1 0 16 20Z" fill="#23e4ec" transform="translate(-2 -1)"/><path d="M16 5H20Q20 10 25 10V14L20 13V20A7 7 0 1 1 13 13V17A3 3 0 1 0 16 20Z" fill="#fa255e"/><path d="M15 4H19Q19 9 24 9V13L19 12V19A7 7 0 1 1 12 12V16A3 3 0 1 0 15 19Z" fill="white"/>',
 github:'<circle cx="15" cy="15" r="15" fill="#171b21"/><path fill="white" d="M11 30V25Q6 26 5 21Q7 21 8 23L11 23L12 21Q4 20 6 12L8 9L8 5L12 7H18L22 5V9Q29 19 18 21L19 24V30Z"/>'
};
function logo(s){
 if(custom(s))return '<span class="logo website">'+esc(state.boards[s]?.name?.[0]?.toUpperCase()||'W')+'</span>';
 const [c,t]=({gitlab:['#df5727','GL'],zhihu:['#1478fa','知'],it:['#de3230','IT'],un:['#288ed2','UN'],hn:['#f86519','Y'],cv:['#a92b22','X'],v2ex:['#3e4754','V₂'],toutiao:['#f64336','头']})[s]||[];
 return '<svg class="logo" viewBox="0 0 30 30">'+(logos[s]||`<rect width="30" height="30" rx="7" fill="${c}"/><text x="15" y="22" fill="white" font-weight="bold" text-anchor="middle" font-size="${t?.length>1?16:21}">${t}</text>`)+'</svg>'
}
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const pages={home:'全网总榜',boards:'平台分榜',rise:'升温榜',mine:'我的信息流',bell:'订阅',saved:'收藏'};
let platform='all',githubMode='picks',ticket='',siteBusy=false;
const custom=s=>s.startsWith('custom_');
const pad=n=>String(n).padStart(2,'0');
const when=(t,date=false)=>{let d=new Date(t*1000);return (date?(d.getMonth()+1)+'/'+d.getDate()+' ':'')+pad(d.getHours())+':'+pad(d.getMinutes())};
const metric=v=>!v?'':Number(v)>=10000?(Number(v)/10000).toFixed(1).replace(/\.0$/,'')+'万':esc(v);
const key=t=>t.s+'|'+t.title;
let prefs={theme:'light',sub:[],blocked:[],saved:[],notify:false,view:'grid'};
try{Object.assign(prefs,JSON.parse(localStorage.getItem('gc3')))}catch{}
let page='home',cat='全部',q='',state,sample,isSample,items=[],timer,expanded=new Set(),previous=null,polling=false,pending=false;
function toast(s){
 const bar=$('#toast');
 if(bar.showPopover&&!bar.matches(':popover-open'))bar.showPopover();
 clearTimeout(timer);$('#toast').textContent=s;$('#toast').classList.add('on');
 timer=setTimeout(()=>{bar.classList.remove('on');bar.hidePopover?.()},4500)
}
function save(){try{localStorage.setItem('gc3',JSON.stringify(prefs))}catch{toast('浏览器未能保存本地偏好，请检查存储空间')}}
function theme(){
 document.documentElement.dataset.theme=prefs.theme;
 $('#theme').innerHTML=ico(prefs.theme==='dark'?'sun':'moon');
}
theme();
async function api(path,data){
 const r=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json','X-Guanchao':'local'},body:JSON.stringify(data)}:{});
 if(!r.ok)throw Error(r.status===422?(await r.json()).error:'HTTP '+r.status);
 return r.json()
}
function match(t,words){return words.some(w=>t.title.toLowerCase().includes(w.toLowerCase()))}
function group(rows){
 const groups=[],index=new Map();
 for(let t of rows){
  const a=t.title.toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
  const grams=new Set(Array.from({length:Math.max(0,a.length-1)},(_,i)=>a.slice(i,i+2)));
  const candidates=new Set();
  grams.forEach(g=>index.get(g)?.forEach(x=>candidates.add(x)));
  let found;
  for(let x of candidates){
   if(x.a===a){found=x;break}
   if(a.length<8||x.a.length<8||x.rows[0].s===t.s)continue;
   const numbers=s=>s.match(/[0-9]+/g)?.join(',')||'';
   if(numbers(a)&&numbers(x.a)&&numbers(a)!==numbers(x.a))continue;
   let common=0;for(let g of grams)if(x.grams.has(g))common++;
   if(2*common/(grams.size+x.grams.size)>.72 || a.includes(x.a)||x.a.includes(a)){found=x;break}
  }
  if(found)found.rows.push(t);
  else{
   let x={a,grams,rows:[t]}; groups.push(x);
   for(let g of grams){if(!index.has(g))index.set(g,[]);index.get(g).push(x)}
  }
 }
 return groups.map(x=>x.rows)
}
let riseView='rise',comparison=[];
function movement(t){
 return t.delta==='new'?'new':t.delta>0?'up':t.delta<0?'down':'flat'
}
function rankSource(s){return !custom(s)&&!['it','cv','un'].includes(s)}
function compareHeader(){
 const ids=state.enabled.filter(s=>rankSource(s)&&(cat==='全部'||state.boards[s].category===cat));
 const ready=ids.filter(s=>state.boards[s].previousStamp);
 const failed=ids.filter(s=>state.boards[s].error).length;
 const counts={up:0,down:0,new:0,flat:0};
 comparison.forEach(t=>counts[movement(t)]++);
 const status=ready.length?'已对比 '+ready.length+' / '+ids.length+' 个排名来源':'还没有两次成功采集的排名来源';
 return '<div class="cmp"><div><b>最近两次成功采集</b>　'+status+(failed?' · '+failed+' 个更新失败，沿用可用记录':'')+'</div><div class="cmpbuttons">'+
 Object.entries({rise:'升温榜',all:'全部对比',up:'上升',flat:'持平',down:'下降',new:'新上榜'}).map(([k,label])=>`<button data-compare="${k}" aria-pressed="${riseView===k}">${label} ${k==='rise'?'':k==='all'?comparison.length:counts[k]}</button>`).join('')+'</div><small>升温榜按筛选标准展示。对比按同平台同标题匹配，保留搜索、分类和屏蔽条件。时间顺序的资讯、论文和自定义来源不参与。</small></div>'
}
function rangeText(t){
 const b=state.boards[t.s],fmt=x=>new Date(x*1000).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
 return '<div class="ranktrace">'+(t.previousRank==null?'新上榜':('第 '+t.previousRank+' 名 → 第 '+t.rank+' 名'+(t.delta===0?' · 持平':'')))+'　'+fmt(b.previousStamp)+' → '+fmt(b.stamp)+(b.error?' · 上次更新失败':'')+'</div>'
}
function contentRows(){
 if(!state.enabled.includes(platform))platform='all';
 const ids=page==='boards'?(platform==='all'?boardOrder():[platform]):state.enabled;
 const hasData=state.enabled.some(s=>state.boards[s].stamp||state.boards[s].paused)||(state.enabled.includes('github')&&state.projects.length>0);
 isSample=!hasData&&page!=='rise'&&page!=='saved'&&ids.some(s=>sample[s]);
 let current=ids.flatMap(s=>(isSample?sample[s]||[]:state.boards[s].rows).map(t=>({...t,s,sample:isSample,stamp:state.boards[s].stamp})));
 if(page==='boards'&&platform==='github'&&githubMode==='picks'&&state.projects.length)
  current=state.projects.map(t=>({...t,s:'github',stamp:state.projectTime}));
 if(page==='saved')current=prefs.saved.filter(t=>state.boards[t.s]);
 else current=current.filter(t=>!match(t,prefs.blocked));
 if(page==='home')current=useHome(current,criteria('home'));
 if(page==='rise'){
  comparison=current.filter(t=>rankSource(t.s)&&t.delta!==undefined&&(cat==='全部'||cat===state.boards[t.s].category)&&(!q||(t.title+' '+state.boards[t.s].name+' '+t.desc+' '+(t.language||'')).toLowerCase().includes(q)));
  current=riseView==='rise'?useRise(current,criteria('rise')):comparison.filter(t=>riseView==='all'||movement(t)===riseView)
 }
 if(page==='boards'&&platform==='github')current=useGithub(current,criteria('github'),githubMode);
 else if(page==='boards')current=ids.flatMap(id=>{
  const rows=current.filter(t=>t.s===id);
  return id==='github'?rows:useBoard(rows,effectiveBoard(id))
 });
 if(page==='bell')current=current.filter(t=>match(t,prefs.sub));
 return current.filter(t=>(cat==='全部'||cat===state.boards[t.s].category)&&(!q||(t.title+' '+state.boards[t.s].name+' '+t.desc+' '+(t.language||'')).toLowerCase().includes(q)))
}
const saved=t=>prefs.saved.some(x=>key(x)===key(t));
function bookmark(t){return `<button class="icon mark ${saved(t)?'marked':''}" title="${saved(t)?'取消收藏':'收藏'}" data-star="${esc(key(t))}">${ico('saved')}</button>`}
function delta(t){return t.delta==='new'?'<small class="hot">新</small>':t.delta>0?`<small class="hot">↑${t.delta}</small>`:t.delta<0?`<small class="drop">↓${-t.delta}</small>`:''}
function hi(txt){
 if(!q)return esc(txt);
 const i=txt.toLowerCase().indexOf(q);
 return i<0?esc(txt):esc(txt.slice(0,i))+'<mark>'+esc(txt.slice(i,i+q.length))+'</mark>'+esc(txt.slice(i+q.length))
}
function stamp(t){
 if(t.sample)return '12/27 样本';
 return when(t.stamp,true)
}
function row(t){
 const b=state.boards[t.s];
 return `<div class="row">
 <span class="rank r${t.rank}">${t.rank}</span>
 <button class="title" title="${esc(t.title)}" data-item="${items.indexOf(t)}">${hi(t.title)}</button>
 <div class="heat" title="${b.unit} ${esc(t.heat)}">${delta(t)}${metric(t.heat)}</div>
 ${bookmark(t)}</div>`
}
function card(s){
 const b=state.boards[s],rows=items.filter(t=>t.s===s),all=expanded.has(s);
 if(!rows.length)return '';
 const updating=state.active.includes(s);
 const info=isSample?'样本':(b.error?'缓存 · ':'')+when(b.stamp,Date.now()/1000-b.stamp>86400);
 return `<article>
 <div class="cardhead">${logo(s)}<h2><button data-platform="${s}" title="${b.name} 分榜">${b.name}</button></h2><span class="label">${b.label}</span>
 <span class="status" title="${esc(b.error||info)}">${info}</span>
 <button class="icon" title="刷新${b.name}" data-sync="${s}">${ico('sync',updating?'spin':'')}</button>
 <a class="icon" href="${esc(b.home)}" target="_blank" rel="noreferrer" title="前往${b.name}">${ico('open')}</a></div>
 ${rows.slice(0,all?rows.length:8).map(row).join('')}
 ${rows.length>8?`<button class="more" data-expand="${s}">${all?'收起榜单':'查看全部 '+rows.length+' 条'} ${ico('down',all?'flip':'')}</button>`:`<a class="more" target="_blank" rel="noreferrer" href="${esc(b.home)}">前往${b.name}${ico('right')}</a>`}
 </article>`
}
function list(){
 const g=page==='home'?group([...items].sort((a,b)=>a.rank-b.rank)).sort((a,b)=>b.length-a.length):items.map(t=>[t]);
 return '<article class="list">'+g.map(arr=>{
 const t=arr[0];
 return `<div class="line">${logo(t.s)}<div class="lit"><button data-item="${items.indexOf(t)}" class="title">${hi(t.title)}</button>
 <div class="subline">${arr.map(v=>`<button data-item="${items.indexOf(v)}">${state.boards[v.s].name} · ${v.pool?'活跃精选':'第 '+v.rank+' 名'}</button>`).join('')}${stamp(t)}</div>${page==='rise'?rangeText(t):''}</div>
 ${delta(t)}<span class="count">${metric(t.heat)}</span>${bookmark(t)}</div>`
 }).join('')+'</article>'
}
function empty(){
 if(page==='rise'){
  const ready=state.enabled.some(s=>rankSource(s)&&state.boards[s].previousStamp);
  const title=!ready?'等待同一平台的两次成功采集':!comparison.length?'当前条件下没有可对比的条目':riseView!=='rise'?'这一类没有变化记录':comparison.some(t=>t.delta>0)?'有上升条目，但未达到筛选标准':'本次对比没有名次上升';
  return `<article class="empty">${ico('rise')}<h2>${title}</h2><p>${ready?'可以切换到全部对比，查看每条热点前后的名次。':'等本轮结束后再刷新。失败的请求不计入成功次数。'}</p>${ready&&riseView!=='all'?'<button class="btn" data-compare="all">查看全部对比</button>':'<button class="btn" data-do="settings">采集设置</button>'}</article>`
 }
 const text=q?'没有匹配的热点':cat!=='全部'?'这个分类暂时没有内容':page==='saved'?'还没有收藏':page==='bell'?(prefs.sub.length?'当前没有命中关键词的热点':'添加关键词，关注你关心的消息'):page==='rise'?'暂无可比较的上升记录':'暂无榜单数据';
 const hint=page==='rise'?'至少需要两次成功采集。同一平台排名上升的热点会按上升名次排序。':page==='saved'?'点击热点标题，再点「收藏」即可保留。':page==='bell'?'支持中文、英文和短语，命中任一关键词即可。':'可以放宽筛选标准，或检查平台连接状态。';
 return `<article class="empty">${ico(q?'search':pages[page]&&page)}<h2>${text}</h2><p>${q||cat!=='全部'?'试试更短的搜索词或切换到全部分类。':hint}</p>
 <button class="btn" data-do="${q||cat!=='全部'?'clear':page==='bell'?'subscribe':page==='saved'?'back':'settings'}">${q||cat!=='全部'?'清除筛选':page==='bell'?'添加订阅':page==='saved'?'浏览热榜':'采集设置'}</button></article>`
}
function render(){
 const now=new Date(), boards=state.boards,ids=state.enabled;
 items=page==='mine'?[]:contentRows();
 if(page==='home'){
  const kept=new Set(combined(items).flatMap(x=>x.cluster));
  items=items.filter(t=>kept.has(t))
 }
 const sources=new Set(items.map(t=>t.s)).size, busy=state.active.length, waiting=page==='boards'&&platform!=='all'?state.active.includes(platform):busy&&state.enabled.every(s=>state.active.includes(s));
 const latest=Math.max(...ids.map(s=>boards[s].stamp),ids.includes('github')?state.projectTime:0);
 const hasCache=ids.some(s=>boards[s].error&&boards[s].stamp);
 const failed=ids.filter(s=>boards[s].error).length;
 const offline=isSample?'离线样本 · 12/27':busy?'正在采集':latest?(failed?failed+' 个失败 · ':'更新于 ')+when(latest,true):'尚未采集';
 const grid=page==='boards'&&platform==='all';
 $('nav').innerHTML=Object.entries(pages).map(([p,n])=>`<button data-page="${p}" class="${p===page?'selected':''}">${ico(p)}${n}</button>`).join('');
 $('.date').innerHTML=ico('calendar')+now.getFullYear()+' 年 '+(now.getMonth()+1)+' 月 '+now.getDate()+' 日　星期'+'日一二三四五六'[now.getDay()];
 $('h1').textContent=page==='boards'&&platform!=='all'?boards[platform].name:pages[page];
 document.body.classList.toggle('personal',page==='mine');
 if(page==='mine'){isSample=false;Hub.draw();return}
 $('#switcher').classList.toggle('fixed-bar',page==='boards'&&!!prefs.stickBar);
 $('#switcher').innerHTML=page==='boards'?platformBar():'';
 $('.meta').innerHTML=`<span><b>${sources}</b> 个平台</span><em></em><span><b>${items.length}</b> 条${page==='saved'?'收藏':'热点'}</span>${page==='saved'?'':`<em></em><button data-do="settings"><i class="dot ${isSample||hasCache||!latest?'amber':''}"></i>${offline}</button>`}`;
 $('#extra').innerHTML=page==='rise'?compareHeader():page==='bell'?`<div class="chips">${prefs.sub.map((v,i)=>`<button data-remove="${i}" title="移除订阅">${esc(v)} ${ico('close')}</button>`).join('')}<button data-do="subscribe">${ico('plus')} 订阅关键词</button></div>`:'';
 $('.tabs').innerHTML=['全部','综合','社交','视频','科技','国际','自定义'].map(name=>`<button class="${cat===name?'active':''}" data-cat="${name}">${name}</button>`).join('');
 $('.tabs').hidden=page==='boards'&&platform!=='all';
 const adjustable=['home','boards','rise'].includes(page);
 const customOn=adjustable&&isCustom(forCurrent());
 const online=state.edition==='online';
 $('.tools [data-do="sites"]').title=online?'下载自托管版':'网站与隐私';
 $('.tools [data-do="settings"]').title=online?'阅读设置':'采集设置';
 $('.date').innerHTML+=' · 3.4.3-beta · '+(online?'在线版':preview?'离线预览':state.edition==='docker'?'Docker 版':'Windows 版');
 $('.actions').innerHTML=(!online&&!preview&&page==='home'?'<button class="btn" data-work="list">采集工坊</button>':'')+(adjustable?`<button class="btn adjust ${customOn?'filtered':''}" data-do="criteria">${ico('filter')}${customOn?'已自定义':'筛选标准'}</button>`:'')+`<button class="btn ai-hub" data-studio="home">${ico('ai')}插件中心</button>`+(page==='home'?`
 <button class="btn" data-do="sites">${ico('plus')}${online?"下载部署":"添加网站"}</button><button class="btn brief" data-do="brief">${ico('ai')}热点简报</button>`:'')+
 (page==='saved'?`<button data-do="export" class="btn">${ico('download')}导出</button>`:`<button class="btn refresh" data-sync="${page==='boards'?platform:'all'}" ${waiting?'disabled':''}>${ico('sync',waiting?'spin':'')}${waiting?'采集中':'刷新'}</button>`);
 $('#content').className=items.length&&grid?'grid':'';
 if(page==='home')$('#content').innerHTML=totalBoard();
 else if(page==='boards'&&!grid)$('#content').innerHTML=singleBoard();
 else $('#content').innerHTML=items.length?(grid?boardOrder().map(card).join(''):list()):empty();
 $('footer').innerHTML=`<span>${isSample?'2026-12-27 离线样本，标题已简写，未计入趋势。':page==='rise'&&riseView!=='rise'?'与各平台上次成功采集相比':page==='rise'?'与上次成功采集相比 · 最近 '+criteria('rise').hours+' 小时 · 至少上升 '+criteria('rise').delta+' 名':'热度由各平台提供，仅在同一平台内比较。'}</span><button data-do="settings">${preview?'离线预览 · 启动完整版可联网采集':busy?'正在采集 '+busy+' 个平台':failed?failed+' 个来源更新失败':'管理 '+ids.length+' 个来源'} ${ico('right')}</button>`;
}


function modal(title,content){
 $('.dialogHead h2').textContent=title;
 $('#panel').innerHTML=content;
 if(!dialog.open)dialog.showModal();
 $('#panel').scrollTop=0
}
function settings(){
 if(state.edition==='online')return Studio.publicSettings();
 modal('采集设置',`<div class="buttons"><button class="btn" data-hub="access">身份与访问</button><button class="btn" data-hub="extensions">扩展中心</button><button class="btn" data-hub="health">采集诊断</button></div><form id="settings">
 <div class="buttons" style="margin-bottom:12px"><button class="btn" type="button" data-studio="models">${ico('ai')}AI 模型与 API</button><button class="btn" type="button" data-studio="guide">用户指南</button></div>
 <button type="button" class="btn" data-do="sites">${ico('plus')}网站管理与本地隐私</button><h3>自动采集 · ${{independent:'独立模式',official:'官方模式',mixed:'混合模式'}[state.mode]||'本机'}</h3>
 <label>默认间隔（分钟）<input class="field" name="minutes" type="number" min="0" max="10080" required value="${state.minutes}"></label>
 <p>0 表示仅手动。下方可逐站设置秒数，留空沿用默认，0 单独关闭自动采集。正在采集的来源会跳过重复请求。请遵守来源频率限制。</p>
 <h3>平台与连接状态</h3>
 ${Object.entries(state.boards).map(([s,b])=>`<label class="source">${logo(s)}<span>${b.name}</span><small>${preview?(sample[s]?'含样本':'仅完整版'):state.active.includes(s)?'采集中…':b.paused?'已暂停公共采集':esc(b.error)||(b.stamp?'成功 · '+when(b.stamp,true):'待采集')}</small><input type="checkbox" name="src" value="${s}" ${state.enabled.includes(s)?'checked':''}></label><label>间隔（秒）<input class="field" type="number" min="0" max="604800" name="rate-${s}" value="${state.intervals?.[s]??''}" placeholder="沿用默认"></label>`).join('')}
 <h3>屏蔽关键词</h3><input class="field" name="blocked" value="${esc(prefs.blocked.join('，'))}" placeholder="多个词用逗号隔开">
 <p>命中标题的内容将从榜单和订阅中隐藏，收藏不受影响。</p>
 <label class="source">浏览器通知订阅更新<input name="notify" type="checkbox" ${prefs.notify?'checked':''} ${preview?'disabled':''}></label>
 <p>需要允许通知并保持网页打开。仅提醒新采集的匹配标题。</p>
 <div class="bottom"><button type="button" class="btn" data-do="close">取消</button><button class="btn primary" type="submit">保存设置</button></div></form>`)
}
function subscribe(){
 modal('订阅关键词',`<form id="subscribe"><input class="field" placeholder="例如 AI，计算机视觉，武汉" required maxlength="240" name="words">
 <p>用逗号分隔多个词，匹配标题时忽略英文大小写。</p>
 <div class="chips">${['AI','计算机视觉','开源','高铁','马斯克','大学'].map(v=>`<button type="button" data-word="${v}">+ ${v}</button>`).join('')}</div>
 <div class="bottom"><button class="btn primary" type="submit">添加订阅</button></div></form>`);
 $('#subscribe input').focus()
}
function brief(){
 const arr=group([...items].sort((a,b)=>a.rank-b.rank));
 const common=arr.filter(x=>x.length>1);
 const lead=state.enabled.map(s=>items.find(t=>t.s===s)).filter(Boolean);
 const link=t=>`<button class="story" data-item="${items.indexOf(t)}">${logo(t.s)}${esc(t.title)}${ico('right')}</button>`;
 modal('热点简报',`<p>${isSample?'离线样本 · ':''}根据当前筛选结果整理，共 ${arr.length} 组话题。相近标题由本地规则匹配，事件细节请查看原文。</p>
 ${common.length?'<h3>多平台关注</h3>'+common.slice(0,6).map(a=>link(a[0])+'<p>'+a.map(t=>state.boards[t.s].name).join(' · ')+'</p>').join(''):''}
 <h3>各平台最靠前的消息</h3>${lead.map(link).join('')||'<p>没有符合条件的内容。</p>'}
 <button class="btn ai-hub" data-studio="home">选择条目并处理</button>`)
}
async function detail(t){
 window.gcDetail=t;
 if(!t)return;
 const b=state.boards[t.s];
 const related=group([t,...items.filter(x=>key(x)!==key(t))])[0].slice(1);
 modal('热点详情',`<div class="origin">${logo(t.s)} ${b.name} · ${t.pool?'活跃精选':'第 '+t.rank+' 名'} ${delta(t)}<span>${stamp(t)}</span></div>
 <h2 class="headline">${esc(t.title)}</h2>
 ${t.heat?`<p>${b.unit} ${esc(t.heat)}</p>`:''}
 ${t.s==='github'?projectStats(t):''}
 ${t.desc?`<p class="excerpt">${esc(t.desc)}</p>`:''}
 <div class="buttons"><a class="btn primary" rel="noreferrer" target="_blank" href="${esc(t.url)}">${ico('open')}${t.sample&&t.s!=='github'?'在平台搜索':'查看原文'}</a>
 <button class="btn" data-star="${esc(key(t))}">${ico('saved',saved(t)?'marked':'')}${saved(t)?'已收藏':'收藏'}</button>
 <button class="btn" data-do="subscribe">${ico('plus')}订阅</button></div>
 <button class="btn one-ai" data-studio="one" data-index="${items.indexOf(t)}">${ico('ai')}仅处理这一条</button>
 ${related.length?'<h3>其他平台相近标题</h3>'+related.map(x=>`<button class="story" data-item="${items.indexOf(x)}">${logo(x.s)}${esc(x.title)}</button>`).join(''):''}
 <h3>${state.edition==='online'?'数据说明':'近 7 天排名'}</h3><div id="history"><p>${t.sample?'这是 2026 年 12 月 27 日的离线样本，标题已简写。样本不参与排名统计。':'正在读取本地记录…'}</p></div>`);
 if(t.pool){$('#history').parentElement.querySelector('h3:last-of-type').textContent='入选说明';$('#history').innerHTML='<p>通过 GitHub 仓库检索筛选，独立于趋势原榜，不计入每日涨幅。</p>';return}
 if(state.edition==='online'){$('#history').textContent='在线版仅提供最新一期的榜单与排名变化。';return}
 if(t.sample||preview)return;
 const box=$('#history');
 try{
  const data=await api('history',{source:t.s,title:t.title});
  if(data.length<2){box.innerHTML='<p>需要至少两次采集到同一标题才能绘制曲线。</p>';return}
  const max=Math.max(2,...data.map(d=>d[1])),first=data[0][0],last=data.at(-1)[0];
  const points=data.map(([tm,v])=>[10+420*(tm-first)/(last-first),10+85*(v-1)/(max-1)]);
  box.innerHTML=`<p>最高第 ${Math.min(...data.map(d=>d[1]))} 名 · 共上榜 ${data.length} 次</p>
   <svg viewBox="0 0 440 110" class="chart"><polyline points="${points.map(p=>p.join(',')).join(' ')}"/>${points.map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="3"><title>${when(data[i][0],true)} 第${data[i][1]}名</title></circle>`).join('')}</svg>
   <div class="axis"><span>${when(first,true)}</span><span>${when(last,true)}</span></div>
   <details><summary>查看上榜时间线</summary>${data.reverse().map(([tm,r,h])=>`<p>${when(tm,true)}　 第 ${r} 名　 ${metric(h)}</p>`).join('')}</details>`
 }catch{box.textContent='无法连接本地服务'}
}
function navigate(p){
 page=p;if(page!=='boards')platform='all';cat='全部';q=$('#q').value='';expanded.clear();render();window.scrollTo(0,0)
}
function exportSaved(){
 if(!prefs.saved.length)return toast('还没有收藏');
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([JSON.stringify(prefs.saved,null,2)],{type:'application/json'}));
 link.download='观潮收藏.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function notify(){
 const now=state.enabled.flatMap(s=>state.boards[s].rows.map(t=>({...t,s})));
 if(previous&&prefs.notify&&window.Notification&&Notification.permission==='granted'){
  const news=now.filter(t=>!previous.has(key(t))&&match(t,prefs.sub)&&!match(t,prefs.blocked));
  if(news.length){try{new Notification('观潮 · '+news.length+' 条新订阅消息',{body:news.slice(0,3).map(t=>t.title).join('\n'),tag:'guanchao'})}catch{}}
 }
 previous=new Set(now.map(key))
}
async function update(){
 const data=await api('state');
 if(data.version!=='3.4.3-beta'||!['windows','docker'].includes(data.edition)){
   document.querySelector('#content').textContent='版本不一致。请关闭旧的观潮服务，完整解压 3.4.3-beta 后双击 Start.cmd，打开对应版本的本地地址 。';
   return
 }
 if(data.edition==='online'&&prefs.hiddenSources)data.enabled=data.enabled.filter(s=>!prefs.hiddenSources.includes(s));
 if(!state||JSON.stringify(data)!==JSON.stringify(state)){
  state=data;Hub.observe();
  const keep=prefs.saved.filter(v=>state.boards[v.s]);if(keep.length!==prefs.saved.length){prefs.saved=keep;save()}
  notify();render()
 }
 if(pending&&!state.active.length){
  pending=false;
  const failed=refreshBatch.filter(s=>state.boards[s]?.error);
  toast('本次采集 '+refreshBatch.length+' 个平台，失败 '+failed.length+' 个'+(failed.length?'（'+failed.map(s=>state.boards[s].name).join('、')+'）。详情见采集设置':'，已完成'))
 }
}
let nextPoll;
async function poll(){
 if(preview||polling)return;
 clearTimeout(nextPoll);
 polling=true;
 try{await update()}catch{if(pending){pending=false;toast('连接已断开，请刷新页面或检查服务。')}}
 polling=false;
 nextPoll=setTimeout(poll,state?.active.length?1200:15000)
}
let refreshBatch=[];
async function refresh(s){
 if(state.edition==="online"){await update();return toast("已读取总站最近一次采集结果")}
 if(preview)return modal('开启实时采集','<p>当前是离线预览，展示 2026-12-27 的历史样本。请解压完整版并双击 Start.cmd，浏览器会自动打开本地采集页面。</p>');
 const r=await api('refresh',s==='all'?{}:{source:s});
 if(!r.started.length)return toast(r.active.length?'采集中，请稍候':'当前无可刷新公共来源，请检查身份与访问');
 refreshBatch=r.started;pending=true;await poll()
}
document.addEventListener('click',async e=>{
 const el=e.target.closest('button');
 if(!el||!state)return;
 const d=el.dataset;
 try{
 if(d.preset!==undefined){preset(d.preset);return}
 if(d.compare){riseView=d.compare;render();return}
 if(d.page){platform='all';navigate(d.page)}
 if(d.platform){recordBoard(d.platform);platform=d.platform;cat='全部';q=$('#q').value='';page='boards';expanded.clear();render();window.scrollTo(0,0)}
 if(d.git){githubMode=d.git;render()}
 if(d.removeSite)await removeSite(d.removeSite);
 if(d.visit){dialog.close();platform=d.visit;navigate('boards')}
 if(d.cat){cat=d.cat;expanded.clear();render()}
 if(d.view){prefs.view=d.view;save();render()}
 if(d.expand){expanded.has(d.expand)?expanded.delete(d.expand):expanded.add(d.expand);render()}
 if(d.sync)await refresh(d.sync);
 if(d.item!==undefined)detail(items[+d.item]);
 if(d.star){
  const t=items.find(t=>key(t)===d.star)||prefs.saved.find(t=>key(t)===d.star);
  if(!t)return;
  const on=!saved(t);
  if(on)prefs.saved.unshift(t);else prefs.saved=prefs.saved.filter(v=>key(v)!==d.star);
  save();render();
  if(dialog.open){if(page==='saved'&&!on)dialog.close();else detail(t)}
  else toast(on?'已加入我的收藏':'已取消收藏')
 }
 if(d.remove!==undefined){prefs.sub.splice(+d.remove,1);save();render()}
 if(d.word){const f=$('#subscribe input');f.value+=(f.value?'，':'')+d.word;f.focus()}
 switch(d.do){
  case 'criteria':editCriteria();break;
  case 'rule':{
   const c=criteria('home');
   modal('总榜怎么排',`<p>纳入最近 ${c.hours} 小时采集过的来源，要求至少 ${c.sites} 个站点。基础分为 100 除以名次的平方根，再乘以各自平台权重。</p><p>相近标题合并后，取最高分，加上最多四个其他来源各自分数的 ${c.bonus}%。同一自定义域名在一个话题里只计一次。分数用于排序，不表示新闻真实性或阅读人数。</p><button class="btn" data-do="criteria">调整筛选标准</button>`);break
  }
  case 'sites':sites();break;
  case 'addSite':siteForm();break;
  case 'confirmSite':await confirmSite();break;
  case 'purge':await removeSite('all');break;
  case 'clear': navigate(page);break;
  case 'back':navigate('home');break;
  case 'brief':brief();break;
  case 'settings':settings();break;
  case 'theme':prefs.theme=prefs.theme==='dark'?'light':'dark';theme();save();break;
  case 'close':dialog.close();break;
  case 'subscribe':subscribe();break;
  case 'export':exportSaved();break;
 }
 }catch{toast('未完成操作，请检查本地服务')}
});
function words(s){return [...new Set(s.split(/[,，、\n]/).map(v=>v.trim()).filter(Boolean))]}
document.addEventListener('submit',async e=>{
 e.preventDefault();
 if(e.target.closest('.studio'))return;
 const f=new FormData(e.target);
 if(e.target.id==='criteriaForm'){
  const c=readCriteria(e.target);
  if(problem(c)){$('#estimate').textContent=problem(c);return}
  try{applyCriteria(editing,c)}catch{$('#estimate').textContent='无法写入浏览器，请检查存储权限或剩余空间。';return}
  if(page==='boards'&&platform==='github'&&githubMode==='trend')githubMode='picks';
  dialog.close();render();toast('筛选标准已保存');return
 }
 if(e.target.id==='siteForm'){await checkSite(f);return}
 if(e.target.id==='subscribe'){
  const add=words(f.get('words'));if(!add.length)return;
  prefs.sub=[...new Set([...prefs.sub,...add])];save();dialog.close();navigate('bell')
 }else{
  const enabled=f.getAll('src'),minutes=Number(f.get('minutes'));
  if(!enabled.length){alert('请至少保留一个平台');return}

  if(!preview){
   const intervals=Object.fromEntries([...f].filter(([k,v])=>k.startsWith('rate-')&&v!=='').map(([k,v])=>[k.slice(5),Number(v)]));
   try{await api('config',{enabled,minutes,intervals})}catch{alert('未能连接本地服务');return}
  }else state.enabled=enabled;
  prefs.blocked=words(f.get('blocked'));
  prefs.notify=!!f.get('notify')&&!!window.Notification&&await Notification.requestPermission()==='granted';
  save();dialog.close();render();
  if(!preview){await update();}
  toast(f.get('notify')&&!prefs.notify?'浏览器未允许通知，其他设置已保存':'设置已保存')
 }
});
$('#q').addEventListener('input',e=>{q=e.target.value.trim().toLowerCase();if(state)render()});
document.addEventListener('keydown',e=>{if(e.key==='/'&&!dialog.open&&!e.target.closest('#gc-chat')&&e.target!==$('#q')){e.preventDefault();$('#q').focus()}});
dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
async function init(){
 try{
  if(preview){state=window.DEMO.state;sample=window.DEMO.sample;render()}
  else{sample=await api('sample');await update();poll()}
 }catch(e){console.error(e);$('#content').innerHTML='<article class="empty">未连接到观潮服务，请确认服务正在运行并重新加载。</article>'}
}
dialog.addEventListener('close',discardTicket);
init();


function combined(rows,c=criteria('home')){
 const all=group(rows.slice().sort((a,b)=>a.rank-b.rank));
 return all.map(cluster=>{
  const seen=new Set(),scores=[];
  for(const t of cluster){
   const origin=custom(t.s)?state.boards[t.s].name:t.s;
   if(seen.has(origin))continue;
   seen.add(origin);
   const w=(c.weights[t.s]??defaultWeight(t.s))/100;
   scores.push(w*100/Math.sqrt(t.rank))
  }
  scores.sort((a,b)=>b-a);
  return {cluster,score:scores[0]+scores.slice(1,5).reduce((sum,x)=>sum+c.bonus/100*x,0),n:scores.length}
 }).filter(g=>g.n>=c.sites).sort((a,b)=>(c.order==='sites'?b.n-a.n:0)||b.score-a.score||b.n-a.n||a.cluster[0].rank-b.cluster[0].rank)
}
function totalBoard(){
 const groups=combined(items);
 const rank=groups.map(({cluster,score,n},i)=>{
  const t=cluster[0];
  return `<div class="line overall">
   <span class="rank r${i+1}">${pad(i+1)}</span>
   <div class="lit"><button class="title" data-item="${items.indexOf(t)}">${hi(t.title)}</button>
   <div class="subline">${cluster.map(v=>`<button title="查看这条来源" data-item="${items.indexOf(v)}">${logo(v.s)}${state.boards[v.s].name} · #${v.rank}</button>`).join('')}
   ${n>1?'<small class="hot">'+n+' 站共榜</small>':''}${custom(t.s)||['un','it','cv'].includes(t.s)?'内容顺序':''}</div></div>
   <strong class="points">${score.toFixed(1)}</strong>${bookmark(t)}</div>`
 }).join('');
 const shortcuts=state.enabled.map(s=>{
  const b=state.boards[s];
  const count=isSample?sample[s]?.length:b.rows.length||(s==='github'?state.projects.length:0);
  return `<button data-platform="${s}">${logo(s)}<span>${b.name}</span><small>${count?count+' 条':state.active.includes(s)?'采集中':b.error?'未连接':'暂无'}</small>${ico('right')}</button>`
 }).join('');
 return `<div class="totals"><div>${groups.length?`<article>
 <div class="totop"><h2>综合排行</h2><span>${groups.length} 个话题</span><button data-do="rule">综合分 ⓘ</button></div>${rank}</article>`:empty()}</div>
 <aside><article><div class="totop"><h2>平台分榜</h2><button data-platform="all">全部 ${ico('right')}</button></div>
 <div class="jump">${shortcuts}</div><button class="more" data-do="sites">${ico('plus')} ${state.edition==='online'?'下载自托管版':'添加与管理网站'}</button></article></aside></div>`
}
function boardOrder(includeHidden=false){
 const all=[...new Set([...(prefs.boardOrder||[]),...state.enabled])];
 const pinned=prefs.pinned||[],hidden=prefs.removed||[];
 const visible=all.filter(s=>state.enabled.includes(s)&&(includeHidden||!hidden.includes(s)))
   .sort((a,b)=>Number(pinned.includes(b))-Number(pinned.includes(a)));
 return visible.length||includeHidden?visible:state.enabled.slice(0,1)
}
function platformBar(){
 return `<div class="platforms"><button data-platform="all" class="${platform==='all'?'active':''}">全部分榜</button>${boardOrder().map(s=>`<button draggable="true" data-board="${s}" data-platform="${s}" title="拖动排序 · ${esc(state.boards[s].name)}" class="${s===platform?'active':''}">${logo(s)}<span>${(prefs.pinned||[]).includes(s)?'★ ':''}${esc(state.boards[s].name)}</span></button>`).join('')}<button data-layout="manage">管理栏目</button><button data-layout="sticky">${prefs.stickBar?"取消固定":"固定栏"}</button><button data-do="sites">${ico('plus')}添加网站</button></div>`
}
function manageBoards(){
 const y=$('#panel').scrollTop;
 modal('管理栏目',`<p>拖动栏目排序，或使用上下移动按钮。星标栏目固定在前面。移除只影响平台分榜，仍可在这里恢复。若要停止采集，请到采集设置取消勾选。</p>
 ${boardOrder(true).map(s=>{
   const hidden=(prefs.removed||[]).includes(s),pinned=(prefs.pinned||[]).includes(s);
   const b=(a,t)=>`<button class="btn" data-layout="${a}" data-id="${s}">${t}</button>`;
   return `<div class="board-edit" draggable="${!hidden}" data-board="${s}"><b>${esc(state.boards[s].name)}</b>${hidden?b('restore','恢复'):b('up','上移')+b('down','下移')+b('pin',pinned?'取消置顶':'置顶')+b('hide','移除')}</div>`
 }).join('')}<div class="buttons"><button class="btn" data-layout="reset">恢复默认布局</button><button class="btn primary" data-do="close">完成</button></div>`);
 $('#panel').scrollTop=y
}
function layoutDone(){
 save();render();if(dialog.open&&$('.board-edit'))manageBoards()
}
function moveBoard(s,target){
 const ids=boardOrder(true),i=ids.indexOf(s),j=ids.indexOf(target);
 if(i<0||j<0||i===j)return;
 if((prefs.pinned||[]).includes(s)!==(prefs.pinned||[]).includes(target))return toast('请先调整置顶状态，再在同组拖动');
 ids.splice(i,1);ids.splice(j,0,s);prefs.boardOrder=ids;layoutDone()
}
let draggedBoard='';
document.addEventListener('dragstart',e=>{
 const b=e.target.closest('[data-board]');if(!b||!b.draggable)return;
 draggedBoard=b.dataset.board;e.dataTransfer.setData('text/plain',draggedBoard)
});
document.addEventListener('dragover',e=>{if(draggedBoard&&e.target.closest('[data-board]'))e.preventDefault()});
document.addEventListener('drop',e=>{
 const b=e.target.closest('[data-board]');if(!draggedBoard||!b)return;
 e.preventDefault();moveBoard(draggedBoard,b.dataset.board);draggedBoard=''
});
document.addEventListener('dragend',()=>{draggedBoard=''});
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-layout]');if(!b)return;
 const {layout:a,id:s}=b.dataset,ids=boardOrder();
 if(a==='manage')return manageBoards();
 if(a==='sticky')prefs.stickBar=!prefs.stickBar;
 if(a==='reset'){prefs.stickBar=false;prefs.boardOrder=[];prefs.pinned=[];prefs.removed=[]}
 if(a==='pin'){const p=prefs.pinned||[];prefs.pinned=p.includes(s)?p.filter(k=>k!==s):p.concat(s)}
 if(a==='hide'){
   if(ids.length<=1)return toast('请至少保留一个栏目');
   prefs.removed=[...(prefs.removed||[]),s];if(platform===s)platform='all'
 }
 if(a==='restore')prefs.removed=(prefs.removed||[]).filter(k=>k!==s);
 if(a==='up'||a==='down')return moveBoard(s,ids[ids.indexOf(s)+(a==='up'?-1:1)]);
 layoutDone()
});
const memoryKey='gc341.boardMemory';
function readMemory(){
 try{return JSON.parse(localStorage.getItem(memoryKey))||{}}catch{return {}}
}
function recordBoard(s){
 if(!['github','gitlab','weibo','zhihu','baidu','bili','douyin','cv','toutiao','v2ex','it','un','hn'].includes(s))return;
 const m=readMemory();if(!m.enabled||!state.boards[s]||state.boards[s].paused)return;
 m.counts[s]=(m.counts[s]||0)+1;
 try{localStorage.setItem(memoryKey,JSON.stringify(m))}catch{toast('本机偏好保存失败')}
}
function memorySummary(){
 const m=readMemory();
 return m.enabled?Object.entries(m.counts).filter(([s])=>state.boards[s]).sort((a,b)=>b[1]-a[1]).map(([s,n])=>state.boards[s].name+' '+n+' 次').join('、'):''
}
function growth(t){return Number(String(t.heat||'').replaceAll(',',''))||0}
function projectStats(t){
 return `<div class="stats">${t.language?'<span>'+esc(t.language)+'</span>':''}<span>★ ${t.stars?Number(t.stars).toLocaleString():'未知'}</span>${t.pool?'<span>'+esc(t.license||'许可证未知')+'</span><span class="gain">推送于 '+esc(t.pushed||'未知')+'</span>':'<span class="gain">'+(growth(t)?'今日 +'+growth(t).toLocaleString()+' ★'+(rate(t)!==null?' · '+rate(t).toFixed(2)+'%':''):'今日增量未知')+'</span>'}</div>`
}
function projects(){
 const rows=items,c=criteria('github');
 return `<div class="gitmodes">${Object.entries({picks:'精选项目',fast:'今日飙升',trend:'趋势原榜'}).map(([key,name])=>`<button data-git="${key}" class="${githubMode===key?'active':''}">${name}</button>`).join('')}</div>
 <p>${githubMode==='picks'?(state.projects.length?'仓库搜索候选':'趋势榜候选'+(c.strict?' · 严格校验':' · 缺少许可证与推送日期，已跳过这两项'))+' · 累计星标 ≥ '+c.min+(c.max?' 且 ≤ '+c.max:'')+' · 符合 '+rows.length+' 个。':githubMode==='fast'?'今日至少新增 '+c.gain+' 星，按'+(c.fastOrder==='rate'?'相对增幅':'新增星标数')+'排序。':'保留 GitHub Trending 原始顺序，不受自定义标准影响。'}${isSample?' 当前为离线样本。':''}</p>
 <div class="projectgrid">${rows.map((t,i)=>`<article class="project"><div class="origin"><span class="rank r${i+1}">${pad(i+1)}</span>
 <button class="title" data-item="${items.indexOf(t)}">${hi(t.title)}</button>${bookmark(t)}</div>
 <p>${esc(t.desc)||'请查看仓库说明'}</p>${projectStats(t)}
 <a class="more" href="${esc(t.url)}" target="_blank" rel="noreferrer">打开项目 ${ico('open')}</a></article>`).join('')}</div>
 ${!rows.length?'<article class="empty">没有符合条件的项目。可放宽筛选标准，或切换到趋势原榜。</article>':''}`
}
function singleBoard(){
 const b=state.boards[platform];
 const desc={it:'按最新资讯顺序排列',cv:'按论文源顺序排列，点击标题查看摘要',un:'按新闻源顺序排列',v2ex:'热门讨论 · 数字为回复数',hn:'按首页讨论顺序排列',bili:'站内热门搜索词',github:'开源项目观察'};
 const intro=custom(platform)?'按页面或订阅源原始顺序展示，不代表热度':desc[platform]||b.unit+' · 保留平台原始顺序';
 const head=`<div class="boardinfo">${logo(platform)}<h2>${b.name}</h2><span>${intro}</span><a href="${esc(b.home)}" target="_blank" rel="noreferrer">原站 ${ico('open')}</a></div>`;
 const status=(!preview&&b.error)?'<p>最近一次更新未成功 · '+esc(b.error)+(b.stamp?'。显示上次缓存。':'')+'</p>':'';
 if(platform==='github'&&(items.length||state.projects.length||b.rows.length||isSample))return head+status+projects();
 if(!items.length)return head+status+(q?empty():`<article class="empty"><h2>暂无可展示的内容</h2><p>${preview?'此来源不在离线样本中，请启动完整版。':'请检查筛选标准、采集状态、网络和屏蔽词。'}</p><button class="btn" data-do="settings">采集设置</button></article>`);

 return head+status+'<article class="list">'+items.map(t=>`<div class="line"><span class="rank r${t.rank}">${t.rank}</span><div class="lit"><button class="title" data-item="${items.indexOf(t)}">${hi(t.title)}</button>
 ${t.desc?'<div class="blurb">'+esc(t.desc)+'</div>':''}
 <div class="subline">${stamp(t)} ${t.heat?b.unit+' '+metric(t.heat):''} ${delta(t)}</div></div>${bookmark(t)}</div>`).join('')+'</article>'
}
function discardTicket(){
 if(ticket&&!preview)api('site/discard',{ticket}).catch(()=>{});
 ticket=''
}
function sites(){
 if(state.edition==="online")return Studio.downloads();
 discardTicket();
 const savedSites=Object.entries(state.boards).filter(([s])=>custom(s));
 modal('网站与本地隐私',`<h3>我的网站 · ${savedSites.length} / 12</h3>
 ${savedSites.map(([s,b])=>`<div class="siteitem"><button data-visit="${s}">${logo(s)}${esc(b.home)}</button><button data-remove-site="${s}">移除</button></div>`).join('')}
 <p>${state.mode==='official'?'官方模式只接收总站榜单。需添加个人网站时，请切换至混合或独立模式。':'支持公开 HTTPS 网页和 RSS / Atom。验证成功后先预览，再加入平台分榜。'}</p>
 <button class="btn primary" data-do="addSite" ${state.mode==='official'?'disabled':''}>${ico('plus')}添加网站</button>
 <h3>数据保存在本机</h3><p>默认仅向本机开放端口。网址、采集记录和平台设置保存在本地 SQLite。订阅、收藏和屏蔽词保存在当前浏览器。没有云端同步或访问统计，数据未单独加密，请勿添加私密链接。</p>
 <p>抓取会向目标网站发出请求。自定义网站不传浏览器 Cookie，直接连接，网站可见出口 IP。自定义内容只可手动选入模型请求，请在发送前核对。点击文章将用浏览器打开外站。</p>
 <h3>清理数据</h3><p>删除全部采集记录、自定义来源、此浏览器的观潮设置、收藏、插件设置、后台任务及服务调用记录，并关闭定时采集。每日额度计数保留。已导出文件和浏览器历史需另行管理。</p>
 <button class="btn danger" data-do="purge">清除本地数据</button>`)
}
function siteForm(){
 discardTicket();
 modal('添加公开网站',`<form id="siteForm"><label for="address">网站或订阅地址</label>
 <input class="field" id="address" type="url" name="url" required maxlength="1536" placeholder="https://example.org/feed.xml" autocomplete="off" spellcheck="false">
 <p>请填写公开网页或 RSS / Atom 的最终地址，不接受私有链接、IP、参数、附件和登录页面。网页必须含至少三个同域文章链接。</p>
 <label class="consent"><input type="checkbox" name="direct" required>我了解验证及后续采集会直连此域名，不使用浏览器登录状态或系统 HTTP 代理。网站可见出口 IP。</label>
 <div class="buttons"><button type="button" class="btn" data-do="sites">返回</button><button class="btn primary" type="submit">验证并预览</button></div>
 <p id="feedback" role="status">${preview?'离线预览仅检查网址格式。联网验证和保存需要运行完整版。':''}</p></form>`)
}
function formatCheck(address){
 if(!/^https:\/\//i.test(address)||/[?#\\\s]/.test(address))return false;
 try{
  const u=new URL(address);
  return !u.username&&!u.password&&!u.port&&!address.split('/')[2].includes('@')&&/^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]+)$/i.test(u.hostname)&&!/(^|\.)(?:internal|localhost|local|test|invalid|lan|home|arpa|onion|example|corp)$/i.test(u.hostname)&&!/\.(exe|pdf|apk|msi|zip|js|bat|png|jpg|mp[34])$/i.test(u.pathname)
 }catch{return false}
}
async function checkSite(form){
 const url=form.get('url').trim(),feedback=$('#feedback');
 if(!formatCheck(url)){feedback.textContent='请输入有效的公开 HTTPS 域名地址，去除账号、端口、参数及锚点。';return}
 if(preview){feedback.textContent='仅格式初检通过，未联网、未保存。实际验证请启动 Start.cmd。';return}
 if(siteBusy)return;
 siteBusy=true;feedback.textContent='正在检查域名、证书和返回内容…';
 const field=$('#address');field.disabled=true;
 try{
  const result=await api('site/preview',{url,direct:form.has('direct')});
  if(!dialog.open||feedback!==$('#feedback')){api('site/discard',{ticket:result.ticket}).catch(()=>{});return}
  ticket=result.ticket;
  modal('确认添加网站',`<p class="address">${esc(result.url)}</p><h3>${result.kind} · 识别出 ${result.count} 条内容</h3>
  <ol>${result.titles.map(t=>'<li>'+esc(t)+'</li>').join('')}</ol><p>请确认以上标题确实是你想要的内容。确认后会在本机保存，并按采集设置更新。</p>
  <div class="buttons"><button class="btn" data-do="sites">取消</button><button class="btn primary" data-do="confirmSite">确认添加</button></div><p id="feedback"></p>`)
 }catch(e){feedback.textContent=e.message}
 finally{siteBusy=false;field.disabled=false}
}
async function confirmSite(){
 if(!ticket||siteBusy)return;
 siteBusy=true;
 try{
  const result=await api('site/add',{ticket});ticket='';await update();dialog.close();platform=result.source;navigate('boards');toast('网站已加入本地分榜')
 }catch(e){if($('#feedback'))$('#feedback').textContent=e.message}
 finally{siteBusy=false}
}
async function removeSite(s){
 if(!confirm(s==='all'?'确定清除采集数据、本地账号绑定、扩展、兴趣与浏览器偏好并关闭自动采集？外部令牌、挂载文件和模型凭据须单独管理。此操作无法撤销。':'移除此网站及其采集记录和收藏？'))return;
 try{
  if(!preview)await api('purge',{source:s});
  if(s==='all'){localStorage.removeItem(memoryKey);localStorage.removeItem('guanchao.sun.avatar.v1');localStorage.removeItem('gc3');localStorage.removeItem('gc3-studio');for(const k of ['installed','interest','feeds'])localStorage.removeItem('gc33.'+k);Hub.clear();location.reload();return}
  prefs.saved=prefs.saved.filter(t=>t.s!==s);if(prefs.criteria){delete prefs.criteria[s];if(prefs.criteria.home)delete prefs.criteria.home.weights[s]}save();await update();sites()
 }catch(e){alert(e.message)}
}

