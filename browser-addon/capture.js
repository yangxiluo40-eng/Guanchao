// Limited to ordinary, visible link captions. Never read forms, cookies or storage.
function captureLinks(){
 const rows=[],seen=new Set();
 if(location.protocol!=='https:'||location.port||location.username||location.password)return null;
 for(const a of Array.from(document.links).slice(0,4000)){
   if(rows.length>=150)break;
   if(!a.matches('a[href]')||a.closest('form,nav,header,footer,[hidden],[aria-hidden=true],[contenteditable]')||!a.getClientRects().length)continue;
   if(getComputedStyle(a).visibility!=='visible'||(a.checkVisibility&&!a.checkVisibility({opacityProperty:true,visibilityProperty:true})))continue;
   let link;
   try{link=new URL(a.href)}catch{continue}
   if(link.protocol!=='https:'||link.port||link.username||link.password||a.getAttribute('href').startsWith('#'))continue;
   if(/(?:[a-z0-9_-]{40}|\/logout|\/login|password|session|token|secret|oauth|api[_-]?key)/i.test(link.pathname))continue;
   const title=(a.innerText||'').replace(/\s+/g,' ').trim().slice(0,220);
   if(title.length<3)continue;
   link.hash='';
   const id=link.hostname==='news.ycombinator.com'&&link.searchParams.get('id');
   link.search=id&&/^\d+$/.test(id)?'?id='+id:'';
   if(seen.has(link.href)||link.href.length>800)continue;
   seen.add(link.href);
   rows.push({title,url:link.href})
 }
 return {host:location.hostname,rows}
}
