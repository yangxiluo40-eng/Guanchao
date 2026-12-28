(()=>{
 const key='guanchao.sun.avatar.v1';
 let revision=0;
 window.paintSun=()=>{
   let data='';
   try{data=localStorage.getItem(key)||''}catch{}
   const custom=/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(data);
   document.querySelectorAll('.sunFace').forEach(img=>{
     img.src=custom?data:'/sun.png';
     img.classList.toggle('portrait',custom)
   })
 };
 const note=s=>{const e=document.querySelector('#faceNote');if(e)e.textContent=s};
 document.addEventListener('click',e=>{
   if(e.target.closest('#facePick'))document.getElementById('faceInput').click();
   if(e.target.closest('#faceReset')){
     revision++;
     try{localStorage.removeItem(key);paintSun();note('已恢复默认小太阳')}catch{note('浏览器禁止本地存储')}
   }
 });
 document.addEventListener('change',async e=>{
   if(e.target.id!=='faceInput')return;
   const file=e.target.files[0];e.target.value='';
   if(!file)return;
   const id=++revision;
   if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>5242880)return note('请选择 5 MB 以内的 PNG、JPG 或 WebP');
   let image;
   try{
     image=await createImageBitmap(file);
     if(id!==revision)return;
     const canvas=document.createElement('canvas'),n=Math.min(image.width,image.height);
     canvas.width=canvas.height=192;
     canvas.getContext('2d').drawImage(image,(image.width-n)/2,(image.height-n)/2,n,n,0,0,192,192);
     localStorage.setItem(key,canvas.toDataURL('image/png'));
     paintSun();note('已更新，仅保存在当前浏览器')
   }catch{note('无法读取或保存图片，请换一张并检查浏览器存储')}
   finally{image?.close()}
 });
 window.addEventListener('storage',e=>{if(e.key===key)paintSun()});
 paintSun()
})();
