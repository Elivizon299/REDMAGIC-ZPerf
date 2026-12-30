from pathlib import Path
import json, subprocess, unittest, zipfile, tempfile, shutil, os
ROOT=Path(__file__).resolve().parents[1]
BASH=r'C:\Program Files\Git\bin\bash.exe' if os.name=='nt' else 'bash'
class Registry(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.rows=json.loads((ROOT/'profiles/compatibility.json').read_text())['pairs']
  cls.schema=json.loads((ROOT/'profiles/native-schema.json').read_text())
  cls.registry=ROOT/'tests/registry.tsv'
  cls.registry.write_text(''.join('\t'.join([r['model'],r['build'],r['apk'],r['cube'],'native-flag-only'])+'\n' for r in cls.rows),encoding='utf-8',newline='\n')
 def lookup(self,model,build,apk,cube):
  p=subprocess.run([BASH,'-c','. module/compatibility.sh; lookup_profile "$1" "$2" "$3" "$4" tests/registry.tsv','test',model,build,apk,cube],cwd=ROOT,capture_output=True,text=True)
  return p.returncode,p.stdout.strip()
 def test_all_audited(self):
  for r in self.rows:
   with self.subTest(build=r['build']):
    self.assertEqual(self.lookup(r['model'],r['build'],r['apk'],r['cube']),(0,'native-flag-only'))
 def test_reject_cases(self):
  r=self.rows[0]
  for args in [('NX819J',r['build'],r['apk'],r['cube']),('NX809S',r['build'],r['apk'],r['cube']),('NX809J','REDMAGICOS12.0.1_GB',r['apk'],r['cube']),(r['model'],r['build'],'0'*64,r['cube']),(r['model'],r['build'],r['apk'],'0'*64),(r['model'],r['build'],'unknown',r['cube']),(r['model'],r['build'],r['cube'],r['apk'])]:
   with self.subTest(args=args):self.assertNotEqual(self.lookup(*args)[0],0)
 def test_alias(self):
  r=self.rows[0];self.assertEqual(self.lookup(r['model'],r['build'].replace('REDMAGICOS','REDMAGICOS '),r['apk'],r['cube'])[0],0)
 def test_schema(self):
  self.assertEqual(len(self.schema['groups']),15)
  self.assertEqual(len(self.rows),57)
  self.assertEqual(len({(r['model'],r['build'],r['apk'],r['cube']) for r in self.rows}),57)
 def test_syntax(self):
  for f in ('module/compatibility.sh','module/customize.sh','module/diagnostics.sh','module/frequency-table.sh','module/service.sh','module/capture-job.sh','module/action.sh'):
   subprocess.run([BASH,'-n',f],cwd=ROOT,check=True)
 def install_fixture(self,row,model=None,build=None,cube=None,apk=None,split=False):
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   fixture=Path(d)
   for name in ('compatibility.sh','customize.sh','frequency-table.sh','service.sh','capture-job.sh','action.sh'):shutil.copyfile(ROOT/'module'/name,fixture/name)
   shutil.copyfile(self.registry,fixture/'compatibility.tsv')
   env=dict(os.environ,MOCK_MODEL=model or row['model'],MOCK_BUILD=build or row['build'],MOCK_GA=apk or row['apk'],MOCK_CUBE=cube or row['cube'],MOCK_SPLIT='1' if split else '0')
   # Exercise the actual installer entrypoint with fake Android commands only.
   mock=r'''
ui_print(){ printf '%s\\n' "$*"; }
abort(){ printf '%s\\n' "$*" >&2; exit 90; }
set_perm(){ return 0; }
getprop(){ case "$1" in ro.product.model) printf '%s\\n' "$MOCK_MODEL";; ro.build.display.id) printf '%s\\n' "$MOCK_BUILD";; esac; }
timeout(){ shift; "$@"; }
pm(){ printf '%s\\n' 'package:/system/app/GameAssist/GameAssist.apk'; if [ "$MOCK_SPLIT" = 1 ]; then printf '%s\\n' 'package:/system/app/GameAssist/split.apk'; fi; return 0; }
sha256sum(){ case "$1" in */GameAssist.apk) printf '%s  %s\\n' "$MOCK_GA" "$1";; */cubeserver.jar) printf '%s  %s\\n' "$MOCK_CUBE" "$1";; *) return 1;; esac; }
MODPATH="$1"
. "$MODPATH/customize.sh"
'''
   proc=subprocess.run([BASH,'-c',mock,'test',fixture.relative_to(ROOT).as_posix()],cwd=ROOT,env=env,text=True,capture_output=True)
   self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
   self.assertTrue((fixture/'skip_mount').exists())
   return (fixture/'system.prop').read_text() if (fixture/'system.prop').exists() else None
 def test_installer_known(self):
  for r in (self.rows[0],self.rows[-1]):
   self.assertEqual(self.install_fixture(r),'ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled=true\n')
 def test_installer_unknown(self):
  r=self.rows[0]
  for kw in ({'model':'NX809S'},{'build':'REDMAGICOS12.0.1_GB'},{'cube':'0'*64},{'apk':'0'*64},{'split':True}):
   with self.subTest(kw=kw): self.assertIsNone(self.install_fixture(r,**kw))
 def test_readonly_diagnostic(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   fake=Path(d); cpu=fake/'devices/system/cpu/cpufreq/policy7';cpu.mkdir(parents=True)
   (cpu/'scaling_available_frequencies').write_text('300000 900000 1200000')
   (cpu/'cpuinfo_max_freq').write_text('1200000')
   before={str(p):p.read_bytes() for p in fake.rglob('*') if p.is_file()}
   proc=subprocess.run([BASH,'module/diagnostics.sh',fake.relative_to(ROOT).as_posix()],cwd=ROOT,text=True,capture_output=True,check=True)
   self.assertIn('policy7.available_khz=300000 900000 1200000',proc.stdout)
   self.assertIn('gpu.max_pwrlevel=unavailable',proc.stdout)
   self.assertEqual(before,{str(p):p.read_bytes() for p in fake.rglob('*') if p.is_file()})
 def test_zip(self):
  z=ROOT/'dist'/'REDMAGIC-ZPerf-Universal-v0.10-alpha9-OFFLINE.zip'
  with zipfile.ZipFile(z) as f:
   self.assertIsNone(f.testzip());self.assertNotIn('system.prop',f.namelist()); self.assertEqual(len(f.read('compatibility.tsv').splitlines()),57)
if __name__=='__main__':unittest.main(verbosity=2)
