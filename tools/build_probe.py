from pathlib import Path
import hashlib, zipfile
ROOT=Path(__file__).resolve().parents[1]
def build_probe():
 src=ROOT/'dist/REDMAGIC-ZPerf-Universal-v0.10-alpha9-OFFLINE.zip'
 with zipfile.ZipFile(src) as z:
  assert z.testzip() is None
  payload={n:z.read(n) for n in ('compatibility.sh','compatibility.tsv','frequency-table.sh','diagnostics.sh','native-schema.json','full-diagnostics.sh','capture-job.sh','webroot/index.html','webroot/style.css','webroot/app.js')}
  action=z.read('action.sh').decode('utf-8')
 payload['webroot/app.js']=payload['webroot/app.js'].replace(b'redmagic_zperf_custommode_boot',b'redmagic_zperf_diagnostics_test')
 start=action.index(' if [ "$result" = native-flag-only ]; then')
 end=action.index(' if table=$(sh',start)
 action=action[:start]+""" if [ "$result" = native-flag-only ]; then
   ok 'COMPATIBILITY: exact audited pair'
 else
   warn 'COMPATIBILITY_UNKNOWN: pair not verified'
 fi
 printf 'NATIVE_FLAG_CURRENT=%s\n' "$(getprop ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled)"
 printf '%s\n' '[INFO] Probe does not alter the flag.'
"""+action[end:]
 action=action.replace('compatibility.sh frequency-table.sh service.sh diagnostics.sh full-diagnostics.sh capture-job.sh action.sh','compatibility.sh frequency-table.sh diagnostics.sh full-diagnostics.sh capture-job.sh check-action.sh action.sh')
 payload['check-action.sh']=action.encode()
 payload['action.sh']=b'#!/system/bin/sh\nMODDIR="${0%/*}"\n(cd "$MODDIR" && sha256sum -c integrity.sha256) || exit 1\nexec sh "$MODDIR/full-diagnostics.sh" "$@"\n'
 payload['module.prop']=b'id=redmagic_zperf_diagnostics_test\nname=REDMAGIC ZPerf Diagnostics\nversion=0.10-alpha9-probe\nversionCode=7\nauthor=Valera\ndescription=Separate read-only test, compatible with install hook removal.\n'
 payload['customize.sh']=b'#!/system/bin/sh\n[ -n "$MODPATH" ] || abort "No module path"\ntouch "$MODPATH/skip_mount" || abort "Cannot disable overlay"\nfor f in action.sh check-action.sh frequency-table.sh diagnostics.sh full-diagnostics.sh capture-job.sh; do set_perm "$MODPATH/$f" 0 0 0755 || abort "Permission failed: $f"; done\nui_print "- Separate read-only diagnostics; open WebUI or use Action."\n'
 payload['README.txt']=b'Install next to existing ZPerf. Press Action. No profile or hardware changes. customize.sh is normally removed by KernelSU; runtime checks intentionally exclude it.\n'
 manifest=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(payload.items()) if k!='customize.sh').encode()
 out=ROOT/'dist/REDMAGIC-ZPerf-Diagnostics-v0.10-alpha9-TEST.zip'
 with zipfile.ZipFile(out,'w') as z:
  for n,b in sorted({**payload,'integrity.sha256':manifest}.items()):
   info=zipfile.ZipInfo(n,(2026,1,1,0,0,0));info.create_system=3;info.external_attr=(0o100755 if n.endswith('.sh') else 0o100644)<<16;info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None
  assert not {'system.prop','service.sh','post-fs-data.sh'}&set(z.namelist())
 print(out.name,hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
if __name__=='__main__':build_probe()
