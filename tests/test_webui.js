const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const code=fs.readFileSync('module/webroot/app.js','utf8');
function mock({clip=true,fail=false,bridge=true}={}){
 const elements={};for(const key of ['start','delay','compare','copy','report','status'])elements[key]={value:'',handlers:{},addEventListener(k,fn){this.handlers[k]=fn},focus(){},select(){this.selected=true},setSelectionRange(){}};
 let copied='',calls=0,cmds=[];
 const ctx={document:{getElementById:k=>elements[k],execCommand:()=>false},navigator:clip?{clipboard:{writeText:async t=>{copied=t}}}:{},setTimeout,clearTimeout,Date};
 ctx.window=ctx;
 if(bridge)ctx.ksu={moduleInfo:()=>JSON.stringify({id:'redmagic_zperf_custommode_boot'}),exec:(cmd,options,cb)=>{cmds.push(cmd);calls++;assert.match(cmd,/full-diagnostics\.sh/);assert.match(cmd,/sha256sum -c/);ctx[cb](fail?1:0,'test report\ncpu.policy0.walt.hispeed_load='+(calls===1?90:95)+'\ncpu.policy0.scaling_cur_freq='+calls+'\nsample.mode_binding=unchanged_during_capture','')}};
 vm.createContext(ctx);vm.runInContext(code,ctx);
 return {elements,cmds,get copied(){return copied},get calls(){return calls}};
}
(async()=>{
 let m=mock();await m.elements.start.handlers.click();assert.equal(m.calls,1);assert.match(m.elements.report.value,/test report/);assert.equal(m.elements.copy.disabled,false);await m.elements.copy.handlers.click();assert.equal(m.copied,m.elements.report.value);
 m=mock({clip:false});await m.elements.start.handlers.click();await m.elements.copy.handlers.click();assert.equal(m.elements.report.selected,true);
 m=mock({fail:true});await m.elements.start.handlers.click();assert.match(m.elements.report.value,/EXIT=1/);assert.equal(m.elements.compare.disabled,true);
 m=mock({bridge:false});await m.elements.start.handlers.click();assert.match(m.elements.report.value,/ERROR/);
 m=mock();await m.elements.start.handlers.click();await m.elements.delay.handlers.click();assert.match(m.cmds[1],/sleep 12/);assert.equal(m.elements.compare.disabled,false);m.elements.compare.handlers.click();assert.match(m.elements.report.value,/Изменилось: 1/);assert.match(m.elements.report.value,/hispeed_load: 90 → 95/);assert.doesNotMatch(m.elements.report.value.split('=== СНИМОК A ===')[0],/scaling_cur_freq/);await m.elements.copy.handlers.click();assert.equal(m.copied,m.elements.report.value);
 console.log('WEBUI_MOCK=PASS (5 cases)');
})().catch(e=>{console.error(e);process.exitCode=1});
