#!/system/bin/sh
# Pure match function. Installation remains nonblocking for unsupported firmware.
normalize_build() { printf '%s\n' "$1" | sed 's/^REDMAGICOS /REDMAGICOS/'; }
lookup_profile() {
  local model="$1" build="$2" ga="$3" cube="$4" table="$5"
  build=$(normalize_build "$build") || return 1
  case "$model" in NX809J|NX809S) ;; *) return 1;; esac
  case "$ga:$cube" in *[!0-9a-f:]*) return 1;; esac
  [ "${#ga}" -eq 64 ] && [ "${#cube}" -eq 64 ] || return 1
  # Exact pair + build. NX809S is not assumed compatible by model alone.
  awk -F '\t' -v m="$model" -v b="$build" -v a="$ga" -v c="$cube" '
  $1==m && $2==b && $3==a && $4==c {n++; p=$5}
  END {if(n==1){print p;exit 0}exit 1}' "$table"
}
active_apk() {
  local paths
  paths=$(timeout 5 pm path --user 0 cn.nubia.gameassist 2>/dev/null) || return 1
  printf '%s\n' "$paths" | awk 'NR==1 && /^package:\//{p=substr($0,9)} END{if(NR==1 && p!="")print p;else exit 1}'
}
digest() {
  local out
  out=$(sha256sum "$1" 2>/dev/null) || return 1
  printf '%s\n' "${out%% *}"
}
