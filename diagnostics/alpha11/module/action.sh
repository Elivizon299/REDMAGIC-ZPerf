#!/system/bin/sh
case "$0" in */*) MODDIR=${0%/*};; *) MODDIR=.;; esac
(cd "$MODDIR" && sha256sum -c integrity.sha256) || exit 1
exec sh "$MODDIR/integrated-diagnostics.sh" "$@"
