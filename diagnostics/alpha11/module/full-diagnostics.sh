#!/system/bin/sh
# Snapshot only. No settings writes, no log clearing, no network.
MODDIR=${0%/*}
ROOT="${1:-/sys}"
CPUSET="${2:-/dev/cpuset}"
PROC="${3:-/proc}"
PROFILE_DIR="${4:-/data/system/cubeusercfg}"
STOCK_CONFIG="${5:-/system_ext/etc/cube}"
ACTIVE_CONFIG="${6:-/data/system/cube}"
export LC_ALL=C
printf '%s\n' '=== ZPerf full diagnostic / v5 ==='
# Must not run auxiliary code if package verification fails.
check="$MODDIR/action.sh"
[ ! -f "$MODDIR/check-action.sh" ] || check="$MODDIR/check-action.sh"
base=$(sh "$check" "$ROOT" 2>&1)
rc=$?
printf '%s\n' "$base"
if [ "$rc" -ne 0 ]; then
  printf '%s\n' '[ERROR] BASE_VALIDATION_FAILED: snapshot skipped'
  exit "$rc"
fi
# Sample the stock mode and an opaque fingerprint of the saved binding, not profile identity.
read_mode() {
  local v
  v=$(settings get global performance_mode_value 2>/dev/null) || v=''
  case "$v" in 0|1|2|3|4|5) printf '%s' "$v";; *) printf 'unavailable';; esac
}
hash_file() {
  local p="$1" h
  [ -f "$p" ] && [ ! -L "$p" ] || { printf 'unavailable'; return; }
  h=$(sha256sum "$p" 2>/dev/null | awk 'NR==1 {print $1}') || h=''
  case "$h" in *[!0-9a-f]*|'') h=unavailable;; esac
  [ "${#h}" -eq 64 ] || h=unavailable
  printf '%s' "$h"
}
mode_a=$(read_mode)
bind_a=$(hash_file "$PROFILE_DIR/gp_pkg_config")
printf 'mode.before=%s\nprofile_binding.before=%s\n' "$mode_a" "$bind_a"
printf '\n%s\n' '=== Effective device state (not saved profile) ==='
emit() {
  local key="$1" f="$2" v
  if [ -r "$f" ]; then
    v=$(head -c 256 "$f" 2>/dev/null) || v=''
    # Only numeric values, CPU masks, known governor names, never arbitrary file text.
    case "$v" in
      walt|performance|powersave|schedutil|userspace|ondemand|conservative|simple_ondemand|msm-adreno-tz|bw_hwmon|mem_latency) ;;
      ''|*[!0-9_,.\ -]*) v=unavailable;;
    esac
    printf '%s=%s\n' "$key" "$v"
  else
    printf '%s=unavailable\n' "$key"
  fi
}
for d in "$ROOT"/devices/system/cpu/cpufreq/policy*; do
  [ -d "$d" ] || continue
  p=${d##*/}
  case "$p" in policy*[!0-9]) continue;; esac
  for n in affected_cpus related_cpus scaling_cur_freq scaling_min_freq scaling_max_freq scaling_governor cpuinfo_min_freq cpuinfo_max_freq; do
    emit "cpu.$p.$n" "$d/$n"
  done
  for n in hispeed_freq hispeed_load up_rate_limit_us down_rate_limit_us; do
    if [ -d "$d/schedutil" ]; then emit "cpu.$p.schedutil.$n" "$d/schedutil/$n"; fi
  done
  if [ -d "$d/walt" ]; then
    for n in pl hispeed_freq hispeed_load up_rate_limit_us down_rate_limit_us; do emit "cpu.$p.walt.$n" "$d/walt/$n"; done
  fi
  core="$ROOT/devices/system/cpu/cpu${p#policy}/core_ctl"
  for n in min_cpus max_cpus; do emit "cpu.$p.core_ctl.$n" "$core/$n"; done
done
g="$ROOT/class/kgsl/kgsl-3d0"
for n in gpuclk min_pwrlevel max_pwrlevel idle_timer min_clock_mhz max_clock_mhz max_gpuclk; do emit "gpu.$n" "$g/$n"; done
for n in cur_freq min_freq max_freq governor; do emit "gpu.devfreq.$n" "$g/devfreq/$n"; done
for group in top-app foreground background system-background; do
  emit "cpuset.$group.cpus" "$CPUSET/$group/cpus"
done
emit cpu.online "$ROOT/devices/system/cpu/online"
printf '\n%s\n' '=== Scheduler and storage readback (where exposed) ==='
for n in sched_boost sched_upmigrate sched_downmigrate sched_group_upmigrate sched_group_downmigrate sched_min_task_util_for_boost sched_min_task_util_for_colocation sched_many_wakeup_threshold sched_util_clamp_min sched_util_clamp_max; do
  emit "scheduler.$n" "$PROC/sys/kernel/$n"
done
emit storage.sda.read_ahead_kb "$ROOT/block/sda/queue/read_ahead_kb"
for d in "$ROOT"/class/devfreq/*; do
  [ -d "$d" ] || continue
  n=${d##*/}
  case "$n" in
    *llcc*|*LLCC*|*memlat*|*bwmon*|*ddr*|*DDR*)
      case "$n" in *[!A-Za-z0-9_.:-]*) continue;; esac
      for key in available_frequencies cur_freq min_freq max_freq; do emit "bus.$n.$key" "$d/$key"; done;;
  esac
done
printf '\n%s\n' '=== Native bus_dcvs / UFS effective readback ==='
bus_count=0
for domain in LLCC DDR L3; do
  for d in "$ROOT/devices/system/cpu/bus_dcvs/$domain"/*; do
    [ -d "$d" ] || continue
    n=${d##*/}
    case "$n" in *[!A-Za-z0-9_.:,-]*) continue;; esac
    case "$n" in *bwmon*|*memlat*) ;; *) continue;; esac
    bus_count=$((bus_count+1))
    for key in min_freq max_freq io_percent ipm_ceil; do
      [ -r "$d/$key" ] && emit "bus.$domain.$n.$key" "$d/$key"
    done
  done
done
[ "$bus_count" -gt 0 ] || printf '%s\n' '[INFO] No recognized bus_dcvs readback nodes'
for d in "$ROOT"/class/devfreq/*ufshc; do
  [ -d "$d" ] || continue
  n=${d##*/}
  case "$n" in *[!A-Za-z0-9_.:-]*) continue;; esac
  for key in available_frequencies min_freq max_freq cur_freq; do emit "storage.$n.$key" "$d/$key"; done
done
printf '\n%s\n' '=== Saved native Custom profile ==='
# File size and one-way fingerprint only. Never export contents or decrypt files.
count=0
if [ -d "$PROFILE_DIR" ]; then
  for p in "$PROFILE_DIR"/gp_user*; do
    [ -f "$p" ] && [ ! -L "$p" ] || continue
    n=${p##*/}; id=${n#gp_user}
    case "$id" in ''|*[!0-9]*) continue;; esac
    [ "$count" -lt 32 ] || break
    size=$(stat -c %s "$p" 2>/dev/null) || size=unavailable
    case "$size" in ''|*[!0-9]*) size=unavailable;; esac
    printf 'stored_profile.id=%s bytes=%s\n' "$id" "$size"
    printf 'stored_profile.%s.sha256=%s\n' "$id" "$(hash_file "$p")"
    count=$((count+1))
  done
  printf 'stored_profile.count_visible=%s\n' "$count"
else printf '%s\n' 'stored_profile.metadata=unavailable'; fi
printf '%s\n' '[INFO] Profile file IDs are not proof of which profile is selected.'
printf '%s\n' '[WARN] PROFILE_VALUES_UNAVAILABLE: native getter has not been validated for this caller; effective limits above are not the saved slider values.'
printf '\n%s\n' '=== Service logs (last 150 entries, exact tags only; messages omitted for privacy) ==='
# Exact tag whitelist, no app/user identifiers or arbitrary log message contents.
# Reduced event classification is intentionally not a raw Android-wide log.
if command -v logcat >/dev/null 2>&1; then
  logs=$(timeout 5 logcat -d -t 150 -v brief 'CubeServer:V' 'ZPerf:V' 'ZPerfCubeService:V' 'MindSync:V' 'MindSyncService:V' 'GameSpace:W' 'GameAssist:W' '*:S' 2>/dev/null)
  logrc=$?
  if [ "$logrc" -eq 0 ]; then
    printf '%s\n' "$logs" | awk '
      /^[VDIWEF]\/(CubeServer|ZPerf|ZPerfCubeService|MindSync|MindSyncService|GameSpace|GameAssist)[[:space:](]/ {
        level=substr($0,1,1); tag=substr($0,3); sub(/[[:space:](].*$/,"",tag);
        msg=tolower($0); event="event";
        if(msg~/permission denied|securityexception|access denied/)event="access_denied";
        else if(msg~/exception|fatal|failed|failure|error/)event="error";
        else if(msg~/profile|custom/)event="profile";
        else if(msg~/freq|clock/)event="frequency";
        else if(msg~/thermal|temperature/)event="thermal";
        counts[level " " tag " " event]++;
        printf "EVENT %03d %s %s %s\n", ++seq, level, tag, event;
      } END {for(k in counts){print "SUMMARY " k " count=" counts[k];n++}if(!n)print "NO_MATCHING_EVENTS (not proof of no errors)"}'
  else printf '%s\n' '[WARN] LOGCAT_UNAVAILABLE'; fi
else printf '%s\n' '[WARN] LOGCAT_UNAVAILABLE'; fi
printf '\n%s\n' '=== Cooling readback (no control writes) ==='
# Exclude private identifiers and arbitrary logs. Pump speed/frequency values are
# commands returned by the driver, not tachometer or flow measurements.
emit cooling.fan.enable "$ROOT/kernel/fan/fan_enable"
emit cooling.fan.rpm "$ROOT/kernel/fan/fan_speed_count"
emit cooling.fan.level "$ROOT/kernel/fan/fan_speed_level"
emit cooling.pump.enable "$PROC/driver/micropump/enable"
emit cooling.pump.speed_command "$PROC/driver/micropump/speed"
emit cooling.pump.freq_command "$PROC/driver/micropump/freq"
emit cooling.battery_temp_deci_c "$ROOT/class/power_supply/battery/temp"
for n in fan_state_of_mode fan_state_of_manual liquid_cooling_main_switch liquid_cooling_off_on liquid_cooling_flow_speed_mode; do
  v=$(settings get system "$n" 2>/dev/null) || v=''
  case "$n:$v" in
    liquid_cooling_flow_speed_mode:fast|liquid_cooling_flow_speed_mode:mid|liquid_cooling_flow_speed_mode:low) ;;
    *) case "$v" in ''|*[!0-9-]*) v=unavailable;; esac;;
  esac
  printf 'cooling.preference.%s=%s\n' "$n" "$v"
done
sh "$MODDIR/native-preflight.sh" "$STOCK_CONFIG" "$ACTIVE_CONFIG"
mode_b=$(read_mode)
bind_b=$(hash_file "$PROFILE_DIR/gp_pkg_config")
printf 'mode.after=%s\nprofile_binding.after=%s\n' "$mode_b" "$bind_b"
if [ "$mode_a" = unavailable ] || [ "$mode_b" = unavailable ]; then echo 'sample.mode_binding=unknown'
elif [ "$mode_a" != "$mode_b" ] || [ "$bind_a" != "$bind_b" ]; then echo 'sample.mode_binding=changed_during_capture'
elif [ "$bind_a" = unavailable ]; then echo 'sample.mode_binding=mode_only'
else echo 'sample.mode_binding=unchanged_during_capture'; fi
printf '\n%s\n' 'SNAPSHOT_COMPLETE: read-only; no profile or clock writes'
