#!/system/bin/sh
# Read-only hardware capability export. No native profile, mount or hardware writes.
case "$0" in */*) MODDIR=${0%/*};; *) MODDIR=.;; esac
root="${1:-/sys}"
export LC_ALL=C
sh "$MODDIR/frequency-table.sh" "$root" | awk -f "$MODDIR/hardware-profile.awk"
