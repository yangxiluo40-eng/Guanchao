'use strict';
// Source selection, matching and local ranking share a single set of rules.
const Streams=(()=>{
 let chosen='',folder='',recipes=[],feedRows=[],last=null,version=0;
 const button=(action,label,id='',css='')=>`<button type="button" class="btn ${css}" data-stream="${action}" data-key="${esc(id)}">${esc(label)}</button>`;
 const check=v=>v?'checked':'';
 const note=t=>`<p class="h-note">${esc(t)}</p>`;
 const contains=(s,w)=>s.toLowerCase().includes(w.toLowerCase());
 const uid=()=>Array.from(crypto.getRandomValues(new Uint32Array(4)),n=>n.toString(16).padStart(8,'0')).join('');
 const defaults=()=>({id:uid(),name:'',any:[],all:[],none:[],sources:[],scope:'selected',folders:[],onlyTitle:false,author:'',hours:0,limit:0,sort:'rank',notify:false,feed:true,on:true});
 function rules(){
   if(!Array.isArray(prefs.subscriptions)){
     prefs.subscriptions=(prefs.sub||[]).map(w=>({...defaults(),name:w,any:[w],scope:'boards',onlyTitle:true,notify:true,feed:false}));
     if(prefs.subscriptions.length)save()
   }
   return prefs.subscriptions
 }
 function commit(changes){
   const next={...prefs,...changes};
   try{localStorage.setItem('gc3',JSON.stringify(next))}
   catch{throw Error('保存失败，请检查浏览器存储权限或剩余空间。')}
   Object.assign(prefs,changes)
 }
 async function sync(){
   if(preview||state?.edition==='online')return false;
   const seq=++version;
   let next;
   try{next=await api('work/public',{})}catch{next=[]}
   if(seq!==version||JSON.stringify(next)===JSON.stringify(recipes))return false;
   recipes=next;feedRows=[];return true
 }
 function sources(){
   const boards=Object.entries(state.boards).map(([id,b])=>({
     id,name:b.name,fallback:b.access==='fallback',kind:custom(id)?'我的网站':'内置平台',group:'public',board:true,
     paused:!state.enabled.includes(id)||b.paused,rows:b.rows,stamp:b.stamp,error:b.error
   }));
   if(state.boards.github)boards.push({
     id:'github:projects',name:'GitHub · 活跃精选候选',kind:'内置平台',group:'public',
     paused:!state.enabled.includes('github')||state.boards.github.paused,rows:state.projects||[],stamp:state.projectTime
   });
   return boards.concat(recipes.map(r=>({...r,id:'work:'+r.id,kind:'公开工坊',group:'extra'})),Hub.extensions())
 }
 function pool(){
   return sources().filter(x=>!x.paused).flatMap(x=>x.rows.map((v,i)=>({
     ...v,s:x.id,group:x.group,origin:x.name+(x.fallback?' · 匿名回退':''),board:x.board,rank:v.rank||i+1,stamp:x.stamp||0
   }))).filter(t=>!match(t,prefs.blocked))
 }
 function matches(t,r){
   if(r.scope==='boards'?!t.board:!r.sources.includes(t.s))return false;
   if(r.hours&&(!t.stamp||Date.now()/1000-t.stamp>r.hours*3600))return false;
   if(r.author){
     const author=t.author||(['github','github:projects','gitlab'].includes(t.s)?t.title.split('/')[0].trim():'');
     if(author.toLowerCase()!==r.author.toLowerCase())return false
   }
   const text=t.title+(r.onlyTitle?'':' '+(t.desc||''));
   const has=w=>contains(text,w);
   return (!r.any.length||r.any.some(has))&&r.all.every(has)&&!r.none.some(has)
 }
 function hits(rows,r){
   const found=rows.filter(t=>matches(t,r));
   found.sort((a,b)=>r.sort==='recent'?b.stamp-a.stamp||a.rank-b.rank:a.rank-b.rank||b.stamp-a.stamp);
   return r.limit?found.slice(0,r.limit):found
 }
 function combine(rows,subscriptions){
   const map=new Map();
   for(const r of subscriptions){
     if(!r.on)continue;
     for(const t of hits(rows,r)){
       if(!map.has(t))map.set(t,[]);
       map.get(t).push(r)
     }
   }
   return map
 }
 const searchable=t=>!q||contains([t.title,t.desc,t.origin,t.author].join(' '),q);
 function notify(){
   const rows=pool(),signature=t=>t.s+'|'+t.title;
   if(last&&prefs.notify&&window.Notification?.permission==='granted'){
     const fresh=[...combine(rows,rules().filter(r=>r.notify)).keys()].filter(t=>!last.has(signature(t)));
     if(fresh.length)try{new Notification('观潮 · '+fresh.length+' 条订阅更新',{body:fresh.slice(0,3).map(t=>t.title).join('\n'),tag:'guanchao'})}catch{}
   }
   last=new Set(rows.map(signature))
 }
 const groups=()=>[...new Set(rules().flatMap(r=>r.folders))];
 function renderBell(){
   const rs=rules(),rows=pool(),folders=groups();
   if(!folders.includes(folder))folder='';
   const visible=rs.filter(r=>!folder||r.folders.includes(folder));
   const selected=visible.find(r=>r.id===chosen);
   if(!selected)chosen='';
   const active=selected?[selected]:visible;
   const combined=combine(rows,active),results=[...combined.keys()].filter(searchable);
   if(!selected)results.sort((a,b)=>b.stamp-a.stamp||a.rank-b.rank);
   items=results.filter(t=>t.board);
   $('.meta').innerHTML=`<span><b>${rs.filter(r=>r.on).length}</b> 个启用中的订阅</span><em></em><span><b>${results.length}</b> 条匹配</span>`;
   $('#switcher').innerHTML=folders.length?`<div class="sc-tabs">${['',...folders].map(f=>button('folder',f||'全部栏目',f,folder===f?'primary':'')).join('')}</div>`:'';
   $('#extra').innerHTML=`<div class="sc-top"><div><b>我的订阅</b> <small>${rs.length}</small></div><div class="buttons">${button('manage','管理订阅')}${button('new','＋ 新建订阅','','primary')}</div></div>
   ${rs.length?`<div class="sc-strip">${visible.map(r=>`<button class="sc-tile ${chosen===r.id?'active':''}" data-stream="pick" data-key="${esc(r.id)}"><strong>${esc(r.name)}</strong><span>${!r.on?'已暂停':hits(rows,r).length+' 条匹配'} · ${r.feed?'加入信息流':'仅订阅'} </span></button>`).join('')}</div>`:''}`;
   $('.tabs').hidden=false;
   $('.tabs').innerHTML=button('pick','全部匹配','',!selected?'active':'')+(selected?button('edit','编辑当前订阅',selected.id):'');
   $('.actions').innerHTML=button('sources','来源管理')+'<button class="btn" data-sync="all">刷新榜单</button>';
   const missing=selected?.scope==='selected'?selected.sources.filter(id=>!sources().some(s=>s.id===id&&!s.paused)):[];
   const notice=missing.length?'<p class="h-msg">有 '+missing.length+' 个所选来源暂停或不可用，未扩大匹配范围。请检查来源管理。</p>':'';
   $('#content').className='';
   $('#content').innerHTML=notice+(results.length?`<article class="list">${results.map(t=>`<div class="line">${t.board?logo(t.s):'<span class="sc-mark">源</span>'}
    <div class="lit">${t.board?`<button class="title" data-item="${items.indexOf(t)}">${hi(t.title)}</button>`:link(t)}
    <div class="subline">${esc(t.origin)} · ${esc(combined.get(t).map(r=>r.name).join('、'))} ${t.stamp?when(t.stamp,true):''}</div></div>
    ${t.board?bookmark(t):''}</div>`).join('')}</article>`:
   `<article class="empty">${ico('bell')}<h2>${!rs.length?'从一个感兴趣的话题开始':selected&&!selected.on?'这条订阅已暂停':'暂时没有匹配内容'}</h2>
     <p>${!rs.length?'选择来源，按关键词筛选，或者订阅整个网站。':q?'试试清除搜索词。':'可以调整条件、启用来源或等下一次更新。'}</p>
     ${selected?button('edit','调整订阅',selected.id):button('new','新建订阅','','primary')}</article>`);
   $('footer').innerHTML='<span>匹配已采集的最新列表。更新频率跟随各来源，插件需手动读取。</span><button data-do="settings">采集与通知设置</button>'
 }
 function link(t){return `<a class="title" href="${esc(t.url)}" target="_blank" rel="noreferrer noopener">${hi(t.title)}</a>`}
 function manage(){
   modal('管理订阅',`<div class="hub">${button('new','新建订阅','','primary')}
   ${rules().map((r,i)=>`<section class="h-card"><b>${esc(r.name)}</b>
   ${note([r.on?'启用':'暂停',r.scope==='boards'?'全部已启用榜单':r.sources.length+' 个来源',r.folders.join('、'),r.feed?'加入信息流':'仅订阅',r.notify?'提醒已选':'不提醒'].filter(Boolean).join(' · '))}
   <div class="buttons">${button('edit','编辑',r.id)}${button('toggle',r.on?'暂停':'启用',r.id)}${i?button('up','上移',r.id):''}${button('delete','删除',r.id,'danger')}</div></section>`).join('')||note('还没有订阅。')}</div>`)
 }
 function sourceLabel(x){
   return x.paused?'暂停':x.error?'更新失败':x.rows.length?x.rows.length+' 条':x.kind==='来源插件'?'待手动读取':'暂无数据'
 }
 function sourceManager(){
   const ss=sources();
   modal('来源管理',`<div class="hub"><div class="buttons"><button class="btn primary" data-work="new">添加网站</button><button class="btn" data-do="sites">管理分榜网站</button><button class="btn" data-work="list">采集工坊</button><button class="btn" data-hub="extensions">扩展中心</button><button class="btn" data-do="settings">采集设置</button></div>
   ${note('这里列出可订阅的公开来源。私人规则和账号内容不会进入订阅。')}
   ${[...new Set(ss.map(x=>x.kind))].map(kind=>`<h3>${kind}</h3>${ss.filter(x=>x.kind===kind).map(x=>`<div class="sc-source"><div><b>${esc(x.name)}</b>${note([sourceLabel(x),x.stamp?when(x.stamp,true):''].filter(Boolean).join(' · '))}</div>${button('follow','订阅',x.id)}</div>`).join('')}`).join('')}</div>`)
 }
 function edit(id='',seed={}){
   const r=rules().find(v=>v.id===id)||{...defaults(),...seed};
   const ss=sources(),missing=r.sources.filter(s=>!ss.some(x=>x.id===s));
   const field=(key,label,ph='',len=240)=>`<label>${label}<input class="field" name="${key}" maxlength="${len}" value="${esc(Array.isArray(r[key])?r[key].join('，'):r[key])}" placeholder="${esc(ph)}"></label>`;
   const toggle=(k,title)=>`<label class="sc-check"><input type="checkbox" name="${k}" ${check(r[k])}>${title}</label>`;
   modal(id?'编辑订阅':'新建订阅',`<form id="sc-editor" class="hub" data-key="${esc(r.id)}">
    <div class="sc-grid">${field('name','订阅名称','例如 计算机视觉',80)}${field('folders','所属栏目','例如 科研，技术')}</div>
    ${groups().length?'<div class="buttons">'+groups().map(f=>button('addFolder',f,f)).join('')+'</div>':''}
    <h3>选择来源</h3>
    <label class="sc-check"><input type="checkbox" name="boards" ${check(r.scope==='boards')}> 全部已启用原榜（含以后添加的网站，不含精选候选、工坊和插件）</label>
    <fieldset id="sc-sources">
    ${[...new Set(ss.map(x=>x.kind))].map(k=>`<div class="sc-group">${k}</div><div class="sc-picks">${ss.filter(x=>x.kind===k).map(x=>`<label><input type="checkbox" name="src" value="${esc(x.id)}" ${check(r.sources.includes(x.id))}><span>${esc(x.name)}<small>${sourceLabel(x)}</small></span></label>`).join('')}</div>`).join('')}
    ${missing.map(s=>`<label class="sc-check"><input type="checkbox" name="src" value="${esc(s)}" checked>已移除的来源 · ${esc(s)}</label>`).join('')}</fieldset>
    <h3>筛选条件</h3>${note('多个词用逗号分隔。关键词留空可订阅整个来源。支持项目名、领域或事件关键词。')}
    ${field('any','包含任一词','YOLO，目标检测，object detection')}
    <div class="sc-grid">${field('all','同时包含','可选')}${field('none','排除任一词','广告，教程')}</div>
    ${toggle('onlyTitle','只匹配标题，关闭后也匹配简介')}
    <details ${r.author||r.hours||r.limit||r.sort==='recent'?'open':''}><summary>作者、采集时间、排序与条数</summary>
    ${field('author','作者或仓库所有者','仅支持带作者的来源，或 GitHub / GitLab 的所有者',100)}
    <div class="sc-grid"><label>最近采集（小时，0 不限）<input name="hours" class="field" type="number" min="0" max="8760" value="${r.hours}"></label>
    <label>最多条数（0 不限）<input name="limit" class="field" type="number" min="0" max="1000" value="${r.limit}"></label></div>
    <label>排序<select name="sort" class="field"><option value="rank">原榜名次优先</option><option value="recent" ${r.sort==='recent'?'selected':''}>最近采集优先</option></select></label></details>
    ${toggle('on','启用此订阅')}${toggle('feed','在我的信息流中优先展示，并加入「已订阅」')}
    ${note('关闭优先展示后，公开内容仍可能按普通权重出现在综合信息流。')}
    ${toggle('notify','页面打开期间，新条目匹配时提醒（需开启采集设置中的浏览器通知）')}
    <div class="h-sticky"><span role="status" id="sc-preview"></span><button type="button" class="btn" data-do="close">取消</button><button class="btn primary" type="submit">保存订阅</button></div>
   </form>`);
   $('#sc-editor').addEventListener('input',previewRule);
   $('#sc-editor').addEventListener('submit',e=>{
     e.preventDefault();e.stopPropagation();
     try{
       const next=read(),rs=rules();
       if(!next.name)throw Error('请填写订阅名称');
       if(next.scope==='selected'&&!next.sources.length)throw Error('请至少选择一个来源');
       if(rs.some(x=>x.id!==next.id&&x.name===next.name))throw Error('请换一个订阅名称');
       commit({subscriptions:id?rs.map(x=>x.id===id?next:x):[...rs,next]});
       chosen=next.id;folder='';dialog.close();navigate('bell');toast('订阅已保存')
     }catch(err){$('#sc-preview').textContent=err.message}
   });
   previewRule()
 }
 function read(){
   const form=$('#sc-editor'),f=new FormData(form),r=defaults();
   r.id=form.dataset.key;r.scope=f.has('boards')?'boards':'selected';r.sources=f.getAll('src');
   for(const k of ['name','author','sort'])r[k]=f.get(k).trim();
   for(const k of ['any','all','none','folders'])r[k]=words(f.get(k));
   for(const k of ['hours','limit'])r[k]=Number(f.get(k));
   for(const k of ['onlyTitle','on','feed','notify'])r[k]=f.has(k);
   return r
 }
 function previewRule(){
   $('#sc-sources').disabled=$('#sc-editor [name=boards]').checked;
   const r=read();
   $('#sc-preview').textContent=r.scope==='selected'&&!r.sources.length?'请选择来源':'当前匹配 '+hits(pool(),r).length+' 条'
 }
 // Account feedback never leaves the page, including in browser storage.
 const privateHidden=new Set(),privateLess=new Set();
 const token=t=>JSON.stringify([t.s,t.title]);
 const reduced=t=>t.group==='private'?privateLess.has(t.s):(prefs.lessSources||[]).includes(t.s);
 function evaluate(t,interest,plugins,subscriptions,favs,memory){
   const base=interest[t.group]||0;
   let n=base;
   const reasons=['来源基础分 '+base];
   const add=(label,value)=>{n+=value;reasons.push(label+' '+(value>=0?'+':'')+value)};
   const text=t.title+' '+(t.desc||'');
   const terms=interest.terms.filter(w=>contains(text,w));
   if(terms.length)add('兴趣词「'+terms.join('、')+'」',terms.length*25);
   if(subscriptions.length)add('订阅「'+subscriptions.map(r=>r.name).join('、')+'」',40);
   if(t.group==='public'){
     for(const p of plugins)if(p.config.terms.some(w=>contains(text,w)))add('排序插件「'+p.name+'」',p.config.weight);
     if(favs.get(t.s))add('收藏过该来源',Math.min(20,favs.get(t.s)*4));
     if(memory?.enabled&&memory.counts[t.s])add('访问过该分榜',Math.min(20,memory.counts[t.s]*2))
   }
   if(reduced(t))add('减少此来源',-60);
   return {...t,subscriptions,reasons,score:n}
 }
 function feed(privateRows,interest,plugins,tab){
   const rows=pool(),subscriptions=combine(rows,rules().filter(r=>r.feed));
   const favs=new Map();
   if(prefs.useSaved)for(const t of prefs.saved)favs.set(t.s,(favs.get(t.s)||0)+1);
   const memory=prefs.useVisits?readMemory():null,hidden=new Set(prefs.hiddenFeed||[]);
   feedRows=rows.concat(privateRows).filter(t=>searchable(t)&&!match(t,prefs.blocked)&&
     (t.group==='private'?!privateHidden.has(token(t)):!hidden.has(token(t)))&&
     (tab==='all'||t.group===tab||(tab==='followed'&&subscriptions.has(t))))
     .map(t=>evaluate(t,interest,plugins,subscriptions.get(t)||[],favs,memory))
     .sort((a,b)=>b.score-a.score||a.rank-b.rank);
   return feedRows
 }
 function cards(){
   return '<article class="list sc-list">'+feedRows.map((t,i)=>`<div class="line">
     <div class="lit">${link(t)}<div class="subline">${esc(t.origin)} · ${t.score} 分
     ${t.subscriptions.map(r=>`<button class="sc-label" data-stream="goto" data-key="${esc(r.id)}">${esc(r.name)}</button>`).join('')}</div>
     <details><summary>为什么推荐给我？</summary>${note(t.reasons.join(' · '))}${note('同分时原榜名次靠前的优先。')}
      <div class="buttons">${button('hide','不感兴趣',i)}${button('less',reduced(t)?'恢复此来源':'减少此来源',i)}${t.group==='private'?'':button('follow','订阅此来源',t.s)}</div>
     </details></div></div>`).join('')+'</article>'
 }
 function signals(){
   return `<h3>可选的本机排序依据</h3>
    <label class="sc-check"><input id="sc-saved" type="checkbox" ${check(prefs.useSaved)}> 优先展示曾收藏过的来源</label>
    <label class="sc-check"><input id="sc-visit" type="checkbox" ${check(readMemory().enabled&&prefs.useVisits)} ${readMemory().enabled?'':'disabled'}> 使用已授权的分榜访问次数</label>
    ${note('仅在浏览器内计算，不发送给模型。记录开关位于小太阳的头像与偏好。')}
    ${button('reset','恢复全部隐藏内容和来源权重')}`
 }
 function clear(){privateHidden.clear();privateLess.clear();feedRows=[]}
 function feedback(a,i){
   const t=feedRows[i];if(!t)return;
   const priv=t.group==='private',hide=a==='hide',field=hide?'hiddenFeed':'lessSources';
   const set=priv?(hide?privateHidden:privateLess):new Set(prefs[field]||[]);
   const id=hide?token(t):t.s;
   if(set.has(id))set.delete(id);else set.add(id);
   if(!priv)commit({[field]:[...set].slice(-500)});
   Hub.draw();toast(hide?'已从信息流隐藏，可在兴趣与权重中恢复':set.has(id)?'已降低此来源的优先级':'已恢复此来源')
 }
 function act(a,id){
   switch(a){
     case 'new':return edit();
     case 'follow':{
       const s=sources().find(x=>x.id===id);if(!s)return toast('来源已变化，请重新选择');
       return edit('',{name:s.name,sources:[id]})
     }
     case 'sources':return sourceManager();
     case 'edit':return edit(id);
     case 'manage':return manage();
     case 'addFolder':{
       const field=$('#sc-editor [name=folders]');field.value=words(field.value+'，'+id).join('，');return
     }
     case 'goto':folder='';chosen=id;navigate('bell');return;
     case 'folder':folder=id;chosen='';break;
     case 'pick':chosen=chosen===id?'':id;break;
     case 'hide':case 'less':return feedback(a,+id);
     case 'reset':
       commit({hiddenFeed:[],lessSources:[]});privateLess.clear();privateHidden.clear();Hub.draw();return toast('已恢复隐藏内容及来源权重');
     case 'delete':case 'toggle':case 'up':{
       const rs=rules().slice(),i=rs.findIndex(x=>x.id===id);if(i<0)return;
       if(a==='delete'){
         if(!confirm('删除订阅「'+rs[i].name+'」？不会删除来源或收藏。'))return;
         rs.splice(i,1)
       }else if(a==='toggle')rs[i]={...rs[i],on:!rs[i].on};
       else if(i>0)[rs[i],rs[i-1]]=[rs[i-1],rs[i]];
       commit({subscriptions:rs});render();manage();return
     }
     default:return
   }
   render()
 }
 document.addEventListener('click',e=>{
   const b=e.target.closest('[data-stream]');if(!b||!state)return;
   try{act(b.dataset.stream,b.dataset.key)}catch(err){toast(err.message)}
 });
 return {sync,notify,renderBell,edit,sourceManager,feed,cards,signals,clear,
   fromItem:t=>edit('',{name:t.title.slice(0,80),any:[t.title],sources:[t.pool?'github:projects':t.s]}),
   saveSignals:()=>commit({useSaved:$('#sc-saved').checked,useVisits:$('#sc-visit').checked})}
})();
