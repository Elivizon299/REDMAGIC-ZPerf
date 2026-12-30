#!/system/bin/sh
# User-started, time-bounded capture. No device setting writes; private local cache only.
MODDIR=${0%/*}
CACHE="$MODDIR/.diagnostic-cache"
LOCK="$CACHE/lock"
umask 077
valid_token(){ case "$1" in ''|*[!0-9.-]*) return 1;; esac; }
valid_delay(){ [ "$1" = 0 ] || [ "$1" = 12 ]; }
active(){ [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ]; }
verify(){ (cd "$MODDIR" && sha256sum -c integrity.sha256 >/dev/null); }
private_cache(){
 [ ! -L "$CACHE" ] || return 1
 mkdir -p "$CACHE" || return 1
 chmod 700 "$CACHE" || return 1
}
status(){
 if [ -d "$LOCK" ]; then
  started=$(cat "$LOCK/time" 2>/dev/null)
  case "$started" in ''|*[!0-9]*) started=$(stat -c %Y "$LOCK" 2>/dev/null);; esac
  case "$started" in ''|*[!0-9]*) echo PENDING;return;; esac
  now=$(date +%s)
  if [ "$((now-started))" -gt 120 ]; then echo STALE; else echo RUNNING; fi
 elif [ -f "$CACHE/error.txt" ]; then echo ERROR
 elif [ -f "$CACHE/current.txt" ] && [ -f "$CACHE/previous.txt" ]; then echo READY_AB
 elif [ -f "$CACHE/current.txt" ]; then echo READY_A
 else echo EMPTY
 fi
}
release(){
 [ "$(cat "$LOCK/token" 2>/dev/null)" = "$1" ] || return 1
 rm -f "$LOCK/token" "$LOCK/time"
 rmdir "$LOCK" 2>/dev/null
}
start(){
 valid_delay "$1" && active && verify && private_cache || return 1
 command -v setsid >/dev/null 2>&1 && command -v nohup >/dev/null 2>&1 && command -v timeout >/dev/null 2>&1 || return 1
 if ! mkdir "$LOCK" 2>/dev/null; then status;return 0;fi
 token="$(date +%s).$$"
 printf '%s\n' "$token" > "$LOCK/token" || return 1
 date +%s > "$LOCK/time" || { release "$token";return 1; }
 rm -f "$CACHE/error.txt"
 # Detached session, all descriptors redirected: no WebUI callback held open.
 nohup setsid sh "$MODDIR/capture-job.sh" worker "$token" "$1" </dev/null >/dev/null 2>&1 &
 echo STARTED
}
worker(){
 token="$1";d="$2"
 valid_token "$token" && valid_delay "$d" || return 1
 [ "$(cat "$LOCK/token" 2>/dev/null)" = "$token" ] || return 1
 tmp="$CACHE/result.$token.tmp"
 trap 'rm -f "$tmp"; release "$token" || true' EXIT
 trap 'exit 1' INT TERM HUP
 sleep "$d"
 if ! active || ! verify; then printf '%s\n' '[ERROR] MODULE_DISABLED_OR_INVALID' > "$CACHE/error.txt"; return 1;fi
 timeout 45 sh "$MODDIR/integrated-diagnostics.sh" > "$tmp" 2>&1
 rc=$?
 [ "$(cat "$LOCK/token" 2>/dev/null)" = "$token" ] || return 1
 printf '\nEXIT=%s\n' "$rc" >> "$tmp"
 if [ "$rc" -eq 0 ]; then
  if [ -f "$CACHE/current.txt" ]; then mv -f "$CACHE/current.txt" "$CACHE/previous.txt" || return 1;fi
  mv -f "$tmp" "$CACHE/current.txt" || return 1
 else
  mv -f "$tmp" "$CACHE/error.txt" || return 1
 fi
 return "$rc"
}
clear(){
 s=$(status)
 case "$s" in PENDING|RUNNING) echo "$s";return 0;; STALE) 
   # A bounded job has expired; invalidate its token. A subsequent worker cannot start.
   token=$(cat "$LOCK/token" 2>/dev/null); valid_token "$token" && release "$token" || return 1;;
 esac
 rm -f "$CACHE/current.txt" "$CACHE/previous.txt" "$CACHE/error.txt"
 echo EMPTY
}
case "${1:-}" in
 start) start "${2:-}";;
 worker) worker "${2:-}" "${3:-}";;
 status) status;;
 current|previous|error) case "$(status)" in RUNNING|PENDING|STALE) exit 2;; esac; cat "$CACHE/$1.txt";;
 clear) private_cache && clear;;
 *) exit 2;;
esac
