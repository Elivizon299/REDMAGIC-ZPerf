#!/system/bin/sh
# Read-only. Collect actual discrete frequencies, independent of firmware/model.
# Usage: sh frequency-table.sh [sysfs-root]; root parameter is for offline fixtures.
# TSV: kind, policy, cpu_ids, unit, source, choices, hardware_min, hardware_max,
#      effective_min, effective_max, status. '-' means unknown, not zero.
ROOT="${1:-/sys}"
export LC_ALL=C
scalar() {
  local f="$1" val
  [ -r "$f" ] || { printf '%s' '-'; return; }
  val=$(cat "$f" 2>/dev/null) || { printf '%s' '-'; return; }
  printf '%s\n' "$val" | awk 'NR==1&&NF==1&&$1~/^[0-9]+$/&&$1+0>0&&length($1)<=12{v=$1+0;ok=1} NR>1{ok=0} END{if(ok)printf "%.0f",v;else printf "-"}'
}
choices() {
  local file="$1" unit="$2" lo="$3" hi="$4" vals
  [ -r "$file" ] || return 1
  vals=$(cat "$file" 2>/dev/null) || return 1
  printf '%s\n' "$vals" | awk -v u="$unit" -v lo="$lo" -v hi="$hi" '
  {for(i=1;i<=NF;i++){if($i!~/^[0-9]+$/||length($i)>12||$i+0<=0){bad=1;continue}
    n=$i+0;if(u=="Hz"&&n<1000000)bad=1
    if((lo!="-"&&n<lo+0)||(hi!="-"&&n>hi+0))bad=1
    a[n]=1;seen++
  }}
  END{if(bad||!seen||(lo!="-"&&hi!="-"&&lo+0>hi+0))exit 1;for(n in a)printf "%.0f\n",n}' | sort -n -u | awk 'NR>1{printf ","}{printf "%s",$0}END{if(NR==0)exit 1}'
}
printf 'kind\tpolicy\tcpu_ids\tunit\tsource\tchoices\thardware_min\thardware_max\teffective_min\teffective_max\tstatus\n'
for d in "$ROOT"/devices/system/cpu/cpufreq/policy*; do
  [ -d "$d" ] || continue
  policy="${d##*/}"
  case "$policy" in policy*[!0-9]) continue;; esac
  cpus=$(cat "$d/related_cpus" 2>/dev/null | awk '{for(i=1;i<=NF;i++){if($i!~/^[0-9]+$/){bad=1;continue}if(n++)printf ",";printf "%s",$i}}END{if(bad||!n)exit 1}') || cpus='-'
  lo=$(scalar "$d/cpuinfo_min_freq"); hi=$(scalar "$d/cpuinfo_max_freq")
  elo=$(scalar "$d/scaling_min_freq"); ehi=$(scalar "$d/scaling_max_freq")
  steps=$(choices "$d/scaling_available_frequencies" kHz "$lo" "$hi") || steps=''
  [ -n "$steps" ] && status=available || { status=unavailable_native_fallback; steps='-'; }
  printf 'cpu\t%s\t%s\tkHz\tscaling_available_frequencies\t%s\t%s\t%s\t%s\t%s\t%s\n' "$policy" "$cpus" "$steps" "$lo" "$hi" "$elo" "$ehi" "$status"
done
gpu="$ROOT/class/kgsl/kgsl-3d0"
if [ -d "$gpu" ]; then
  steps=$(choices "$gpu/gpu_available_frequencies" Hz - -) || steps=''
  source=gpu_available_frequencies
  if [ -z "$steps" ]; then
    steps=$(choices "$gpu/devfreq/available_frequencies" Hz - -) || steps=''
    source=devfreq/available_frequencies
  fi
  [ -n "$steps" ] && status=available || { status=unavailable_native_fallback; steps='-'; source='-'; }
  # These devfreq limits are current constraints, not proof of physical OPP maximum.
  elo=$(scalar "$gpu/devfreq/min_freq");ehi=$(scalar "$gpu/devfreq/max_freq")
  printf 'gpu\tkgsl-3d0\t-\tHz\t%s\t%s\t-\t-\t%s\t%s\t%s\n' "$source" "$steps" "$elo" "$ehi" "$status"
fi
