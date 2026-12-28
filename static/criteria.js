'use strict';
// Filters only read cached candidates. Nothing entered here goes to a server.
const defaults={
 home:{hours:24,sites:1,bonus:45,order:'score',terms:'',weights:{}},
 rise:{hours:24,delta:1,top:0,order:'delta',terms:''},
 github:{min:1000,max:0,days:90,license:true,desc:true,order:'stars',language:'',terms:'',gain:1,fastOrder:'gain',strict:false},
 board:{top:0,heat:0,terms:'',order:'rank'}
};
const presets={
 home:[['多站热议',{sites:2,order:'sites',bonus:75}],['最近 6 小时',{hours:6,sites:1}],['平台等权',{equal:true}]],
 rise:[['快速上升',{delta:5,top:0}],['冲进前十',{delta:1,top:10,order:'rank'}]],
 github:[['成熟项目',{min:10000,days:90,license:true}],['新近活跃',{min:0,max:1000,days:30,order:'recent',license:false}],['关注增速',{gain:100,fastOrder:'rate',min:0,days:0,license:false}]],
 board:[['只看前十',{top:10}],['前二十条',{top:20}]]
};
const ruleKey=s=>s==='home'||s==='rise'||s==='github'?s:'board';
const defaultWeight=s=>custom(s)?55:['un','it','cv'].includes(s)?64:100;
function criteria(s){
 const inherited=ruleKey(s)==='board'&&s!=='board'?prefs.criteria?.board:null;
 return {...defaults[ruleKey(s)],...(prefs.criteria?.[s]||inherited)}
}
function forCurrent(){return page==='boards'?(platform==='all'?'board':platform):page}
function termsMatch(t,txt){
 const wanted=words(txt.toLowerCase());
 const hay=[t.title,t.desc,t.language].join(' ').toLowerCase();
 return !wanted.length||wanted.some(w=>hay.includes(w))
}
function recent(t,hours){return t.sample||Date.now()/1000-t.stamp<=hours*3600}
function useHome(rows,c){
 return rows.filter(t=>recent(t,c.hours)&&(c.weights[t.s]??defaultWeight(t.s))>0&&termsMatch(t,c.terms))
}
function useRise(rows,c){
 return rows.filter(t=>!custom(t.s)&&!['it','cv','un'].includes(t.s)&&recent(t,c.hours)&&
  Number.isFinite(t.delta)&&t.delta>=c.delta&&(!c.top||t.rank<=c.top)&&termsMatch(t,c.terms))
  .sort((a,b)=>c.order==='rank'?a.rank-b.rank||b.delta-a.delta:b.delta-a.delta||a.rank-b.rank)
}
function numericHeat(t){
 const raw=String(t.heat??'').replace(/[,\s]/g,'');
 const m=raw.match(/^(\d+(?:\.\d+)?)(万|亿|[kKmM])?/);
 return m?Number(m[1])*({'万':1e4,'亿':1e8,k:1e3,m:1e6}[m[2]?.toLowerCase()]||1):0
}
function useBoard(rows,c){
 const out=rows.filter(t=>(!c.top||t.rank<=c.top)&&numericHeat(t)>=c.heat&&termsMatch(t,c.terms));
 return c.order==='heat'?out.sort((a,b)=>numericHeat(b)-numericHeat(a)||a.rank-b.rank):out
}
function rate(t){
 const old=(t.stars||0)-growth(t);
 return old>0?growth(t)/old*100:null
}
function useGithub(rows,c,mode){
 if(mode==='trend')return rows;
 const langs=words(c.language.toLowerCase());
 const cutoff=new Date(Date.now()-c.days*86400000).toISOString().slice(0,10);
 const out=rows.filter(t=>{
  if(!termsMatch(t,c.terms)||langs.length&&!langs.includes((t.language||'').toLowerCase()))return false;
  if(mode==='fast')return growth(t)>=c.gain&&(c.fastOrder!=='rate'||rate(t)!==null);
  if((t.stars||0)<c.min||c.max&&(!t.stars||t.stars>c.max)||c.desc&&!t.desc)return false;
  if(t.pool||c.strict){
   if(c.license&&!t.license)return false;
   if(c.days&&(!t.pushed||t.pushed<cutoff))return false;
  }
  return true
 });
 return out.sort((a,b)=>{
  if(mode==='fast')return c.fastOrder==='rate'?rate(b)-rate(a)||growth(b)-growth(a):growth(b)-growth(a);
  if(c.order==='recent')return (b.pushed||'').localeCompare(a.pushed||'')||(b.stars||0)-(a.stars||0);
  if(c.order==='small')return (a.stars||0)-(b.stars||0);
  return (b.stars||0)-(a.stars||0)
 })
}
function scopeName(s){
 return ({home:'全网总榜',rise:'升温榜',github:'GitHub',board:'分榜通用'})[s]||state.boards[s]?.name||'分榜'
}
function isCustom(s){return JSON.stringify(criteria(s))!==JSON.stringify(defaults[ruleKey(s)])}
let editing=null;
function editCriteria(s=forCurrent(),draft=criteria(s)){
 const kind=ruleKey(s);
 editing=s;
 const num=(k,label,min,max,n=draft[k])=>`<label class="opt">${esc(label)}<input class="field" type="number" name="${k}" min="${min}" max="${max}" step="1" value="${esc(n)}" required></label>`;
 const txt=(k,label,hint)=>`<label class="opt wide">${label}<input class="field" name="${k}" maxlength="200" value="${esc(draft[k])}" placeholder="${hint}" autocomplete="off"></label>`;
 const toggle=(k,label)=>`<label class="check"><input type="checkbox" name="${k}" ${draft[k]?'checked':''}>${label}</label>`;
 const select=(k,label,options)=>`<label class="opt">${label}<select name="${k}">${Object.entries(options).map(([a,b])=>`<option value="${a}" ${String(draft[k])===a?'selected':''}>${b}</option>`).join('')}</select></label>`;
 const hours=()=>select('hours','采集时间范围',{1:'最近 1 小时',6:'最近 6 小时',12:'最近 12 小时',24:'最近 24 小时',48:'最近 2 天',168:'最近 7 天'});
 let fields='';
 if(kind==='home'){
  fields=hours()+num('sites','最少上榜平台数',1,24)+num('bonus','其他平台加分比例（%）',0,100)+select('order','优先排序',{score:'综合分高',sites:'上榜平台多'});
  fields+=`<details class="wide weightbox"><summary>平台权重 · 0 至 300%</summary><p>100 为原始权重，0 仅从总榜排除，继续采集该站。</p><div class="options">${state.enabled.map(id=>num('w_'+id,state.boards[id].name,0,300,draft.weights[id]??defaultWeight(id))).join('')}</div></details>`;
 }else if(kind==='rise'){
  fields=hours()+num('delta','至少上升名次',1,50)+num('top','当前前几名（0 不限）',0,50)+select('order','优先排序',{delta:'升幅大',rank:'名次靠前'})
 }else if(kind==='github'){
  fields=txt('language','编程语言 · 精选与飙升共用','如 Python，C++，TypeScript')+
   '<h3 class="wide">精选项目</h3>'+num('min','最低累计星标',0,100000000)+num('max','最高累计星标（0 不限）',0,100000000)+
   num('days','近几天有推送（0 不限）',0,3650)+select('order','优先排序',{stars:'星标从多到少',small:'星标从少到多',recent:'最近推送'})+
   toggle('license','须有明确许可证')+toggle('desc','须有项目简介')+toggle('strict','严格检查趋势候选')+
   '<small class="wide">仓库搜索不可用时，精选改用趋势榜。趋势榜缺少许可证和推送日期，默认跳过这两项。勾选严格检查后，缺少所需信息的候选将被排除。</small>'+
   '<h3 class="wide">今日飙升</h3>'+num('gain','今日至少新增星标',1,100000000)+select('fastOrder','优先排序',{gain:'新增星标数',rate:'相对增幅'})+
   '<small class="wide">相对增幅 ≈ 今日新增 ÷（累计 − 今日新增）。缺少有效基数时不参加增幅排名。原榜不受筛选标准影响。</small>'
 }else{
  const allowHeat=s==='board'||state.boards[s].unit;
  fields=num('top','仅取前几名（0 不限）',0,50);
  if(allowHeat)fields+=num('heat','最低'+(state.boards[s]?.unit||'热度')+'（0 不限）',0,1000000000000)+select('order','排序方式',{rank:'原始顺序',heat:'热度从高到低'});
  fields+='<small class="wide">'+(s==='board'?'作为未单独设置的分榜默认值。GitHub 用独立标准。无热度数据的站点忽略热度条件。':'仅影响本平台分榜与分榜卡片。恢复默认后将沿用通用标准。')+'</small>'
 }
 const chips=presets[kind].map(([name],i)=>`<button type="button" data-preset="${i}">${name}</button>`).join('');
 modal('筛选标准 · '+scopeName(s),`<form id="criteriaForm" autocomplete="off">
 <div class="criteriaIntro"><span>快捷选择</span>${chips}</div>
 <div class="options">${fields}${txt('terms','包含任一关键词','用逗号分隔，留空表示不限')}</div>
 <p class="scopehint">仅保存在这个浏览器中。以下预估基于已采集内容和屏蔽词，不含搜索框及分类筛选。</p>
 <div class="rulebottom"><div id="estimate" aria-live="polite"></div><div class="buttons">
 <button class="btn" type="button" data-preset="reset">恢复默认</button><button class="btn" type="button" data-do="close">取消</button>
 <button class="btn primary" type="submit">保存并应用</button></div></div></form>`);
 previewDraft(draft)
}
function readCriteria(form){
 const c=criteria(editing);
 for(const [k,initial] of Object.entries(c)){
  const field=form.elements.namedItem(k);
  if(k==='weights'){
   c.weights={};
   for(const f of form.querySelectorAll('[name^="w_"]')){
    const id=f.name.slice(2);
    if(+f.value!==defaultWeight(id))c.weights[id]=+f.value;
   }
  }else if(field)c[k]=typeof initial==='boolean'?field.checked:typeof initial==='number'?Number(field.value):field.value.trim()
 }
 return c
}
function problem(c){
 if(c.max&&c.min>c.max)return '最低累计星标不能大于最高值。';
 if(c.weights&&state.enabled.every(s=>c.weights[s]===0))return '请至少保留一个权重大于零的平台。';
 return ''
}
function effectiveBoard(s,c=prefs.criteria?.[s]||criteria('board')){
 return state.boards[s].unit?c:{...c,heat:0,order:'rank'}
}
function estimate(c){
 const s=editing;
 const demo=!state.enabled.some(id=>state.boards[id].stamp)&&!(state.enabled.includes('github')&&state.projects.length);
 const pool=id=>(demo?sample[id]||[]:state.boards[id].rows).map(t=>({...t,s:id,sample:demo,stamp:state.boards[id].stamp})).filter(t=>!match(t,prefs.blocked));
 const suffix=demo?'（样本）':'';
 if(s==='home')return combined(useHome(state.enabled.flatMap(pool),c),c).length+' 个话题'+suffix;
 if(s==='rise')return useRise(state.enabled.flatMap(pool),c).length+' 条升温消息';
 if(s==='github'){
  const trend=pool('github'),picks=state.projects.length?state.projects.filter(t=>!match(t,prefs.blocked)):trend;
  return '精选 '+useGithub(picks,c,'picks').length+' 个 · 飙升 '+useGithub(trend,c,'fast').length+' 个'+suffix
 }
 const ids=s==='board'?state.enabled.filter(id=>id!=='github'&&!prefs.criteria?.[id]):[s];
 return ids.reduce((n,id)=>n+useBoard(pool(id),effectiveBoard(id,c)).length,0)+' 条分榜消息'+suffix
}
function previewDraft(c){
 const box=$('#estimate');
 if(box)box.textContent=problem(c)||'预计符合 '+estimate(c)
}
function applyCriteria(s,c){
 if(problem(c))throw Error(problem(c));
 const all={...prefs.criteria};
 const base=ruleKey(s)==='board'&&s!=='board'?criteria('board'):defaults[ruleKey(s)];
 if(JSON.stringify(c)===JSON.stringify(base))delete all[s];else all[s]=c;
 const changed={...prefs,criteria:all};
 localStorage.setItem('gc3',JSON.stringify(changed));
 prefs=changed
}
function preset(id){
 const s=editing,kind=ruleKey(s),next=kind==='board'&&s!=='board'&&id==='reset'?criteria('board'):{...defaults[kind]};
 if(id!=='reset'){
  const patch=presets[kind][Number(id)][1];
  if(patch.equal)next.weights=Object.fromEntries(state.enabled.map(s=>[s,100]));
  else Object.assign(next,patch)
 }
 editCriteria(s,next)
}
document.addEventListener('input',e=>{
 if(e.target.form?.id!=='criteriaForm')return;
 const form=e.target.form;
 if(!form.checkValidity()){$('#estimate').textContent='请检查数值范围，所有数字均须为整数。';return}
 previewDraft(readCriteria(form))
});

