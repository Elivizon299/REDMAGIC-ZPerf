'use strict';
const start=document.getElementById('start'),delay=document.getElementById('delay'),compare=document.getElementById('compare'),copy=document.getElementById('copy'),report=document.getElementById('report'),status=document.getElementById('status');
let running=false,seq=0,previous=null,last=null;
function runDiagnostic(delayed){
 return new Promise((resolve,reject)=>{
  if(typeof ksu==='undefined'||typeof ksu.exec!=='function'){reject(new Error('WebUI KernelSU недоступен. Используйте «Действие».'));return;}
  const id='redmagic_zperf_custommode_boot';
  let detected=id;
  try{const info=JSON.parse(ksu.moduleInfo());detected=info.id||String(info.moduleDir||'').split('/').pop();}catch(_){}
  if(detected!==id){reject(new Error('Не удалось определить модуль; используйте «Действие».'));return;}
  const dir='/data/adb/modules/'+id,name='zperfDiag_'+Date.now()+'_'+(++seq);
  const timer=setTimeout(()=>{delete window[name];reject(new Error('Тайм-аут диагностики'));},80000);
  window[name]=(errno,stdout,stderr)=>{clearTimeout(timer);delete window[name];resolve({errno,stdout,stderr});};
  const command='cd '+dir+' && sha256sum -c integrity.sha256 >/dev/null && '+(delayed?'sleep 12 && ':'')+'timeout 45 sh '+dir+'/full-diagnostics.sh';
  try{ksu.exec(command,'{}',name);}catch(e){clearTimeout(timer);delete window[name];reject(e);}
 });
}
function stableValues(text){
 const result=new Map();
 for(const line of text.split(/\r?\n/)){
  const ix=line.indexOf('=');if(ix<1)continue;
  const k=line.slice(0,ix),v=line.slice(ix+1);
  if(!/^(?:cpu\.|gpu\.|cpuset\.|scheduler\.|storage\.|bus\.|mode\.|profile_binding\.|stored_profile\.\d+\.sha256$|sample\.mode_binding$)/.test(k))continue;
  if(/(?:\.scaling_cur_freq|\.cur_freq|\.gpuclk)$/.test(k))continue;
  if(k.length>160||v.length>256)continue;result.set(k,v);
 }
 return result;
}
function compareReports(a,b){
 const aa=stableValues(a),bb=stableValues(b);
 let changes=[],same=0,unknown=0;
 for(const k of [...new Set([...aa.keys(),...bb.keys()])].sort()){
  const x=aa.get(k),y=bb.get(k);
  if(x===undefined||y===undefined||x==='unavailable'||y==='unavailable'){unknown++;continue;}
  if(x===y){same++;continue;}
  changes.push(k+': '+x+' → '+y);
 }
 const caution=[aa,bb].some(x=>x.get('sample.mode_binding')==='changed_during_capture')?'[WARN] Режим или привязка изменились во время сбора.\n':'';
 return '=== Сравнение A → B ===\n'+caution+'Изменилось: '+changes.length+' | Совпало: '+same+' | Недоступно: '+unknown+'\n'+(changes.join('\n')||'Нет измеренных различий')+'\n\nОтпечаток привязки не является именем выбранного профиля.\n=== СНИМОК A ===\n'+a+'\n=== СНИМОК B ===\n'+b;
}
async function capture(delayed){
 if(running)return;running=true;start.disabled=true;delay.disabled=true;compare.disabled=true;copy.disabled=true;report.value='';
 status.textContent=delayed?'Сбор через 12 секунд. Вернитесь в игру, затем в модуль.':'Сбор данных…';
 try{
  const r=await runDiagnostic(delayed);report.value=String(r.stdout||'')+(r.stderr?'\n--- stderr ---\n'+r.stderr:'')+'\nEXIT='+r.errno;
  if(Number(r.errno)===0){previous=last;last=report.value;status.textContent=previous?'Снимок B готов. Можно сравнить A/B.':'Снимок A готов. Сделайте второй снимок.';}
  else status.textContent='Завершено с ошибкой';
 }catch(e){report.value='[ERROR] '+e.message;status.textContent='Ошибка запуска';}
 finally{running=false;start.disabled=false;delay.disabled=false;copy.disabled=!report.value;compare.disabled=!(previous&&last);}
}
start.addEventListener('click',()=>capture(false));
delay.addEventListener('click',()=>capture(true));
compare.addEventListener('click',()=>{if(previous&&last){report.value=compareReports(previous,last);status.textContent='Сравнение A/B готово';copy.disabled=false;}});
copy.addEventListener('click',async()=>{
 if(!report.value)return;
 try{if(navigator.clipboard&&navigator.clipboard.writeText){await navigator.clipboard.writeText(report.value);status.textContent='Отчёт скопирован';return;}}catch(_){}
 report.focus();report.select();report.setSelectionRange(0,report.value.length);
 try{if(document.execCommand('copy')){status.textContent='Отчёт скопирован';return;}}catch(_){}
 status.textContent='Текст выделен. Нажмите «Копировать» в меню Android.';
});
