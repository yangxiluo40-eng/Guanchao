'use strict';
const Hub=(()=>{
 const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('gc33.'+k))??d}catch{return d}};
 const save=(k,v)=>localStorage.setItem('gc33.'+k,JSON.stringify(v));
 const modes={anonymous:'匿名访问',account:'账号授权访问',mixed:'混合访问'};
 const labels={stars:'星标',watch:'订阅',member:'参与项目',public:'授权 · 公开项目'};
 const kinds={recipe:'工坊规则',source:'公开来源',parser:'JSON 解析',identity:'授权预设',ranking:'兴趣排序',ai:'AI 指令',theme:'主题配色',notify:'桌面提醒'};
 const btn=(k,t,id='',c='')=>`<button type="button" class="btn ${c}" data-hub="${k}" data-ref="${esc(id)}">${esc(t)}</button>`;
 const checked=x=>x?'checked':'';
 const note=s=>`<p class="h-note">${esc(s)}</p>`;
 const options=(obj,sel)=>Object.entries(obj).map(([k,v])=>`<option value="${esc(k)}" ${sel===k?'selected':''}>${esc(v)}</option>`).join('');
 let info,privateRows=[],extras={},tab='all',pending=[],notice='',lastSeen,fetching=false,epoch=0;
 let installed=load('installed',[]),feeds=load('feeds',[]),interest=load('interest',{terms:[],public:50,private:60,extra:40});
 const on=t=>installed.filter(p=>p.on&&p.m.type===t).map(p=>p.m);
 const prompts=()=>on('ai').map(m=>['ext-'+m.id,m.name,'社区指令 · 发送前核对内容',m.config.instruction]);
 function shell(title,html){modal(title,`<div class="hub">${html}<p id="h-error" role="alert"></p></div>`)}
 function accessPanel(preset){
   const cfg=info.config;
   const keys=Object.keys(state.boards).sort((a,b)=>Number(!!info.providers[b])-Number(!!info.providers[a]));
   shell('身份与访问',`<label>默认访问模式<select class="field" id="h-default">${options(modes,cfg.default)}</select></label>
   ${note('匿名只采公共内容。混合模式匿名采公共榜，手动读取账号内容。账号模式仅按授权读取，未适配的平台会暂停。公开榜单的刷新频率仍由采集设置控制。')}
   <div class="buttons">${btn('accounts','管理凭证')}</div><div id="h-sites">${keys.map(s=>{
     const v={...(cfg.sites[s]||{mode:'inherit',public:true,private:[],fallback:false})},p=info.providers[s];
     if(preset?.provider===s){v.mode=preset.mode||'mixed';v.private=[preset.channel]}
     const record=info.bindings[s];
     return `<section class="h-card" data-site="${esc(s)}"><div class="h-split"><b>${logo(s)} ${esc(state.boards[s].name)}</b><select class="field" name="mode">${options({inherit:'沿用默认',...modes},v.mode)}</select></div>
       <label><input type="checkbox" name="public" ${checked(v.public)}> 公共内容</label>
       ${p?Object.entries(p).filter(([k])=>k!=='public').map(([k,n])=>`<label><input name="channel" type="checkbox" value="${k}" ${checked(v.private.includes(k))}> ${esc(n)}</label>`).join(''):''}
       <small class="h-status"></small>
       ${p?`<label><input name="fallback" type="checkbox" ${checked(v.fallback)}> 缺少凭证或授权失效时，允许公共内容转为匿名</label>
       <p>${record?esc(({ok:'已读取',pending:'已绑定，待读取',missing:'需重新绑定',expired:'授权失效',error:'请检查权限'})[record.status]):'尚未绑定'} · ${esc(record?.expires||'有效期由平台管理')}</p>`:''}
     </section>`
   }).join('')}</div>
   <div class="h-sticky">${btn('accounts','管理凭证')}${btn('saveAccess','保存访问设置','','primary')}</div>`);
   describe()
 }
 function describe(){
   document.querySelectorAll('#h-sites [data-site]').forEach(e=>{
     const mode=e.querySelector('select').value,cur=mode==='inherit'?$('#h-default').value:mode;
     const p=info.providers[e.dataset.site];
     e.querySelectorAll('[name=channel]').forEach(box=>box.disabled=cur==='anonymous');
     e.querySelectorAll('[name=fallback]').forEach(box=>box.disabled=cur!=='account');
     e.querySelector('.h-status').textContent=modes[cur]+' · '+(!p?(cur==='account'?'尚无授权接口，暂停采集':'仅支持公开来源'):cur==='anonymous'?'不会发送令牌':cur==='mixed'?'公共榜与私人条目分开读取':'仅在信息流手动读取，公共项目取自 '+p.public)
   })
 }
 function accounts(){
   shell('账号凭证','<button type="button" class="btn" data-studio="authGuide">如何申请和绑定令牌？</button>'+note('仅接受平台令牌。不读取浏览器 Cookie，不要输入密码。建议短期、只读、最小范围。绑定本身不联网。移除仅解除本地绑定，平台端撤销请前往各自的令牌设置。')+
   note(info.windows?'保存在 Windows 凭据管理器。':'手填令牌仅留在服务进程内存。Docker 也可使用只读挂载。')+
   Object.keys(info.providers).map(s=>`<section class="h-card"><div class="h-split"><b>${esc(state.boards[s].name)}</b><a target="_blank" rel="noreferrer" href="${s==='github'?'https://github.com/settings/personal-access-tokens':'https://gitlab.com/-/user_settings/personal_access_tokens'}">平台令牌设置 ↗</a></div>
   ${note(s==='github'?'只发送给 api.github.com。选择所需的只读星标或关注权限。':'只发送给 gitlab.com。建议使用 read_api。')}
   <input type="password" id="token-${s}" class="field" autocomplete="new-password" placeholder="输入新令牌" maxlength="1024">
   <div class="buttons">${btn('bind',info.bindings[s]?'替换绑定':'绑定令牌',s)}${state.edition==='docker'?btn('mount','使用挂载',s):''}${info.bindings[s]?btn('remove','解除绑定',s):''}</div></section>`).join('')+btn('access','返回访问设置'))
 }
 function score(t){
   let n=interest[t.group]||0;
   const text=(t.title+' '+(t.desc||'')).toLowerCase();
   n+=interest.terms.filter(w=>text.includes(w.toLowerCase())).length*25;
   if(t.group==='public')for(const m of on('ranking'))if(m.config.terms.some(w=>text.includes(w.toLowerCase())))n+=m.config.weight;
   return n-(t.rank||1)/100
 }
 function publicRows(){
   return state.enabled.filter(s=>!custom(s)).flatMap(s=>state.boards[s].rows.map(t=>({...t,source:s,group:'public',origin:state.boards[s].name+' · '+(state.boards[s].access==='fallback'?'匿名回退':'公共')})))
 }
 function draw(){
   const rows=[...publicRows(),...privateRows,...Object.values(extras).flat()].filter(t=>!match(t,prefs.blocked)&&(!q||(t.title+' '+t.origin+' '+(t.desc||'')).toLowerCase().includes(q))&&(tab==='all'||t.group===tab));
   rows.sort((a,b)=>score(b)-score(a));
   $('.date').textContent='观潮 3.4.2 Beta · 仅本机';
   $('.meta').textContent=rows.length+' 条内容 · 授权结果不进入公共榜、AI 或扩展';
   $('#switcher').innerHTML='';
   $('#extra').innerHTML=`<div class="h-tools"><button class="btn" data-work="list">采集工坊</button>${btn('access','身份与访问')}${btn('taste','兴趣与权重')}${btn('extensions','扩展中心')}${btn('health','采集诊断')}</div>`;
   $('.tabs').hidden=false;
   $('.tabs').innerHTML=Object.entries({all:'综合',public:'公开兴趣',private:'账号内容',extra:'扩展来源'}).map(([k,n])=>btn('tab',n,k,tab===k?'active':'')).join('');
   $('.actions').innerHTML=btn('clear','清空本次')+btn('read',fetching?'正在读取…':'读取账号内容','','primary');
   $('#content').className='';
   $('#content').innerHTML=(notice?`<p class="h-msg" role="status">${esc(notice)}</p>`:'')+(rows.length?`<article class="list">${rows.map(t=>`<div class="line"><div class="lit"><a class="title" href="${esc(t.url)}" target="_blank" rel="noreferrer">${esc(t.title)}</a><div class="subline">${esc(t.origin)} · 本地得分 ${Math.round(score(t))}</div></div></div>`).join('')}</article>`:`<article class="empty"><h2>这里还没有内容</h2><p>可添加兴趣关键词，或在身份与访问中选择账号和栏目，再手动读取。</p>${btn('access','设置访问方式')}</article>`);
   $('footer').textContent='兴趣词每命中一个加 25 分。来源权重与扩展加分叠加，同分优先原榜靠前的条目。授权内容仅保留在当前页面内存中。'
 }
 function taste(){
   shell('兴趣与权重',`<label>兴趣关键词，用逗号分隔<input class="field" id="h-terms" maxlength="400" value="${esc(interest.terms.join('，'))}" placeholder="计算机视觉，Python，图像分割"></label>
   ${Object.entries({public:'公开榜单',private:'账号内容',extra:'扩展来源'}).map(([k,n])=>`<label>${n} · 基础分<input class="field" id="h-${k}" type="number" min="0" max="100" value="${interest[k]}"></label>`).join('')}
   ${note('范围 0–100。兴趣和权重只影响本页，不改变公共榜。')+btn('saveTaste','保存','','primary')}`)
 }
 async function read(){
   if(fetching)return;
   const start=epoch;
   info=await api('access/info',{});
   const cfg=info.config;
   const selected=Object.keys(info.providers).filter(s=>{
     const r=cfg.sites[s]||{mode:'inherit',public:true,private:[]},m=r.mode==='inherit'?cfg.default:r.mode;
     return m!=='anonymous'&&(r.private.length||(m==='account'&&r.public))
   });
   if(page!=='mine'||start!==epoch)return;
   if(!selected.length){accessPanel();return}
   if(!confirm('本次将使用已绑定的令牌，只读访问以下账号栏目。结果仅留在本标签页。\n'+selected.map(s=>{
     const r=cfg.sites[s]||{mode:'inherit',public:true,private:[]};
     return state.boards[s].name+' · '+[...((r.mode==='inherit'?cfg.default:r.mode)==='account'&&r.public?[info.providers[s].public]:[]),...r.private.map(k=>labels[k])].join('、')
   }).join('\n')))return;
   fetching=true;privateRows=[];notice='读取中…';draw();
   const messages=[];
   try{
     for(const provider of selected){
       if(start!==epoch)break;
       try{
         const data=await api('access/read',{provider,revision:cfg.revision,confirmed:true});
         if(start!==epoch)break;
         privateRows.push(...data.rows.map(t=>({...t,group:'private',origin:state.boards[provider].name+' · 账号 · '+labels[t.channel]})));
         messages.push(state.boards[provider].name+' '+data.rows.length+' 条',...data.errors)
       }catch(e){messages.push(state.boards[provider].name+' · '+e.message)}
     }
     if(start===epoch){notice=messages.join('　');tab='private'}
   }finally{fetching=false;if(page==='mine')draw()}
 }
 function health(){
   shell('采集诊断',note('下方显示最近一次公共采集。点击自检会请求已启用的公共来源，不调用 AI 或账号接口。')+
     state.enabled.map(s=>{
       const b=state.boards[s],e=b.error||'';
       return `<div class="h-card"><b>${esc(b.name)}</b> · ${esc(b.paused?'身份设置已暂停':state.active.includes(s)?'采集中':e||(b.stamp?b.rows.length+' 条 · '+when(b.stamp,true):'等待采集'))}
       ${note(/401/.test(e)?'未通过身份验证。请查看平台授权支持情况。':/403/.test(e)?'平台拒绝访问。请查看原站或更换允许访问的数据源。':/429/.test(e)?'请求过于频繁，请调长采集间隔。':e?'可查看原站，检查网络和响应格式。':b.access==='fallback'?'本次仅允许匿名读取公共数据。':'')}</div>`
     }).join('')+btn('diagnose','一键自检','','primary')+btn('health','查看最新状态'))
 }
 function extensionPanel(){
   shell('扩展中心',`<div class="h-split"><b>我的扩展 · ${installed.length}</b>${btn('gallery','内置目录')}</div>
   ${installed.map(({m,on},i)=>`<section class="h-card"><b>${esc(m.name)}</b> · ${kinds[m.type]} · ${esc(m.version)}
   ${note(m.permissions.join(' · '))}
   <div class="buttons">${btn('toggle',on?'停用':'启用',i)}${on&&['recipe','parser','source','identity'].includes(m.type)?btn('run',m.type==='recipe'?'在工坊打开':m.type==='identity'?'预填设置':'读取来源',i,'primary'):''}${btn('details','清单',i)}${btn('uninstall','卸载',i)}</div></section>`).join('')}
   <h3>本地安装与开发</h3><input type="file" id="h-file" accept=".json,.zip">
   <details><summary>开发者模式 · 粘贴清单</summary><textarea id="h-json" rows="7" class="field" placeholder="plugin.json"></textarea>${btn('validate','校验并预览')}</details>
   <h3>GitHub 与订阅目录</h3><input class="field" id="h-url" placeholder="公开 HTTPS 清单或 GitHub blob 文件链接">
   <div class="buttons">${btn('remote','读取清单')}${btn('subscribe','保存为订阅')}</div>
   ${feeds.map((f,i)=>`<div class="h-card">${esc(f)}<div class="buttons">${btn('reload','检查更新',i)}${btn('forget','取消订阅',i)}</div></div>`).join('')}
   ${note('订阅仅在手动检查时直连公开地址。更新前重新确认权限。插件只执行固定规则，无脚本、账号密钥或私人数据访问权限。')}`)
 }
 const tips={recipe:'只预填字段规则。需手动检测、预览并保存。停用扩展不会删除独立保存的规则。',source:'仅在点击读取时直连清单中的网址。',parser:'读取公开 JSON，按给定字段提取标题和链接。',identity:'只能预填栏目，不能读取凭证或发出请求。',ai:'加入插件管理，需再次选择启用。请核对指令及外发内容。已保存的定时任务有独立授权，停用前请先停止相关任务。',ranking:'只对公开信息流调整得分。',theme:'更改界面强调色。',notify:'在页面打开时提醒新匹配的公共标题，通知可能出现在锁屏。'};
 function previewList(ms,readOnly=false){
   pending=ms;
   shell('检查插件与权限',ms.map((m,i)=>`<section class="h-card"><b>${esc(m.name)}</b> · ${esc(m.id)} · v${esc(m.version)}
     ${note(kinds[m.type]+' · '+tips[m.type])}<strong>${esc(m.permissions.join(' · '))}</strong><pre>${esc(JSON.stringify(m.config,null,2))}</pre>
     ${readOnly?'':btn('install',installed.some(p=>p.m.id===m.id)?'替换并停用旧版':'安装，保持停用',i,'primary')}</section>`).join('')+btn('extensions','返回'))
 }
 function applyTheme(){
   const c=on('theme').slice(-1)[0]?.config.accent;
   if(c)document.documentElement.style.setProperty('--accent',c);
   else document.documentElement.style.removeProperty('--accent')
 }
 function observe(){
   if(info&&state.accessRevision!==info.config.revision){epoch++;privateRows=[];info=null;notice='访问配置已变化，请重新读取。'}
   const rows=publicRows().filter(t=>!match(t,prefs.blocked));
   for(const m of on('notify')){
     try{
       const hit=rows.find(t=>lastSeen&&!lastSeen.has(t.url)&&m.config.terms.some(k=>t.title.toLowerCase().includes(k.toLowerCase())));
       if(hit&&Notification.permission==='granted')new Notification('观潮 · '+m.name,{body:hit.title,tag:m.id})
     }catch{}
   }
   lastSeen=new Set(rows.map(t=>t.url))
 }
 async function remote(url,subscribe){
   if(!confirm('将直连公开清单地址，不携带令牌。请勿使用私人链接。\n'+url))return;
   const data=await api('ext/catalog',{url,confirmed:true});
   if(subscribe){feeds=[...new Set([...feeds,url])];save('feeds',feeds)}
   previewList(data)
 }
 function clear(){epoch++;privateRows=[];extras={};notice=''}
 async function guard(m){
   if(m.type==='ai'){
     const ctx=await api('studio');
     if(ctx.jobs.some(j=>j.spec.plugin==='ext-'+m.id))throw Error('请先停止该插件关联的定时任务')
     const conf=loadStudio();
     if(conf){conf.enabled=conf.enabled.filter(k=>k!=='ext-'+m.id);localStorage.setItem('gc3-studio',JSON.stringify(conf));Studio.disableExt('ext-'+m.id)}
   }
 }
 function loadStudio(){return JSON.parse(localStorage.getItem('gc3-studio')||'null')}
 async function act(a,id){
   const p=installed[Number(id)];
   switch(a){
     case 'tab':tab=id;draw();return;
     case 'read':await read();return;
     case 'clear':clear();draw();return;
     case 'access':info=await api('access/info',{});accessPanel();return;
     case 'accounts':if(!confirm('未保存的访问设置将丢失，继续管理凭证？'))return;accounts();return;
     case 'bind':case 'mount':case 'remove':{
       const input=$('#token-'+id);
       if(!confirm(a==='remove'?'解除本机绑定？请另行撤销平台令牌或删除挂载文件。':'只为 '+id+' 绑定令牌？不会授予插件读取权限。'))return;
       const token=input.value;input.value='';
       info=await api('access/'+(a==='remove'?'remove':'bind'),{provider:id,mount:a==='mount',token,confirmed:true});
       clear();accounts();await update();if(page==='mine')draw();toast('绑定设置已更新');return
     }
     case 'saveAccess':{
       const sites={};
       document.querySelectorAll('#h-sites [data-site]').forEach(el=>{
         sites[el.dataset.site]={mode:el.querySelector('select').value,public:el.querySelector('[name=public]').checked,private:[...el.querySelectorAll('[name=channel]:checked')].map(x=>x.value),fallback:!!el.querySelector('[name=fallback]')?.checked}
       });
       if(!confirm('保存后会调整后台公共采集。账号内容仍需手动读取。'))return;
       info=await api('access/save',{default:$('#h-default').value,sites,revision:info.config.revision,confirmed:true});
       clear();dialog.close();await update();render();toast('已保存访问设置');return
     }
     case 'health':await update();health();return;
     case 'diagnose':await refresh('all');await update();health();return;
     case 'taste':taste();return;
     case 'saveTaste':{
       const next={terms:words($('#h-terms').value)};
       for(const k of ['public','private','extra']){
         const n=$('#h-'+k).valueAsNumber;if(!(n>=0&&n<=100))throw Error('请填写 0 到 100 的数字');next[k]=n
       }
       save('interest',next);interest=next;dialog.close();draw();return
     }
     case 'extensions':extensionPanel();return;
     case 'gallery':previewList(await (await fetch('/catalog.json')).json());return;
     case 'details':previewList([p.m],true);return;
     case 'validate':previewList([await api('ext/check',{manifest:JSON.parse($('#h-json').value)})]);return;
     case 'remote':case 'subscribe':await remote($('#h-url').value.trim(),a==='subscribe');return;
     case 'reload':await remote(feeds[+id],false);return;
     case 'forget':feeds.splice(+id,1);save('feeds',feeds);extensionPanel();return;
     case 'install':{
       const m=await api('ext/check',{manifest:pending[+id]});
       const old=installed.find(x=>x.m.id===m.id);
       if(old){
         if(!confirm('替换 '+old.m.name+' '+old.m.version+' 为 '+m.version+'？请核对来源与权限。'))return;
         await guard(old.m)
       }
       if(!old&&installed.length>=50)throw Error('最多安装 50 个扩展，请先移除不再使用的扩展。');
       installed=installed.filter(x=>x.m.id!==m.id);installed.push({m,on:false});delete extras[m.id];break
     }
     case 'toggle':
       if(!p.on){
         const m=await api('ext/check',{manifest:p.m});
         if(!confirm('允许 '+m.name+' 使用以下权限？\n'+m.permissions.join('\n')+'\n'+tips[m.type]))return;
         if(m.type==='notify'&&(!window.Notification||await Notification.requestPermission()!=='granted'))throw Error('浏览器未允许桌面通知')
       }else{await guard(p.m);delete extras[p.m.id]}
       p.on=!p.on;break;
     case 'uninstall':if(!confirm('确认卸载 '+p.m.name+'？'))return;await guard(p.m);delete extras[p.m.id];installed.splice(+id,1);break;
     case 'run':{
       if(!p.on)return;
       const m=p.m;
       if(m.type==='recipe')return Workshop.importRule(m.config);
       if(m.type==='identity'){info=await api('access/info',{});accessPanel(m.config);return}
       if(!confirm('匿名直连此公开网址？\n'+m.config.url))return;
       const start=epoch;
       const data=await api('ext/read',{manifest:m,confirmed:true});
       if(start!==epoch||!installed.includes(p)||!p.on)return;
       extras[m.id]=data.map(t=>({...t,group:'extra',origin:m.name+' · 匿名扩展'}));
       dialog.close();tab='extra';navigate('mine');return
     }
     default:return
   }
   save('installed',installed);applyTheme();extensionPanel();if(page==='mine')draw()
 }
 function report(e){const node=$('#h-error');if(node&&dialog.open){node.textContent=e.message;node.scrollIntoView({block:'nearest'})}else toast(e.message)}
 document.addEventListener('click',async e=>{
   const button=e.target.closest?.('[data-hub]');if(!button||!state)return;
   button.disabled=true;
   try{await act(button.dataset.hub,button.dataset.ref)}catch(err){report(err)}finally{button.disabled=false}
 });
 document.addEventListener('change',async e=>{
   if(e.target.id==='h-default'||e.target.closest?.('#h-sites'))describe();
   if(e.target.id!=='h-file')return;
   try{
     const f=e.target.files[0];if(!f)return;
     if(f.size>65536)throw Error('文件上限为 64 KiB');
     const bytes=new Uint8Array(await f.arrayBuffer());let raw='';for(const b of bytes)raw+=String.fromCharCode(b);
     previewList(await api('ext/validate',{file:btoa(raw)}))
   }catch(err){report(err)}
 });
 document.addEventListener('close',e=>{if(e.target===dialog)document.querySelectorAll('[id^=token-]').forEach(x=>x.value='')},true);
 window.addEventListener('pagehide',()=>{clear();if(page==='mine')draw()});
 window.addEventListener('storage',e=>{if(e.key==='gc33.installed'){installed=load('installed',[]);extras={};applyTheme();if(page==='mine')draw()}});
 applyTheme();
 return {draw,observe,prompts,clear,configure:async(provider,mode)=>{info=await api('access/info',{});accessPanel({provider,mode,channel:'stars'})}}
})();
