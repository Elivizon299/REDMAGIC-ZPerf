import json, pathlib, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
MOD=ROOT/'module'
HEADER='kind\tpolicy\tcpu_ids\tunit\tsource\tchoices\thardware_min\thardware_max\teffective_min\teffective_max\tstatus'
CPU0='384000,537600,691200,787200,883200,998400,1113600,1228800,1324800,1440000,1555200,1670400,1785600,1900800,1996800,2112000,2227200,2361600,2496000,2611200,2745600,2899200,3033600,3187200,3302400,3398400,3513600,3628800'
CPU6='768000,883200,1017600,1132800,1267200,1382400,1497600,1632000,1747200,1862400,1977600,2112000,2227200,2438400,2668800,2880000,3129600,3398400,3648000,3763200,3859200,3974400,4070400,4185600,4262400,4339200,4396800'
GPU='160000000,191000000,222000000,282000000,342000000,382000000,422000000,461000000,500000000,539000000,578000000,646000000,726000000,826000000,902000000,967000000,1050000000,1200000000'
ROWS=[f'cpu\tpolicy0\t0,1,2,3,4,5\tkHz\tscaling_available_frequencies\t{CPU0}\t384000\t3628800\t787200\t3628800\tavailable',f'cpu\tpolicy6\t6,7\tkHz\tscaling_available_frequencies\t{CPU6}\t768000\t4608000\t883200\t4396800\tavailable',f'gpu\tkgsl-3d0\t-\tHz\tgpu_available_frequencies\t{GPU}\t-\t-\t-\t-\tavailable']
class HardwareProfile(unittest.TestCase):
 def export(self,rows=ROWS,header=HEADER):
  return subprocess.run(['awk','-f',str(MOD/'hardware-profile.awk')],input='\n'.join([header,*rows])+'\n',text=True,capture_output=True,check=False)
 def valid(self,rows=ROWS):
  r=self.export(rows);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
 def invalid(self,rows=ROWS,header=HEADER):
  r=self.export(rows,header);self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,'')
 def test_full_actual_capture(self):
  v=self.valid();self.assertTrue(v['complete']);self.assertEqual([p['step_count'] for p in v['policies']],[28,27,18]);self.assertEqual(v['native_integration'],'not_verified')
 def test_hardware_max_not_inserted(self):
  p=self.valid()['policies'][1];self.assertEqual(p['hardware_max_reported'],4608000);self.assertEqual(p['supported_max'],4396800);self.assertNotIn(4608000,p['supported_steps'])
 def test_exact_labels(self):
  p=self.valid()['policies'][0];self.assertEqual(p['display_mhz'][1],'537.6');self.assertEqual(p['display_mhz'][-1],'3628.8')
 def test_gpu_exact_units(self):
  p=self.valid()['policies'][2];self.assertEqual(p['unit'],'Hz');self.assertEqual(p['display_mhz'][-1],'1200');self.assertIsNone(p['effective_max_sample'])
 def test_missing_gpu(self):
  v=self.valid(ROWS[:2]);self.assertFalse(v['complete']);self.assertEqual(v['gpu_policies'],0)
 def test_unknown_cpu_steps(self):
  row=ROWS[1].replace(CPU6,'-').replace('available','unavailable_native_fallback');row=row.replace('scaling_unavailable_native_fallback_frequencies','scaling_available_frequencies')
  p=self.valid([ROWS[0],row,ROWS[2]]);self.assertFalse(p['complete']);self.assertEqual(p['policies'][1]['supported_steps'],[])
 def test_bad_header(self): self.invalid(header='configuration')
 def test_duplicate_policy(self): self.invalid([*ROWS,ROWS[0]])
 def test_overlap_cores(self): self.invalid([ROWS[0],ROWS[1].replace('6,7','5,7'),ROWS[2]])
 def test_noncanonical_cpu_id(self): self.invalid([ROWS[0].replace('0,1','00,1'),*ROWS[1:]])
 def test_invalid_unit(self): self.invalid([ROWS[0].replace('kHz','Hz'),*ROWS[1:]])
 def test_bad_gpu_hz(self): self.invalid([*ROWS[:2],ROWS[2].replace('160000000','160')])
 def test_unsorted(self): self.invalid([ROWS[0].replace('384000,537600','537600,384000'),*ROWS[1:]])
 def test_outside_driver_limit(self): self.invalid([ROWS[0].replace('3628800,','3628800,').replace('3513600,3628800','3513600,4000000'),*ROWS[1:]])
 def test_unknown_source(self): self.invalid([*ROWS[:2],ROWS[2].replace('gpu_available_frequencies','untrusted')])
 def test_empty(self): self.invalid([])
 def test_policy_limits_separate(self):
  p=self.valid([ROWS[0].replace('\t787200\t3628800\tavailable','\t3628800\t3628800\tavailable'),*ROWS[1:]])['policies'][0]
  self.assertEqual(p['effective_min_sample'],3628800);self.assertEqual(len(p['supported_steps']),28)
 def test_actual_shell_entrypoint(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d)
   for row in ROWS:
    k,p,c,u,src,steps,lo,hi,elo,ehi,st=row.split('\t')
    path=root/('devices/system/cpu/cpufreq/'+p if k=='cpu' else 'class/kgsl/'+p)
    path.mkdir(parents=True)
    for name,val in ({'related_cpus':c.replace(',',' '),'scaling_available_frequencies':steps.replace(',',' '),'cpuinfo_min_freq':lo,'cpuinfo_max_freq':hi,'scaling_min_freq':elo,'scaling_max_freq':ehi} if k=='cpu' else {'gpu_available_frequencies':steps.replace(',',' ')}).items():
     (path/name).write_text(val+'\n')
   before={p:p.read_bytes() for p in root.rglob('*') if p.is_file()}
   r=subprocess.run(['sh',str(MOD/'hardware-profile.sh'),d],text=True,capture_output=True)
   self.assertEqual(r.returncode,0,r.stderr);self.assertEqual([p['step_count'] for p in json.loads(r.stdout)['policies']],[28,27,18]);self.assertEqual(before,{p:p.read_bytes() for p in root.rglob('*') if p.is_file()})
if __name__=='__main__':unittest.main()
