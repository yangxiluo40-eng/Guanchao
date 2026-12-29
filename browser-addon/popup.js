'use strict';
const msg=document.querySelector('#msg'),act=document.querySelector('#act'),list=document.querySelector('#list');
function next(label,fn){
 act.hidden=false;act.textContent=label;
 act.onclick=async()=>{act.disabled=true;try{await fn()}catch{msg.textContent='无法操作，请检查当前页面和授权，重新打开扩展。'}finally{act.disabled=false}}
}
async function clearPacket(){await chrome.storage.session.remove('packet');act.hidden=true;list.replaceChildren()}
document.querySelector('#clear').onclick=async()=>{await clearPacket();msg.textContent='暂存已清除。'};
async function main(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 const u=new URL(tab.url),target={tabId:tab.id};
 if(['http://127.0.0.1:8771','http://127.0.0.1:8768'].includes(u.origin)){
   const {packet}=await chrome.storage.session.get('packet');
   if(!packet||packet.until<Date.now()){await clearPacket();msg.textContent='暂无有效记录。请先在来源页面点击本扩展。';return}
   msg.textContent=packet.host+' · '+packet.rows.length+' 条。先在观潮打开「浏览器授权」预览窗口。';
   next('交给本机观潮预览',async()=>{
     const {packet:current}=await chrome.storage.session.get('packet');
     if(!current||current.until!==packet.until||current.until<Date.now()){msg.textContent='记录已过期，请重新选择。';return}
     const [result]=await chrome.scripting.executeScript({target,args:[current,u.origin],func:(data,origin)=>{
       if(location.origin!==origin||!document.querySelector('#gc-reader[open]'))return false;
       window.postMessage({type:'gc-visible-links',data},origin);return true
     }});
     if(result.result){await clearPacket();msg.textContent='已交给观潮预览，请在观潮核对后确认。'}
     else msg.textContent='请打开观潮的「浏览器授权」窗口再试。'
   });return
 }
 if(u.protocol!=='https:'){msg.textContent='请打开 HTTPS 来源页面。';return}
 msg.textContent=u.hostname+' · 仅提取可见链接和标题。请避开私信、账单等敏感页面。';
 next('授权本次读取',async()=>{
   const [{result}]=await chrome.scripting.executeScript({target,func:captureLinks});
   if(!result||result.host!==u.hostname||!result.rows.length){msg.textContent='没有识别到可用链接，请等列表加载或更换页面。';return}
   list.replaceChildren();
   result.rows.forEach(({title,url})=>{
     const label=document.createElement('label'),c=document.createElement('input'),small=document.createElement('small');
     c.type='checkbox';small.textContent=url;label.append(c,document.createTextNode(title),small);list.append(label)
   });
   msg.textContent='勾选要暂存的链接。暂存最长 5 分钟，随后在本机观潮页再次点击扩展。';
   next('暂存选中项',async()=>{
     const rows=result.rows.filter((r,i)=>list.children[i].firstChild.checked);
     if(!rows.length){msg.textContent='请先勾选链接。';return}
     const until=Date.now()+300000;
     await chrome.storage.session.set({packet:{host:result.host,rows,until}});
     await chrome.alarms.create('expire',{when:until});
     list.replaceChildren();act.hidden=true;msg.textContent='已暂存 '+rows.length+' 条。切回本机观潮的「浏览器授权」窗口，再点扩展。'
   })
 })
}
main().catch(()=>{msg.textContent='请在正常的 HTTPS 网页中使用。'});
