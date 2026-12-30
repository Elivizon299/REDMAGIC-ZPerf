#!/system/bin/sh
[ -n "$MODPATH" ] || abort "No module path"
touch "$MODPATH/skip_mount" || abort "Cannot disable overlay"
for f in action.sh check-action.sh frequency-table.sh hardware-profile.sh diagnostics.sh full-diagnostics.sh integrated-diagnostics.sh native-preflight.sh capture-job.sh; do set_perm "$MODPATH/$f" 0 0 0755 || abort "Permission failed: $f"; done
ui_print "- Separate read-only diagnostics; open WebUI or use Action."
