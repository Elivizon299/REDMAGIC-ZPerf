from pathlib import Path
import os, subprocess, tempfile, unittest, zipfile
ROOT=Path(__file__).resolve().parents[1]
BASH=r'C:\Program Files\Git\bin\bash.exe' if os.name=='nt' else 'bash'
class Full(unittest.TestCase):
 def run_snapshot(self, fail=False):
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   p=Path(d); mod=p/'mod'; mod.mkdir(); sys=p/'sys'; cp=p/'cpuset'
   with zipfile.ZipFile(ROOT/'dist/REDMAGIC-ZPerf-Diagnostics-v0.10-alpha9-TEST.zip') as z: z.extractall(mod)
   (mod/'check-action.sh').write_text('echo CHECK_TEST\nexit '+('1' if fail else '0')+'\n',encoding='utf-8',newline='\n')
   cpu=sys/'devices/system/cpu/cpufreq/policy0';cpu.mkdir(parents=True);(cpu/'scaling_cur_freq').write_text('123456');(cpu/'scaling_governor').write_text('walt');(cpu/'walt').mkdir();(cpu/'walt/hispeed_load').write_text('90')
   bus=sys/'devices/system/cpu/bus_dcvs/DDR/qcom,memlat-ddr-gold';bus.mkdir(parents=True);(bus/'ipm_ceil').write_text('3000')
   profiles=p/'profiles';profiles.mkdir();(profiles/'gp_user3').write_bytes(b'PRIVATE_PROFILE_PAYLOAD');(profiles/'gp_user_invalid').write_bytes(b'OTHER');(profiles/'gp_pkg_config').write_bytes(b'BINDING_FIXTURE')
   (cp/'top-app').mkdir(parents=True);(cp/'top-app/cpus').write_text('0-7')
   for file in (cpu/'scaling_cur_freq',cp/'top-app/cpus'): assert file.exists()
   bin=p/'bin';bin.mkdir()
   log=bin/'logcat';log.write_text('#!/bin/sh\nprintf "%s\\n" "E/ZPerf(123): permission denied user=secret-123" "I/CubeServer(777): custom profile" "E/Unrelated(1): password=private"\n',encoding='utf-8',newline='\n')
   log.chmod(0o755)
   settings=bin/'settings';settings.write_text('#!/bin/sh\necho 5\n',encoding='utf-8',newline='\n');settings.chmod(0o755)
   script='export PATH="$1:$PATH"; sh "$2" "$3" "$4" "$3" "$5"'
   args=[x.relative_to(ROOT).as_posix() for x in (bin,mod/'full-diagnostics.sh',sys,cp,profiles)]
   return subprocess.run([BASH,'-c',script,'test',*args],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
 def test_snapshot(self):
  r=self.run_snapshot();self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('cpu.policy0.scaling_cur_freq=123456',r.stdout);self.assertIn('cpuset.top-app.cpus=0-7',r.stdout);self.assertIn('cpu.policy0.scaling_governor=walt',r.stdout);self.assertIn('cpu.policy0.walt.hispeed_load=90',r.stdout);self.assertIn('bus.DDR.qcom,memlat-ddr-gold.ipm_ceil=3000',r.stdout);self.assertIn('stored_profile.id=3 bytes=23',r.stdout);self.assertNotIn('PRIVATE_PROFILE_PAYLOAD',r.stdout);self.assertNotIn('BINDING_FIXTURE',r.stdout);self.assertIn('mode.before=5',r.stdout);self.assertIn('sample.mode_binding=unchanged_during_capture',r.stdout);self.assertRegex(r.stdout,r'stored_profile\.3\.sha256=[0-9a-f]{64}');self.assertNotIn('\\\\n=== Scheduler',r.stdout);self.assertIn('PROFILE_VALUES_UNAVAILABLE',r.stdout);self.assertIn('E ZPerf access_denied count=1',r.stdout);self.assertNotIn('secret-123',r.stdout);self.assertNotIn('password',r.stdout)
 def test_failed_base(self):
  r=self.run_snapshot(True);self.assertNotEqual(r.returncode,0);self.assertIn('BASE_VALIDATION_FAILED',r.stdout);self.assertNotIn('cpu.policy0',r.stdout)
 def test_real_probe_action(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   p=Path(d); mod=p/'mod'; mod.mkdir(); sys=p/'sys';sys.mkdir();bin=p/'bin';bin.mkdir()
   with zipfile.ZipFile(ROOT/'dist/REDMAGIC-ZPerf-Diagnostics-v0.10-alpha9-TEST.zip') as z:z.extractall(mod)
   (mod/'customize.sh').unlink()
   for name,body in [('getprop','echo unknown'),('pm','exit 1'),('logcat','exit 1')]:
    f=bin/name;f.write_text('#!/bin/sh\n'+body+'\n',encoding='utf-8',newline='\n');f.chmod(0o755)
   args=[x.relative_to(ROOT).as_posix() for x in (bin,mod/'action.sh',sys)]
   r=subprocess.run([BASH,'-c','export PATH="$1:$PATH"; sh "$2" "$3" "$3" "$3"','test',*args],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
   self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('INSTALLER_HOOK_REMOVED',r.stdout);self.assertIn('SNAPSHOT_COMPLETE',r.stdout)
 def test_zip_webui_and_no_boot_changes(self):
  with zipfile.ZipFile(ROOT/'dist/REDMAGIC-ZPerf-Diagnostics-v0.10-alpha9-TEST.zip') as z:
   self.assertIsNone(z.testzip());self.assertNotIn('service.sh',z.namelist());self.assertNotIn('system.prop',z.namelist());self.assertIn('webroot/app.js',z.namelist());self.assertIn(b'redmagic_zperf_diagnostics_test',z.read('webroot/app.js'));self.assertIn(b'webroot/app.js',z.read('integrity.sha256'))
if __name__=='__main__':unittest.main(verbosity=2)
