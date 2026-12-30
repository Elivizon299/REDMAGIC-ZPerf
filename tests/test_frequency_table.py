from pathlib import Path
import csv, io, os, subprocess, tempfile, unittest, shutil
ROOT=Path(__file__).resolve().parents[1]
BASH=r"C:\Program Files\Git\bin\bash.exe" if os.name=="nt" else "bash"
class FrequencyTable(unittest.TestCase):
 def fixture(self,files):
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   fake=Path(d)
   for name,value in files.items():
    p=fake/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value,encoding='utf-8')
   before={str(x):x.read_bytes() for x in fake.rglob('*') if x.is_file()}
   run=subprocess.run([BASH,'module/frequency-table.sh',fake.relative_to(ROOT).as_posix()],cwd=ROOT,check=True,capture_output=True,text=True)
   self.assertEqual(before,{str(x):x.read_bytes() for x in fake.rglob('*') if x.is_file()})
   return list(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'))
 def test_two_clusters_and_dynamic_caps(self):
  p='devices/system/cpu/cpufreq/'
  d={p+'policy0/related_cpus':'0 1 2 3 4 5',p+'policy0/scaling_available_frequencies':'2496000 384000 1555200 384000',p+'policy0/cpuinfo_min_freq':'384000',p+'policy0/cpuinfo_max_freq':'2496000',p+'policy0/scaling_max_freq':'1555200',p+'policy6/related_cpus':'6 7',p+'policy6/scaling_available_frequencies':'614400 2438400 4608000',p+'policy6/cpuinfo_min_freq':'614400',p+'policy6/cpuinfo_max_freq':'4608000'}
  a,b=self.fixture(d);self.assertEqual(a['cpu_ids'],'0,1,2,3,4,5');self.assertEqual(a['choices'],'384000,1555200,2496000');self.assertEqual(a['effective_max'],'1555200');self.assertEqual(b['choices'],'614400,2438400,4608000');self.assertEqual(b['unit'],'kHz')
  d[p+'policy6/scaling_available_frequencies']='614400 2438400 4736000';d[p+'policy6/cpuinfo_max_freq']='4736000'
  self.assertEqual(self.fixture(d)[1]['choices'],'614400,2438400,4736000')
 def test_missing_table_does_not_invent(self):
  p='devices/system/cpu/cpufreq/policy0/'
  a=self.fixture({p+'cpuinfo_min_freq':'1000',p+'cpuinfo_max_freq':'2000'})[0];self.assertEqual(a['choices'],'-');self.assertEqual(a['status'],'unavailable_native_fallback')
 def test_bad_inconsistent_tables(self):
  p='devices/system/cpu/cpufreq/policy1/'
  for steps in ('1000 bad 2000','0 2000','1000 3000','2000 -1',''):
   with self.subTest(steps=steps):
    a=self.fixture({p+'scaling_available_frequencies':steps,p+'cpuinfo_min_freq':'1000',p+'cpuinfo_max_freq':'2000'})[0];self.assertEqual(a['choices'],'-')
 def test_gpu_Hz(self):
  p='class/kgsl/kgsl-3d0/'
  a=self.fixture({p+'gpu_available_frequencies':'1200000000 342000000 160000000',p+'devfreq/max_freq':'342000000'})[0]
  self.assertEqual(a['choices'],'160000000,342000000,1200000000');self.assertEqual(a['unit'],'Hz');self.assertEqual(a['effective_max'],'342000000')
 def test_gpu_devfreq_and_units(self):
  p='class/kgsl/kgsl-3d0/'
  a=self.fixture({p+'gpu_available_frequencies':'160 342 1300',p+'devfreq/available_frequencies':'160000000 1300000000'})[0];self.assertEqual(a['choices'],'160000000,1300000000');self.assertEqual(a['source'],'devfreq/available_frequencies')
  a=self.fixture({p+'gpu_available_frequencies':'160 342 1300'})[0];self.assertEqual(a['choices'],'-')
 def test_service_atomic_and_disabled(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tests') as d:
   fake=Path(d);mod=fake/'module';mod.mkdir();sys=fake/'sys';sys.mkdir()
   for name in ('service.sh','frequency-table.sh'):shutil.copyfile(ROOT/'module'/name,mod/name)
   cpu=sys/'devices/system/cpu/cpufreq/policy0';cpu.mkdir(parents=True);(cpu/'scaling_available_frequencies').write_text('400000 1000000')
   test='getprop(){ echo 1; }; . "$0"'
   args=[BASH,'-c',test,(mod/'service.sh').relative_to(ROOT).as_posix(),sys.relative_to(ROOT).as_posix()]
   subprocess.run(args,cwd=ROOT,check=True)
   cache=mod/'frequency-table.tsv';self.assertIn('400000,1000000',cache.read_text())
   self.assertEqual([cache.name],[x.name for x in mod.glob('frequency-table.*') if x.is_file() and x.name!='frequency-table.sh'])
   (mod/'disable').touch();(cpu/'scaling_available_frequencies').write_text('400000 1200000')
   subprocess.run(args,cwd=ROOT,check=True);self.assertIn('400000,1000000',cache.read_text());self.assertNotIn('1200000',cache.read_text())
if __name__=='__main__':unittest.main(verbosity=2)
