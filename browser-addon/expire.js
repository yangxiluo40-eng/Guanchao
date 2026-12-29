chrome.alarms.onAlarm.addListener(async a=>{
 if(a.name==='expire'){
   const {packet}=await chrome.storage.session.get('packet');
   if(packet&&packet.until<=Date.now())await chrome.storage.session.remove('packet')
 }
});
