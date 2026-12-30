from pathlib import Path
import json, zipfile, hashlib
ROOT=Path(__file__).resolve().parents[1]
def build():
 data=json.loads((ROOT/'profiles/compatibility.json').read_text(encoding='utf-8'))
 rows=data['pairs']
 registry=''.join('\t'.join([r['model'],r['build'],r['apk'],r['cube'],'native-flag-only'])+'\n' for r in rows)
 out=ROOT/'dist'/'REDMAGIC-ZPerf-Universal-v0.10-alpha6-OFFLINE.zip'
 out.parent.mkdir(exist_ok=True)
 def entry(z,name,data):
  info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));info.create_system=3
  info.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
  info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,data)
 payload={p.relative_to(ROOT/'module').as_posix():p.read_bytes() for p in sorted((ROOT/'module').rglob('*')) if p.is_file()}
 payload['compatibility.tsv']=registry.encode('utf-8')
 payload['native-schema.json']=(ROOT/'profiles/native-schema.json').read_bytes()
 manifest=''.join(hashlib.sha256(content).hexdigest()+'  '+name+'\n' for name,content in sorted(payload.items()) if name!='customize.sh')
 with zipfile.ZipFile(out,'w') as z:
  for name,content in sorted(payload.items()):entry(z,name,content)
  entry(z,'integrity.sha256',manifest.encode('ascii'))
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None
  assert 'system.prop' not in z.namelist()
  assert len(z.read('compatibility.tsv').splitlines())==len(rows)
  for name,content in payload.items(): assert z.read(name)==content
 print(out.name,hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
 return out
if __name__=='__main__':build()
