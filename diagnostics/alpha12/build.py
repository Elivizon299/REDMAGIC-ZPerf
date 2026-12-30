from pathlib import Path
import hashlib, zipfile
root=Path(__file__).resolve().parent
mod=root/'module'; out=root/'dist'/'REDMAGIC-ZPerf-Diagnostics-v0.10-alpha12-TEST.zip'
files=['README.txt','action.sh','capture-job.sh','check-action.sh','compatibility.sh','compatibility.tsv','customize.sh','diagnostics.sh','frequency-table.sh','hardware-profile.sh','hardware-profile.awk','full-diagnostics.sh','integrated-diagnostics.sh','integration-check.awk','native-preflight.sh','module.prop','native-schema.json','webroot/app.js','webroot/index.html','webroot/style.css']
manifest=''.join(f'{hashlib.sha256((mod/name).read_bytes()).hexdigest()}  {name}\n' for name in files if name!='customize.sh')
(mod/'integrity.sha256').write_text(manifest,encoding='utf-8')
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name in sorted(files+['integrity.sha256']):
        info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));info.create_system=3;info.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
        z.writestr(info,(mod/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(out) as z: assert z.testzip() is None
print(out.name, out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())
