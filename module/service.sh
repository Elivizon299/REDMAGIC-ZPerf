#!/system/bin/sh
MODDIR="${0%/*}"
[ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ] || exit 0
# No persistent polling daemon. Wait at most 40 seconds for stock boot.
n=0
while [ "$(getprop sys.boot_completed)" != 1 ] && [ "$n" -lt 20 ]; do
  [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ] || exit 0
  sleep 2
  n=$((n+1))
done
[ "$(getprop sys.boot_completed)" = 1 ] || exit 0
umask 077
[ ! -L "$MODDIR/frequency-table.tsv" ] || exit 0
tmp=$(mktemp "$MODDIR/frequency-table.XXXXXX") || exit 0
trap 'rm -f "$tmp"' EXIT HUP INT TERM
sh "$MODDIR/frequency-table.sh" "${1:-/sys}" > "$tmp" || exit 0
[ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ] || exit 0
chmod 0600 "$tmp" && mv -f "$tmp" "$MODDIR/frequency-table.tsv"
