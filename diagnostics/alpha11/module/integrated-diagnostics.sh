#!/system/bin/sh
# Single bounded entry point for a complete read-only snapshot and audit.
MODDIR=${0%/*}
(cd "$MODDIR" && sha256sum -c integrity.sha256 >/dev/null) || exit 1
snapshot=$(sh "$MODDIR/full-diagnostics.sh" "$@" 2>&1)
rc=$?
printf '%s\n' "$snapshot"
[ "$rc" -eq 0 ] || exit "$rc"
printf '\n%s\n' "$snapshot" | awk -f "$MODDIR/integration-check.awk"
