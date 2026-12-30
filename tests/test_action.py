from pathlib import Path
import json, os, subprocess, tempfile, unittest, zipfile
ROOT=Path(__file__).resolve().parents[1]
BASH=r"C:\Program Files\Git\bin\bash.exe" if os.name=="nt" else "bash"
class Action(unittest.TestCase):
 def run_action(self,unknown=False,tamper=False,stale=False,missing=False):
  row=json.loads((ROOT/'profiles/compatibility.json').read_text())['pairs'][0]
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   fixture=Path(d);mod=fixture/'module';mod.mkdir();sys=fixture/'sys';sys.mkdir()
   with zipfile.ZipFile(ROOT/'dist'/'REDMAGIC-ZPerf-Universal-v0.10-alpha8-OFFLINE.zip') as z:z.extractall(mod)
   (mod/'customize.sh').unlink()
   if not unknown or stale:(mod/'system.prop').write_text('ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled=true\n')
   if tamper:(mod/'frequency-table.sh').write_text('echo tampered\n')
   if not missing:
    cpu=sys/'devices/system/cpu/cpufreq/policy0';cpu.mkdir(parents=True);(cpu/'scaling_available_frequencies').write_text('300000 900000')
    gpu=sys/'class/kgsl/kgsl-3d0';gpu.mkdir(parents=True);(gpu/'gpu_available_frequencies').write_text('160000000 1200000000')
   env=dict(os.environ,MOCK_MODEL='NX819J' if unknown else row['model'],MOCK_BUILD=row['build'],MOCK_GA=row['apk'],MOCK_CUBE=row['cube'])
   mock=r"""getprop(){ case "$1" in ro.product.model) echo "$MOCK_MODEL";; ro.build.display.id) echo "$MOCK_BUILD";; ro.vendor.feature.zte_feature_zperf_cube_gpsetting_enabled) echo true;; esac; }
timeout(){ shift; "$@"; }
pm(){ echo 'package:/system/app/GameAssist/GameAssist.apk'; }
sha256sum(){ case "$1" in */GameAssist.apk) echo "$MOCK_GA  $1";; */cubeserver.jar) echo "$MOCK_CUBE  $1";; *) command sha256sum "$@";; esac; }
. "$0"
"""
   return subprocess.run([BASH,'-c',mock,(mod/'action.sh').relative_to(ROOT).as_posix(),sys.relative_to(ROOT).as_posix()],cwd=ROOT,env=env,text=True,encoding='utf-8',errors='replace',capture_output=True)
 def test_healthy(self):
  p=self.run_action();self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertIn('CPU_TABLE_AVAILABLE',p.stdout);self.assertIn('GPU_TABLE_AVAILABLE',p.stdout);self.assertIn('ERRORS=0 WARNINGS=0',p.stdout);self.assertIn('INSTALLER_HOOK_REMOVED',p.stdout)
 def test_inactive_unknown(self):
  p=self.run_action(unknown=True,missing=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertIn('COMPATIBILITY_UNKNOWN',p.stdout);self.assertIn('CPU_TABLE_UNAVAILABLE',p.stdout)
 def test_stale_flag(self):
  p=self.run_action(unknown=True,stale=True);self.assertNotEqual(p.returncode,0);self.assertIn('STALE_FLAG_CONFIGURATION',p.stdout)
 def test_tamper(self):
  p=self.run_action(tamper=True);self.assertNotEqual(p.returncode,0);self.assertIn('PACKAGE_INTEGRITY',p.stdout);self.assertNotIn('CPU_TABLE_AVAILABLE',p.stdout)
if __name__=='__main__':unittest.main(verbosity=2)
