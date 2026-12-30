# Evaluate ONE captured report; no writes or access to live device. All groups are
# evidence coverage, NOT proof of native option binding or physical application.
function known(k) { return k in val && val[k]!="unavailable" && val[k]!="-" && val[k]!="" }
function numeric(k) { return known(k) && val[k] ~ /^[0-9]+$/ }
function countpref(p, s, k,n) { n=0; for(k in val) if(index(k,p)==1 && k~s && known(k)) n++; return n }
function result(group,available,total) {
  if(total>0 && available==total) {print "[READBACK] " group " " available "/" total; covered++}
  else {print "[PARTIAL_OR_UNKNOWN] " group " " available "/" total; partial++}
}
function groupsum(group,n, total) {result(group,n,total)}
BEGIN {FS="\t"}
$1=="cpu" || $1=="gpu" {
 if(NF!=11) {bad++; next}
 if(($1 SUBSEP $2) in seen_policy) bad++;seen_policy[$1 SUBSEP $2]=1
 if(($1=="cpu" && $4!="kHz")||($1=="gpu"&&$4!="Hz"))bad++
 if($1=="cpu") {cpu++; policies[$2]=1; if($11=="available") cgood++; if($3!="-") {n=split($3,ids,","); for(i=1;i<=n;i++){if(ids[i]!~/^[0-9]+$/ || ids[i] in seen_cpu) bad++;seen_cpu[ids[i]]=1}} else bad++}
 else {gpu++;if($11=="available") ggood++}
 if($11=="available") {n=split($6,steps,","); last=0;for(i=1;i<=n;i++){if(steps[i]!~/^[0-9]+$/||steps[i]+0<=last||($7!="-"&&steps[i]+0<$7+0)||($8!="-"&&steps[i]+0>$8+0))bad++;last=steps[i]+0} if(n) stepnum[$2]=n; if(($1=="cpu" && $4!="kHz")||($1=="gpu"&&$4!="Hz"))bad++}
 else if($11!="unavailable_native_fallback" || $6!="-")bad++
 next
}
/^RESULT: ERRORS=/ {base=$0;next}
/^[a-zA-Z][a-zA-Z0-9_.:,-]*=/ {i=index($0,"=");val[substr($0,1,i-1)]=substr($0,i+1)}
END {
 print "=== ZPerf unified integration audit / v1 ==="
 if(base!~/^RESULT: ERRORS=0 WARNINGS=[0-9]+$/){print "[BLOCKED] Base validation did not pass"; print "INTEGRATION=BLOCKED"; exit 1}
 printf "CPU_POLICIES=%d AVAILABLE=%d GPU_POLICIES=%d AVAILABLE=%d\n",cpu,cgood,gpu,ggood
 for (p in stepnum) print "frequency_steps." p "=" stepnum[p]
 if(cpu<1||gpu<1||cpu!=cgood||gpu!=ggood||bad) print "[BLOCKED] Incomplete or inconsistent hardware frequency table";else print "[PASS] Hardware table structure and units"
 for(p in policies){q="cpu."p"."; f+=numeric(q"scaling_min_freq")+numeric(q"scaling_max_freq"); pl+=numeric(q"walt.pl"); hs+=numeric(q"walt.hispeed_load")||numeric(q"schedutil.hispeed_load"); hf+=numeric(q"walt.hispeed_freq")||numeric(q"schedutil.hispeed_freq"); cc+=numeric(q"core_ctl.min_cpus")+numeric(q"core_ctl.max_cpus"); gov+=known(q"scaling_governor")}
 result("gp_group_cpu_freq",f,cpu*2);result("gp_group_cpu_freq_pl",pl,cpu);result("gp_group_cpu_highspeed_load",hs,cpu);result("gp_group_cpu_highspeed_freq",hf,cpu);result("gp_group_cpu_cpus",cc,cpu*2)
 result("gp_group_gpu",numeric("gpu.min_clock_mhz")+numeric("gpu.max_clock_mhz")+numeric("gpu.idle_timer"),3)
 result("gp_group_sched_migrate",numeric("scheduler.sched_upmigrate")+numeric("scheduler.sched_downmigrate")+numeric("scheduler.sched_group_upmigrate")+numeric("scheduler.sched_group_downmigrate"),4)
 result("gp_group_sched_uclamp",numeric("scheduler.sched_util_clamp_min")+numeric("scheduler.sched_util_clamp_max"),2)
 result("gp_group_sched_cpuset",known("cpuset.top-app.cpus")+known("cpuset.foreground.cpus")+known("cpuset.system-background.cpus")+known("cpuset.background.cpus"),4)
 result("gp_group_sched_related",numeric("scheduler.sched_boost")+numeric("scheduler.sched_min_task_util_for_boost")+numeric("scheduler.sched_min_task_util_for_colocation")+numeric("scheduler.sched_many_wakeup_threshold"),4)
 # Vendor-specific buses are samples, not 1:1 group coverage; do not infer mapping.
 print "[MAPPING_REQUIRED] gp_group_io_llcc samples=" countpref("bus.","(bwmon).*\\.(min_freq|io_percent)$")
 print "[MAPPING_REQUIRED] gp_group_io_ipm samples=" countpref("bus.","\\.ipm_ceil$")
 print "[MAPPING_REQUIRED] gp_group_io_cache_bus_min_freq samples=" countpref("bus.","memlat.*\\.min_freq$")
 result("gp_io_fs",numeric("storage.sda.read_ahead_kb"),2)
 result("gp_group_scaling_governor",gov,cpu)
 printf "GROUPS_WITH_READBACK=%d PARTIAL_OR_UNKNOWN=%d REQUIRING_MAPPING=3 TOTAL=15\n",covered,partial
 if(val["sample.mode_binding"]=="unchanged_during_capture")print "[PASS] Mode and binding stable during snapshot (not profile name)";else print "[WARN] Mode/binding not verified stable"
 if(numeric("cooling.fan.enable") && numeric("cooling.fan.rpm") && numeric("cooling.fan.level"))print "[READBACK] Fan enable/RPM/level present";else print "[UNKNOWN] Fan telemetry unavailable"
 if(numeric("cooling.pump.enable") && numeric("cooling.pump.speed_command") && numeric("cooling.pump.freq_command"))print "[READBACK] Pump enable/speed/frequency commands present (not measured flow or RPM)";else print "[UNKNOWN] Pump telemetry unavailable"
 if(val["cooling.preference.fan_state_of_mode"]=="0" && val["cooling.fan.enable"]=="1" && numeric("cooling.fan.level") && val["cooling.fan.level"]+0<4 && val["mode.before"]=="5" && val["mode.after"]=="5") print "[WARN] Custom mode: fast fan preference with reduced level; stock policy may override. Never force cooling writes."
 if(numeric("cooling.battery_temp_deci_c"))print "[READBACK] Battery temperature (deci-C): " val["cooling.battery_temp_deci_c"];else print "[UNKNOWN] Battery temperature unavailable"
 print "OEM_PROVIDER_DISCOVERY=" val["native.oem_provider"]
 print "[BLOCKED] Native UI options/tokens and saved profile getter not verified"
 print "[NOT_RUN] Native apply, physical slider effects, automatic profile changes and restoration (no writes)"
 print "[NOT_RUN] Cooling response to mode transitions; compare captures, physical pump flow unmeasured"
 print "INTEGRATION=BLOCKED_NATIVE_MAPPING; READ_ONLY=YES; RELEASE_READY=NO"
}
