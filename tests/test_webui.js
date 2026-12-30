const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const code=fs.readFileSync('module/webroot/app.js','utf8');
const tick=()=>new Promise(r=>setImmediate(r));
function device(){return{state:'EMPTY',a:'',b:'',commands:[],finish(text){this.a=this.b;this.b=text;this.state=this.a?'READY_AB':'READY_A'}}}
function mock(d,{clip=true,bridge=true}={}){
 const elements={};for(const key of ['start','delay','compare','copy','report','status','refresh','clear'])elements[key]={value:'',handlers:{},addEventListener(k,fn){this.handlers[k]=fn},focus(){},select(){this.selected=true},setSelectionRange(){}};
 let copied='';const events={};
 const ctx={document:{getElementById:k=>elements[k],execCommand:()=>false,hidden:false,addEventListener:(k,fn)=>events[k]=fn},navigator:clip?{clipboard:{writeText:async t=>{copied=t}}}:{},setTimeout:(fn,ms)=>ms===2000?0:setTimeout(fn,ms),clearTimeout,Date,addEventListener:(k,fn)=>events[k]=fn};
 ctx.window=ctx;
 if(bridge)ctx.ksu={moduleInfo:()=>JSON.stringify({id:'redmagic_zperf_custommode_boot'}),exec:(cmd,options,cb)=>{
  d.commands.push(cmd);assert.match(cmd,/sha256sum -c/);const action=cmd.split('capture-job.sh ')[1];let out='';
  if(action.startsWith('start ')){d.state='RUNNING';out='STARTED';}
  else if(action==='status')out=d.state;
  else if(action==='current')out=d.b;
  else if(action==='previous')out=d.a;
  else if(action==='error')out='EXIT=1';
  else if(action==='clear'){d.state='EMPTY';d.a=d.b='';out='EMPTY';}
  else throw Error(action);
  ctx[cb](0,out,'');
 }};
 vm.createContext(ctx);vm.runInContext(code,ctx);
 return {elements,events,get copied(){return copied},ctx};
}
(async()=>{
 let d=device(),m=mock(d);await tick();
 await m.elements.delay.handlers.click();assert.match(d.commands.at(-1),/capture-job.sh start 12$/);assert.equal(m.elements.start.disabled,true);
 // Dispose the first UI and recreate: no pending callback or in-memory history.
 d.finish('report A\ncpu.policy0.walt.hispeed_load=90\ncpu.policy0.scaling_cur_freq=100\nEXIT=0');
 m=mock(d);await tick();assert.match(m.elements.report.value,/report A/);
 await m.elements.start.handlers.click();d.finish('report B\ncpu.policy0.walt.hispeed_load=95\ncpu.policy0.scaling_cur_freq=200\nEXIT=0');await m.elements.refresh.handlers.click();
 assert.equal(m.elements.compare.disabled,false);m.elements.compare.handlers.click();assert.match(m.elements.report.value,/hispeed_load: 90.*95/);assert.doesNotMatch(m.elements.report.value.split('report A')[0],/scaling_cur_freq/);
 await m.elements.copy.handlers.click();assert.equal(m.copied,m.elements.report.value);
 m=mock(d,{clip:false});await tick();await m.elements.copy.handlers.click();assert.equal(m.elements.report.selected,true);
 await m.elements.clear.handlers.click();assert.equal(d.state,'EMPTY');assert.equal(m.elements.report.value,'');
 d.state='ERROR';m=mock(d);await tick();assert.match(m.elements.report.value,/EXIT=1/);
 d.state='STALE';m=mock(d);await tick();assert.equal(m.elements.clear.disabled,false);
 m=mock(d,{bridge:false});await tick();assert.match(m.elements.status.textContent,/ERROR/);
 console.log('WEBUI_MOCK=PASS (7 cases including WebUI restart)');
})().catch(e=>{console.error(e);process.exitCode=1});
