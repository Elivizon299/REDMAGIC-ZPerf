#!/system/bin/sh
MODDIR="${0%/*}"
(cd "$MODDIR" && sha256sum -c integrity.sha256) || exit 1
exec sh "$MODDIR/integrated-diagnostics.sh" "$@"
