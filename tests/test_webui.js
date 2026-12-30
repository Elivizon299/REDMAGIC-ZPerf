const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const code=fs.readFileSync('module/webroot/app.js','utf8');
function mock({clip=true, fail=false, bridge=true}={}){
 const elements={};for(const key of ['start','copy','report','status'])elements[key]={value:'',handlers:{},addEventListener(k,fn){this.handlers[k]=fn},focus(){},select(){this.selected=true},setSelectionRange(){}};
 let copied='',calls=0;
 const ctx={document:{getElementById:k=>elements[k],execCommand:()=>false},navigator:clip?{clipboard:{writeText:async t=>{copied=t}}}:{},setTimeout,clearTimeout,Date};
 ctx.window=ctx;
 if(bridge)ctx.ksu={moduleInfo:()=>JSON.stringify({id:'redmagic_zperf_custommode_boot'}),exec:(cmd,options,cb)=>{calls++;assert.match(cmd,/full-diagnostics\.sh/);assert.match(cmd,/sha256sum -c/);ctx[cb](fail?1:0,'test report','')}};
 vm.createContext(ctx);vm.runInContext(code,ctx);
 return {elements,get copied(){return copied},get calls(){return calls}};
}
(async()=>{
 let m=mock();await m.elements.start.handlers.click();assert.equal(m.calls,1);assert.match(m.elements.report.value,/test report/);assert.equal(m.elements.copy.disabled,false);await m.elements.copy.handlers.click();assert.equal(m.copied,m.elements.report.value);
 m=mock({clip:false});await m.elements.start.handlers.click();await m.elements.copy.handlers.click();assert.equal(m.elements.report.selected,true);
 m=mock({fail:true});await m.elements.start.handlers.click();assert.match(m.elements.report.value,/EXIT=1/);
 m=mock({bridge:false});await m.elements.start.handlers.click();assert.match(m.elements.report.value,/ERROR/);
 console.log('WEBUI_MOCK=PASS (4 cases)');
})().catch(e=>{console.error(e);process.exitCode=1});
