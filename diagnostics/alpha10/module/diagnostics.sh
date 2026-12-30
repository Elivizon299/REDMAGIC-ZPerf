#!/system/bin/sh
# Read-only capabilities inspection. Does not write settings or hardware nodes.
# Optional test root is used for fixtures; on-device default is /sys.
root="${1:-/sys}"
emit() {
  local label="$1" file="$2" val
  if [ -r "$file" ]; then
    val=$(cat "$file" 2>/dev/null) || val=unavailable
    printf '%s=%s\n' "$label" "$val"
  else
    printf '%s=unavailable\n' "$label"
  fi
}
for policy in "$root"/devices/system/cpu/cpufreq/policy*; do
  [ -d "$policy" ] || continue
  name="${policy##*/}"
  emit "$name.related_cpus" "$policy/related_cpus"
  emit "$name.available_khz" "$policy/scaling_available_frequencies"
  emit "$name.hardware_min_khz" "$policy/cpuinfo_min_freq"
  emit "$name.hardware_max_khz" "$policy/cpuinfo_max_freq"
  emit "$name.effective_min_khz" "$policy/scaling_min_freq"
  emit "$name.effective_max_khz" "$policy/scaling_max_freq"
done
gpu="$root/class/kgsl/kgsl-3d0"
for name in gpu_available_frequencies min_clock_mhz max_clock_mhz min_pwrlevel max_pwrlevel idle_timer; do
  emit "gpu.$name" "$gpu/$name"
done
