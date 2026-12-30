'use strict';
const start=document.getElementById('start'),copy=document.getElementById('copy'),report=document.getElementById('report'),status=document.getElementById('status');
let running=false,seq=0;
function runDiagnostic(){
  return new Promise((resolve,reject)=>{
    if(typeof ksu==='undefined'||typeof ksu.exec!=='function'){reject(new Error('WebUI KernelSU недоступен. Используйте «Действие».'));return;}
    // Fixed command only. Try the installed module that owns this WebUI.
    const id='redmagic_zperf_custommode_boot';
    let detected=id;
    try{const info=JSON.parse(ksu.moduleInfo());detected=info.id||String(info.moduleDir||'').split('/').pop();}catch(_){}
    if(detected!==id){reject(new Error('Не удалось определить модуль; используйте «Действие».'));return;}
    const dir='/data/adb/modules/'+id;
    const name='zperfDiag_'+Date.now()+'_'+(++seq);
    const timer=setTimeout(()=>{delete window[name];reject(new Error('Тайм-аут диагностики'));},60000);
    window[name]=(errno,stdout,stderr)=>{clearTimeout(timer);delete window[name];resolve({errno,stdout,stderr});};
    try{ksu.exec('cd '+dir+' && sha256sum -c integrity.sha256 >/dev/null && timeout 45 sh '+dir+'/full-diagnostics.sh', '{}', name);}catch(e){clearTimeout(timer);delete window[name];reject(e);}
  });
}
start.addEventListener('click',async()=>{
  if(running)return;running=true;start.disabled=true;copy.disabled=true;report.value='';status.textContent='Сбор данных…';
  try{const result=await runDiagnostic();report.value=String(result.stdout||'')+(result.stderr?'\n--- stderr ---\n'+result.stderr:'')+'\nEXIT='+result.errno;status.textContent=Number(result.errno)===0?'Диагностика завершена':'Завершено с ошибкой';}
  catch(e){report.value='[ERROR] '+e.message;status.textContent='Ошибка запуска';}
  finally{running=false;start.disabled=false;copy.disabled=!report.value;}
});
copy.addEventListener('click',async()=>{
  if(!report.value)return;
  try{
    if(navigator.clipboard&&navigator.clipboard.writeText){await navigator.clipboard.writeText(report.value);status.textContent='Отчёт скопирован';return;}
  }catch(_){}
  report.focus();report.select();report.setSelectionRange(0,report.value.length);
  try{if(document.execCommand('copy')){status.textContent='Отчёт скопирован';return;}}catch(_){}
  status.textContent='Текст выделен. Нажмите «Копировать» в меню Android.';
});