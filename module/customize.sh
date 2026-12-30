#!/system/bin/sh
# This candidate only enables the native flag for exact compatible pairs.
# Never changes profiles, settings, clocks, temperatures or resource overlays.
[ -n "$MODPATH" ] || abort "Missing module path"
touch "$MODPATH/skip_mount" || abort "Cannot disable overlay mount"
. "$MODPATH/compatibility.sh" || abort "Compatibility helper missing"
model=$(getprop ro.product.model)
build=$(getprop ro.build.display.id)
ga=unavailable
cube=unavailable
path=$(active_apk) && ga=$(digest "$path") || ga=unavailable
cube=$(digest /system_ext/framework/cubeserver.jar) || cube=unavailable
policy=$(lookup_profile "$model" "$build" "$ga" "$cube" "$MODPATH/compatibility.tsv") || policy=inactive
ui_print "- Device: $model $build"
if [ "$policy" = "native-flag-only" ]; then
  printf '%s\n' 'ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled=true' > "$MODPATH/system.prop" || abort "Cannot prepare native feature flag"
  ui_print "- Compatible audited components: native Custom flag only"
  ui_print "- Stock profile limits remain controlled by CubeServer"
  ui_print "- Select normal mode before testing; Soft restart manually"
else
  rm -f "$MODPATH/system.prop" || abort "Cannot leave unsupported module inactive"
  ui_print "- Warning: unsupported or unverified component pair; installed INACTIVE"
  ui_print "- No flag, overlay or profile changes; no restart needed"
fi
set_perm "$MODPATH/compatibility.sh" 0 0 0644 || abort "Helper permission failed"
set_perm "$MODPATH/compatibility.tsv" 0 0 0644 || abort "Registry permission failed"

set_perm "$MODPATH/frequency-table.sh" 0 0 0755 || abort "Frequency collector permission failed"
set_perm "$MODPATH/service.sh" 0 0 0755 || abort "Service permission failed"

set_perm "$MODPATH/action.sh" 0 0 0755 || abort "Action permission failed"

set_perm "$MODPATH/full-diagnostics.sh" 0 0 0755 || abort "Full diagnostics permission failed"

set_perm "$MODPATH/capture-job.sh" 0 0 0755 || abort "Capture job permission failed"
