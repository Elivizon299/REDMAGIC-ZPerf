#!/system/bin/sh
# KernelSU/Magisk Action: verification only; no settings/clock/thermal writes.
MODDIR="${0%/*}"
errors=0; warnings=0
ok(){ printf '[PASS] %s\n' "$*"; }
warn(){ printf '[WARN] %s\n' "$*"; warnings=$((warnings+1)); }
err(){ printf '[ERROR] %s\n' "$*"; errors=$((errors+1)); }
printf '%s\n' '=== REDMAGIC ZPerf — диагностика ==='
if [ -e "$MODDIR/disable" ] || [ -e "$MODDIR/remove" ]; then warn 'MODULE_DISABLED: модуль выключен или ожидает удаления'; else ok 'MODULE_ENABLED'; fi
for name in sha256sum awk sort sed timeout sh; do
 command -v "$name" >/dev/null 2>&1 || err "MISSING_TOOL: $name"
done
if [ -r "$MODDIR/integrity.sha256" ]; then
 if (cd "$MODDIR" && sha256sum -c integrity.sha256); then ok 'PACKAGE_INTEGRITY'; else err 'PACKAGE_INTEGRITY: изменён или отсутствует файл'; fi
else err 'MISSING_MANIFEST: integrity.sha256'; fi
for name in compatibility.sh frequency-table.sh service.sh diagnostics.sh full-diagnostics.sh capture-job.sh action.sh; do
 if [ -r "$MODDIR/$name" ] && sh -n "$MODDIR/$name"; then ok "SCRIPT_SYNTAX: $name"; else err "SCRIPT_SYNTAX: $name"; fi
done
# customize.sh is an installer hook removed by KernelSU/other managers.
if [ -f "$MODDIR/customize.sh" ]; then
  if sh -n "$MODDIR/customize.sh"; then ok 'INSTALLER_SYNTAX_OPTIONAL'; else err 'INSTALLER_SYNTAX_OPTIONAL'; fi
else
  ok 'INSTALLER_HOOK_REMOVED: normal after installation'
fi
# Do not source or run code if integrity or syntax has failed.
if [ "$errors" -eq 0 ]; then
 . "$MODDIR/compatibility.sh"
 model=$(getprop ro.product.model); build=$(getprop ro.build.display.id)
 printf 'MODEL=%s\nBUILD=%s\n' "$model" "$build"
 ga=unavailable; cube=unavailable
 apk=$(active_apk) && ga=$(digest "$apk") || ga=unavailable
 cube=$(digest /system_ext/framework/cubeserver.jar) || cube=unavailable
 if [ "$ga" = unavailable ]; then warn 'ACTIVE_APK_UNREADABLE: GameAssist или split APK'; fi
 if [ "$cube" = unavailable ]; then warn 'CUBESERVER_UNREADABLE'; fi
 result=$(lookup_profile "$model" "$build" "$ga" "$cube" "$MODDIR/compatibility.tsv") || result=inactive
 if [ "$result" = native-flag-only ]; then
   ok 'COMPATIBILITY: точная изученная пара'
   if [ -r "$MODDIR/system.prop" ] && grep -qx 'ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled=true' "$MODDIR/system.prop"; then
     ok 'FLAG_CONFIGURATION'
     if [ "$(getprop ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled)" = true ]; then ok 'NATIVE_FLAG_ACTIVE'; else warn 'NATIVE_FLAG_NOT_ACTIVE: проверь после штатного Soft restart'; fi
   else err 'FLAG_CONFIGURATION_MISSING: активированная конфигурация не найдена'; fi
 else
   warn 'COMPATIBILITY_UNKNOWN: коррекция и штатный флаг не подтверждены'
   if [ -e "$MODDIR/system.prop" ]; then err 'STALE_FLAG_CONFIGURATION: версия изменилась, перед обновлением отключи модуль'; fi
 fi
 if table=$(sh "$MODDIR/frequency-table.sh" "${1:-/sys}"); then
   printf '%s\n' "$table"
   printf '%s\n' "$table" | awk -F '\t' '$1=="cpu"&&$11=="available"{n++}END{exit n?0:1}' && ok 'CPU_TABLE_AVAILABLE' || warn 'CPU_TABLE_UNAVAILABLE: использовать штатные значения'
   missing=$(printf '%s\n' "$table" | awk -F '\t' '$1=="cpu"&&$11!="available"{n++}END{print n+0}')
   [ "$missing" -eq 0 ] || warn "CPU_POLICY_FALLBACK: $missing"
   printf '%s\n' "$table" | awk -F '\t' '$1=="gpu"&&$11=="available"{n++}END{exit n?0:1}' && ok 'GPU_TABLE_AVAILABLE' || warn 'GPU_TABLE_UNAVAILABLE: использовать штатные значения'
 else err 'FREQUENCY_COLLECTOR_FAILED'; fi
else
 warn 'Проверка устройства пропущена из-за ошибок целостности или синтаксиса'
fi
printf '%s\n' '[INFO] Нативное меню и физическое действие всех ползунков требуют аппаратной проверки.'
printf 'RESULT: ERRORS=%s WARNINGS=%s\n' "$errors" "$warnings"
[ "$errors" -eq 0 ]
