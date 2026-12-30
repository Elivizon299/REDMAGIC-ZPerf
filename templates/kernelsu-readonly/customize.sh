#!/system/bin/sh
# Installation changes only this template's own metadata.
[ -n "$MODPATH" ] || abort "Missing module path"
touch "$MODPATH/skip_mount" || abort "Cannot disable mounting"
ui_print "- Offline template. No native changes or automatic updates."
