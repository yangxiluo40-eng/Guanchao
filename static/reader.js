'use strict';
const Reader=(()=>{
 const domains={github:'github.com',gitlab:'gitlab.com',weibo:'weibo.com',zhihu:'zhihu.com',baidu:'baidu.com',douyin:'douyin.com',bili:'bilibili.com',toutiao:'toutiao.com',it:'ithome.com',v2ex:'v2ex.com',cv:'arxiv.org',un:'news.un.org',hn:'news.ycombinator.com'};
 const tokens={github:'GitHub',gitlab:'GitLab',v2ex:'V2EX'};
 const matches=(host,domain)=>host===domain||host.endsWith('.'+domain);
 const provider=host=>Object.keys(domains).find(k=>matches(host,domains[k]));
 function hostOf(url){
   try{
     const u=new URL(url);
     if(u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&/^[a-z0-9.-]+\.[a-z]{2,63}$/.test(u.hostname)&&!/(^|\.)(local|internal|localhost|test|invalid|lan|home)$/.test(u.hostname))return u.hostname
   }catch{}
   return ''
 }
 function clean(packet,host){
   if(!packet||typeof packet.host!=='string'||!matches(packet.host,host)||hostOf('https://'+packet.host)!==packet.host||!Array.isArray(packet.rows))throw Error('来源不匹配，请在对应平台页面重新授权。');
   const results=[],seen=new Set();
   for(const row of packet.rows.slice(0,150)){
     if(typeof row?.url!=='string'||typeof row.title!=='string'||!hostOf(row.url)||row.url.length>800)continue;
     const u=new URL(row.url),title=row.title.trim().slice(0,220);
     if(!title||/(?:[a-z0-9_-]{40}|\/logout|\/login|password|session|token|secret|oauth|api[_-]?key)/i.test(u.pathname))continue;
     u.hash='';
     if(u.hostname!=='news.ycombinator.com'||!/^\?id=\d+$/.test(u.search))u.search='';
     if(!seen.has(u.href)){results.push({title,url:u.href});seen.add(u.href)}
   }
   if(!results.length)throw Error('没有可用的文章链接。请等待内容加载完成，或换到带标题链接的页面。');
   return results
 }
 function open(site,url,kind='personal'){
   if($('#gc-reader'))return;
   url=url||state.boards[site]?.home;
   const host=domains[site]||hostOf(url);
   if(!host||!matches(hostOf(url),host))return toast('请先填写目标网站的 HTTPS 地址。');
   const name=state.boards[site]?.name||host;
   const d=document.createElement('dialog');
   let preview=[];
   const storageKey='gc36.browser.'+host;
   let saved={};
   try{saved=JSON.parse(localStorage.getItem(storageKey))||{}}catch{}

   d.id='gc-reader';
   d.innerHTML=`<div class="dialogHead"><h2>浏览器授权 · ${esc(name)}</h2><button class="icon" id="r-close" aria-label="关闭">×</button></div>
    <div class="hub r-body"><div class="w-intro"><b>仅授权本次读取 · ${esc(host)}</b>
    <p class="h-note">在原站打开目标列表，账号内容请先自行登录。观潮只接收你确认的标题和链接，不读取 Cookie、密码或令牌。仅在本页显示，不进公共榜、AI 或分享插件。</p>
    <a class="btn" target="_blank" rel="noopener noreferrer" href="${esc(url)}">打开原站 ↗</a></div>
    ${window.gcReadSource?`<p>在独立来源窗口打开网页，只保留一个 HTTPS 来源标签。确认就绪后读取。</p><button class="btn primary" id="r-fetch">读取来源窗口</button>`:`<h3>通过浏览器扩展</h3>
    <p>在来源页面点「观潮 · 本页授权」，预览并暂存选中项。回到这个窗口，再次点扩展交给观潮。</p>
    <details><summary>首次安装或使用独立浏览器</summary><p>打开 Chrome 或 Edge 扩展管理页，开启开发者模式，选择「加载已解压的扩展程序」，选中观潮包内的 browser-addon 文件夹。仅用于本机 8771 或 8768 端口。</p>
    <p>也可安装 Playwright 和 Chromium 后运行 Browser.cmd，Docker 用户在桌面运行 python browser_reader.py --port 8768。在新开的观潮窗口选择本功能。</p></details>`}
    <details class="r-filters" ${saved.limit?'open':''}><summary>筛选当前页面</summary>
    <div class="w-grid"><label>包含任一词<input class="field" id="r-any" value="${esc(saved.any)}" maxlength="100" placeholder="用逗号分隔"></label><label>排除任一词<input class="field" id="r-none" value="${esc(saved.none)}" maxlength="100"></label></div>
    <label>最多显示 1–150 条<input class="field" type="number" id="r-limit" min="1" max="150" value="${Number(saved.limit)||50}"></label>
    <div class="buttons"><button class="btn" id="r-save">记住筛选条件</button><button class="btn" id="r-forget">删除条件</button></div>
    <p class="h-note" id="r-note">仅保存本站筛选词和条数，不保存内容和授权。下次仍需手动读取。</p></details>
    <p id="r-status"  role="status">等待本次授权…</p><div id="r-list"></div>
    <div class="h-sticky"><button class="btn" id="r-all" hidden>全选</button><button class="btn primary" id="r-import" disabled>加入我的信息流</button></div></div>`;
   document.body.append(d);d.showModal();
   const status=$('#r-status'),list=$('#r-list'),add=$('#r-import'),all=$('#r-all');
   let raw=[],origin='';
   const limits=()=>({any:$('#r-any').value,none:$('#r-none').value,limit:Math.min(150,Math.max(1,Math.floor(Number($('#r-limit').value)||50)))});
   $('#r-save').onclick=()=>{
     try{localStorage.setItem(storageKey,JSON.stringify(limits()));$('#r-note').textContent='已记住 '+host+' 的筛选条件。'}catch{$('#r-note').textContent='浏览器未允许保存。'}
   };
   $('#r-forget').onclick=()=>{
     try{localStorage.removeItem(storageKey)}catch{$('#r-note').textContent='无法删除，请检查浏览器权限。';return}
     $('#r-any').value=$('#r-none').value='';$('#r-limit').value=50;$('#r-note').textContent='已删除筛选条件。';filter()
   };
   function filter(){
     if(!raw.length)return;
     const {any,none,limit}=limits(),keep=words(any),skip=words(none);
     preview=raw.filter(t=>(!keep.length||match(t,keep))&&!match(t,skip)).slice(0,limit);
     status.textContent=origin+' · 获取 '+raw.length+' 条，筛选后 '+preview.length+' 条。请核对标题与目标网址。';
     list.innerHTML=preview.map((r,i)=>`<label class="r-row"><input type="checkbox" value="${i}"><span>${esc(r.title)}<small>${esc(r.url)}</small></span></label>`).join('');
     all.hidden=!preview.length;all.textContent='全选';add.disabled=true;add.textContent='加入我的信息流'
   }
   d.querySelector('.r-filters').oninput=filter;
   function show(packet){
     if(!d.open)return;
     preview=[];list.replaceChildren();add.disabled=true;all.hidden=true;
     try{
       raw=[];raw=clean(packet,host);origin=packet.host;filter()
     }catch(e){status.textContent=e.message}
   }
   const receive=e=>{if(e.source===window&&e.origin===location.origin&&e.data?.type==='gc-visible-links')show(e.data.data)};
   window.addEventListener('message',receive);
   const close=()=>d.close();
   window.addEventListener('pagehide',close);
   d.addEventListener('close',()=>{
     window.removeEventListener('message',receive);window.removeEventListener('pagehide',close);
     preview=[];raw=[];d.remove()
   });
   $('#r-close').onclick=close;
   if($('#r-fetch'))$('#r-fetch').onclick=async()=>{
     try{
       const packet=await window.gcReadSource();
       if(!packet){show(null);status.textContent='请在独立来源窗口打开一个 HTTPS 标签。';return}
       show(packet)
     }catch{show(null);status.textContent='来源窗口不可用，请检查是否已关闭。'}
   };
   const selected=()=>[...list.querySelectorAll('input:checked')].map(x=>preview[+x.value]);
   list.onchange=()=>{const n=selected().length;add.disabled=!n;add.textContent='加入我的信息流 · '+n;all.textContent=n===preview.length?'全不选':'全选'};
   all.onclick=()=>{const value=selected().length!==preview.length;list.querySelectorAll('input').forEach(x=>x.checked=value);list.onchange()};
   add.onclick=()=>{
     const rows=selected();if(!rows.length)return;
     if($('#h-sites')&&dialog.open){status.textContent='请先保存访问方式，再从「我的信息流」进入浏览器授权。';return}
     if(dialog.open)dialog.close();
     close();Hub.acceptPage(site||host,name,rows,kind)
   }
 }
 function choose(){
   modal('浏览器授权',`<div class="hub">${Object.keys(domains).filter(s=>state.boards[s]).map(s=>`<div class="sc-source"><div><b>${esc(state.boards[s].name)}</b><p>${domains[s]}</p></div><button class="btn" data-reader="${s}">按次授权</button></div>`).join('')}<button class="btn" data-work="new">其他网站</button></div>`)
 }
 document.addEventListener('click',e=>{
   const b=e.target.closest('[data-reader]');
   if(!b)return;
   if(b.dataset.reader==='choose')choose();else open(b.dataset.reader)
 });
 return {provider,domains,tokens,hostOf,open,clean}
})();
