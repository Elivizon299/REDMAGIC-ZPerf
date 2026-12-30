#!/system/bin/sh
# Read-only gate. Stock protected config files are NEVER decoded, replaced or uploaded.
# No broadcast/provider calls. Discovery is metadata only; presence is not authorization.
STOCK=${1:-/system_ext/etc/cube}
ACTIVE=${2:-/data/system/cube}
export LC_ALL=C
soc=$(getprop ro.soc.model 2>/dev/null) || soc=''
case "$soc" in ''|*[!A-Za-z0-9_-]*) soc=unavailable;; esac
printf '\n%s\n' '=== Native integration preflight ==='
printf 'native.soc=%s\n' "$soc"
match=0; differs=0; missing=0
compare(){
  local rel="$1" a b
  if [ -r "$STOCK/$rel" ] && [ -f "$STOCK/$rel" ] && [ ! -L "$STOCK/$rel" ] && [ -r "$ACTIVE/$rel" ] && [ -f "$ACTIVE/$rel" ] && [ ! -L "$ACTIVE/$rel" ]; then
    a=$(sha256sum "$STOCK/$rel" 2>/dev/null) || a=''
    b=$(sha256sum "$ACTIVE/$rel" 2>/dev/null) || b=''
    a=${a%% *}; b=${b%% *}
    case "$a:$b" in *[!0-9a-f:]*) a='';b='';; esac
    if [ "${#a}" != 64 ] || [ "${#b}" != 64 ]; then missing=$((missing+1)); state=unavailable
    elif [ "$a" = "$b" ]; then match=$((match+1)); state=matches_stock
    else differs=$((differs+1)); state=differs_from_stock; fi
  else missing=$((missing+1)); state=unavailable; fi
  printf 'native.config.%s=%s\n' "$(printf '%s' "$rel" | tr / .)" "$state"
}
for f in gp_disp_name gp_disp_path gp_default gp_pkg_config; do compare "$f"; done
if [ "$soc" != unavailable ] && [ ! -L "$STOCK/$soc" ] && [ ! -L "$ACTIVE/$soc" ]; then
  for f in gp_disp_name gp_disp_path gp_default; do compare "$soc/$f"; done
else missing=$((missing+3)); fi
printf 'native.config.matches=%s\nnative.config.differs=%s\nnative.config.unavailable=%s\n' "$match" "$differs" "$missing"
# Do not call content providers or send any reload broadcast. Scan only package metadata.
provider=unavailable
if command -v dumpsys >/dev/null 2>&1; then
  metadata=$(timeout 8 dumpsys package providers 2>/dev/null); rc=$?
  if [ "$rc" -eq 0 ] && [ -n "$metadata" ]; then
    if printf '%s\n' "$metadata" | grep -Fq 'nubia.healthy.config_mgr.provider'; then provider=detected_metadata_only
    else provider=not_detected_in_provider_listing; fi
  fi
fi
printf 'native.oem_provider=%s\n' "$provider"
printf '%s\n' 'native.update_authorization=unverified' 'native.update_action=not_attempted' 'NATIVE_INTEGRATION_GATE=BLOCKED_NO_VERIFIED_STOCK_UPDATE_ROUTE'
