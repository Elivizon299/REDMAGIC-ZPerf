'use strict';
const start=document.getElementById('start'),delay=document.getElementById('delay'),compare=document.getElementById('compare'),copy=document.getElementById('copy'),report=document.getElementById('report'),status=document.getElementById('status'),refreshButton=document.getElementById('refresh'),clearButton=document.getElementById('clear');
const hardware=document.getElementById('hardware');
let running=false,busy=false,seq=0,previous=null,last=null,pollTimer=null;
function bridge(action){
 return new Promise((resolve,reject)=>{
  if(typeof ksu==='undefined'||typeof ksu.exec!=='function'){reject(new Error('KernelSU WebUI unavailable'));return;}
  const id='redmagic_zperf_diagnostics_test';
  let detected=id;
  try{const info=JSON.parse(ksu.moduleInfo());detected=info.id||String(info.moduleDir||'').split('/').pop();}catch(_){}
  if(detected!==id||! /^(start (0|12)|status|current|previous|error|clear|table)$/.test(action)){reject(new Error('Invalid module or action'));return;}
  const dir='/data/adb/modules/'+id,name='zperfJob_'+Date.now()+'_'+(++seq);
  const timer=setTimeout(()=>{delete window[name];reject(new Error('WebUI timeout; refresh to check saved report'));},12000);
  window[name]=(errno,stdout,stderr)=>{clearTimeout(timer);delete window[name];if(Number(errno)!==0){reject(new Error(String(stderr||stdout||'EXIT='+errno)));return;}resolve(String(stdout||''));};
  try{const command=action==='table'?'sh '+dir+'/hardware-profile.sh':'sh '+dir+'/capture-job.sh '+action;ksu.exec('cd '+dir+' && sha256sum -c integrity.sha256 >/dev/null && '+command,'{}',name);}catch(e){clearTimeout(timer);delete window[name];reject(e);}
 });
}
function stableValues(text){
 const result=new Map();
 for(const line of text.split(/\r?\n/)){
  const ix=line.indexOf('=');if(ix<1)continue;
  const k=line.slice(0,ix),v=line.slice(ix+1);
  if(!/^(?:cpu\.|gpu\.|cpuset\.|scheduler\.|storage\.|bus\.|cooling\.|mode\.|profile_binding\.|stored_profile\.\d+\.sha256$|sample\.mode_binding$)/.test(k))continue;
  if(/(?:\.scaling_cur_freq|\.cur_freq|\.gpuclk|\.rpm|\.battery_temp_deci_c)$/.test(k))continue;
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
function controls(){
 start.disabled=running||busy;delay.disabled=start.disabled;clearButton.disabled=running||busy;
 refreshButton.disabled=busy;hardware.disabled=running||busy;compare.disabled=!(previous&&last)||running||busy;copy.disabled=!report.value;
}
function pollSoon(){
 if(pollTimer!==null)clearTimeout(pollTimer);
 if(running&&!document.hidden)pollTimer=setTimeout(()=>{pollTimer=null;refresh();},2000);
}
async function refresh(){
 if(busy)return;busy=true;controls();
 try{
  let state=(await bridge('status')).trim();
  running=state==='RUNNING'||state==='PENDING';
  if(running){status.textContent='Сбор запущен отдельно. Вернись в игру; отчёт сохранится.';return;}
  if(state==='EMPTY'){previous=null;last=null;report.value='';status.textContent='Готово к запуску';}
  else if(state==='READY_A'||state==='READY_AB'){
   last=await bridge('current');previous=state==='READY_AB'?await bridge('previous'):null;
   report.value=last;status.textContent=previous?'Снимок B готов. Можно сравнить A/B.':'Снимок A готов.';
  }else if(state==='ERROR'){report.value=await bridge('error');status.textContent='Сбор завершился с ошибкой';}
  else if(state==='STALE'){status.textContent='Задание прервано. Нажми «Очистить» и повтори.';}
  else throw new Error('Unknown state '+state);
 }catch(e){status.textContent='[ERROR] '+e.message;}
 finally{busy=false;controls();pollSoon();}
}
async function capture(delayed){
 if(running||busy)return;
 busy=true;controls();
 try{
  const result=(await bridge('start '+(delayed?'12':'0'))).trim();
  running=['STARTED','PENDING','RUNNING'].includes(result);
  if(running){status.textContent=delayed?'Сбор через 12 секунд. Можно выйти из WebUI.':'Сбор запущен.';}
 }catch(e){status.textContent='[ERROR] '+e.message;}
 finally{busy=false;controls();if(running)pollSoon();else await refresh();}
}
start.addEventListener('click',()=>capture(false));
delay.addEventListener('click',()=>capture(true));
refreshButton.addEventListener('click',refresh);
clearButton.addEventListener('click',async()=>{if(running||busy)return;busy=true;controls();try{await bridge('clear');previous=null;last=null;report.value='';}catch(e){status.textContent='[ERROR] '+e.message;}finally{busy=false;await refresh();}});
compare.addEventListener('click',()=>{if(previous&&last){report.value=compareReports(previous,last);status.textContent='Сравнение A/B готово';copy.disabled=false;}});
hardware.addEventListener('click',async()=>{if(running||busy)return;busy=true;controls();try{const data=JSON.parse(await bridge('table'));if(data.schema!=='zperf.hardware-profile.v1')throw new Error('Unknown schema');report.value=JSON.stringify(data,null,2);status.textContent=data.complete?'Аппаратная таблица готова (JSON). GameSpace не изменён.':'Неполная аппаратная таблица; неизвестные поля не выдуманы.';}catch(e){status.textContent='[ERROR] '+e.message;}finally{busy=false;controls();}});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
window.addEventListener('focus',()=>refresh());
refresh();
copy.addEventListener('click',async()=>{
 if(!report.value)return;
 try{if(navigator.clipboard&&navigator.clipboard.writeText){await navigator.clipboard.writeText(report.value);status.textContent='Отчёт скопирован';return;}}catch(_){}
 report.focus();report.select();report.setSelectionRange(0,report.value.length);
 try{if(document.execCommand('copy')){status.textContent='Отчёт скопирован';return;}}catch(_){}
 status.textContent='Текст выделен. Нажмите «Копировать» в меню Android.';
});
