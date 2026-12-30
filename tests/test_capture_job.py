from pathlib import Path
import tempfile, subprocess, time, os, shutil, hashlib, unittest
ROOT=Path(__file__).resolve().parents[1]
BASH=r'C:\Program Files\Git\bin\bash.exe' if os.name=='nt' else 'bash'
class Jobs(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'tests')
  self.p=Path(self.tmp.name);self.mod=self.p/'mod';self.mod.mkdir();self.bin=self.p/'bin';self.bin.mkdir()
  shutil.copyfile(ROOT/'module/capture-job.sh',self.mod/'capture-job.sh')
  # POSIX shim only on Windows where setsid is absent; on Linux use real setsid.
  if os.name=='nt':
   s=self.bin/'setsid';s.write_text('#!/bin/sh\nexec "$@"\n',encoding='utf8',newline='\n');s.chmod(0o755)
  self.fixture('echo report_A\nsleep 1\nexit 0\n')
 def tearDown(self):self.tmp.cleanup()
 def fixture(self,body):
  f=self.mod/'full-diagnostics.sh';f.write_text('#!/bin/sh\n'+body,encoding='utf8',newline='\n')
  sums=''.join(hashlib.sha256((self.mod/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ('capture-job.sh','full-diagnostics.sh'))
  (self.mod/'integrity.sha256').write_text(sums,encoding='utf8',newline='\n')
 def runjob(self,*args):
  rel=self.mod.relative_to(ROOT).as_posix();b=self.bin.relative_to(ROOT).as_posix()
  return subprocess.run([BASH,'-c','export PATH="$1:$PATH"; shift; exec sh "$@"','job',b,rel+'/capture-job.sh',*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=10)
 def waitstate(self,expected,seconds=8):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   state=self.runjob('status').stdout.strip()
   if state==expected:return
   time.sleep(.25)
  self.fail(f'expected {expected}, got {state}')
 def test_detached_roundtrip_and_double_start(self):
  self.assertEqual(self.runjob('start',0).stdout.strip(),'STARTED')
  self.assertIn(self.runjob('start',0).stdout.strip(),('RUNNING','PENDING'))
  self.waitstate('READY_A');self.assertIn('report_A',self.runjob('current').stdout)
  self.fixture('echo report_B\nexit 0\n')
  self.assertEqual(self.runjob('start',0).stdout.strip(),'STARTED')
  self.waitstate('READY_AB');self.assertIn('report_A',self.runjob('previous').stdout);self.assertIn('report_B',self.runjob('current').stdout)
  self.assertEqual(self.runjob('clear').stdout.strip(),'EMPTY')
 def test_delay_and_reopen(self):
  self.assertEqual(self.runjob('start',12).stdout.strip(),'STARTED')
  self.assertEqual(self.runjob('status').stdout.strip(),'RUNNING')
  self.assertNotEqual(self.runjob('current').returncode,0)
  self.waitstate('READY_A',18)
 def test_failure_no_history_rotate(self):
  self.assertEqual(self.runjob('start',0).stdout.strip(),'STARTED');self.waitstate('READY_A')
  self.fixture('echo failure\nexit 3\n')
  self.assertEqual(self.runjob('start',0).stdout.strip(),'STARTED');self.waitstate('ERROR')
  self.assertIn('EXIT=3',self.runjob('error').stdout);self.assertIn('report_A',self.runjob('current').stdout)
 def test_tamper_disabled_and_bad_delay(self):
  self.assertNotEqual(self.runjob('start',1).returncode,0)
  (self.mod/'disable').touch();self.assertNotEqual(self.runjob('start',0).returncode,0);(self.mod/'disable').unlink()
  (self.mod/'full-diagnostics.sh').write_text('tampered')
  self.assertNotEqual(self.runjob('start',0).returncode,0)
 def test_stale_lock_clear(self):
  lock=self.mod/'.diagnostic-cache/lock';lock.mkdir(parents=True);(lock/'token').write_text('1.1\n');(lock/'time').write_text('1\n')
  self.assertEqual(self.runjob('status').stdout.strip(),'STALE')
  self.assertEqual(self.runjob('clear').stdout.strip(),'EMPTY')
if __name__=='__main__':unittest.main(verbosity=2)
