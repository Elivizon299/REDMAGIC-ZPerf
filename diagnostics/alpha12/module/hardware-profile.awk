BEGIN {
  FS="\t"; expected="kind\tpolicy\tcpu_ids\tunit\tsource\tchoices\thardware_min\thardware_max\teffective_min\teffective_max\tstatus"
}
function scalar(s) {return s=="-" || (s~/^[0-9]+$/ && length(s)<=12 && s+0>0)}
function number(s) {return s=="-"?"null":sprintf("%.0f",s+0)}
function quote(s) {return "\"" s "\"" }
function exact_mhz(v,u,  x) {
  x=sprintf(u=="kHz"?"%.3f":"%.6f", v/(u=="kHz"?1000:1000000))
  sub(/0+$/,"",x);sub(/\.$/,"",x);return quote(x)
}
function valid_choice(s,u) {return scalar(s)&&s!="-"&&(u!="Hz"||s+0>=1000000)}
function limits(lo,hi) {return scalar(lo)&&scalar(hi)&&(lo=="-"||hi=="-"||lo+0<=hi+0)}
NR==1 {if($0!=expected) bad=1; next}
{
  if(NF!=11){bad=1;next}
  k=$1;p=$2;c=$3;u=$4;src=$5;st=$11
  if(k=="cpu"){
    if(p!~/^policy[0-9]+$/||u!="kHz"||src!="scaling_available_frequencies"){bad=1;next}
    if(c!~/^[0-9]+(,[0-9]+)*$/){bad=1;next}
    n=split(c,cpus,","); for(i=1;i<=n;i++){if(length(cpus[i])>4||seen_core[cpus[i]+0]++||cpus[i]!=sprintf("%.0f",cpus[i]+0)){bad=1};}
    cpu_count++
  } else if(k=="gpu"){
    if(p!="kgsl-3d0"||c!="-"||u!="Hz"||(src!="gpu_available_frequencies"&&src!="devfreq/available_frequencies"&&src!="-")){bad=1;next}
    gpu_count++
  } else {bad=1;next}
  if(seen_policy[p]++||!limits($7,$8)||!limits($9,$10)){bad=1;next}
  if(st!="available"&&st!="unavailable_native_fallback"){bad=1;next}
  raw=""; mhz=""; first="null"; last="null"; count=0
  if(st=="available"){
    if($6=="-"||src=="-"){bad=1;next}
    n=split($6,a,","); prev=0
    for(i=1;i<=n;i++){
      if(!valid_choice(a[i],u)||a[i]+0<=prev||($7!="-"&&a[i]+0<$7+0)||($8!="-"&&a[i]+0>$8+0)){bad=1;break}
      prev=a[i]+0;raw=raw (i>1?",":"") number(a[i]);mhz=mhz (i>1?",":"") exact_mhz(a[i]+0,u)
    }
    first=number(a[1]);last=number(a[n]);count=n
    if(k=="cpu") cpu_available++;else gpu_available++
  }else{if($6!="-")bad=1}
  # Raw integer steps retain exact driver units. Effective limits are sampled separately.
  entries=entries (rows++?",\n":"") "    {\"kind\":" quote(k) ",\"policy\":" quote(p) ",\"cpu_ids\":[" (c=="-"?"":c) "],\"unit\":" quote(u) ",\"source\":" (src=="-"?"null":quote(src)) ",\"status\":" quote(st) ",\"step_count\":" count ",\"supported_steps\":[" raw "],\"display_mhz\":[" mhz "],\"supported_min\":" first ",\"supported_max\":" last ",\"hardware_min_reported\":" number($7) ",\"hardware_max_reported\":" number($8) ",\"effective_min_sample\":" number($9) ",\"effective_max_sample\":" number($10) "}"
}
END{
  if(bad||NR<2||cpu_count<1||gpu_count>1){print "Invalid or absent hardware capability input" > "/dev/stderr";exit 2}
  complete=(cpu_available==cpu_count&&gpu_count==1&&gpu_available==1)
  printf "{\n  \"schema\":\"zperf.hardware-profile.v1\",\n  \"complete\":%s,\n  \"native_integration\":\"not_verified\",\n  \"cpu_policies\":%d,\n  \"gpu_policies\":%d,\n  \"policies\":[\n%s\n  ]\n}\n",(complete?"true":"false"),cpu_count,gpu_count,entries
}
