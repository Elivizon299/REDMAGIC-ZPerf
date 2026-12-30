import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from range_model import *

def table(*rows):return '\t'.join(HEADER)+'\n'+'\n'.join('\t'.join(r) for r in rows)+'\n'
def policy(steps='384000,1555200,3628800',status='available'):
 return parse_table(table(('cpu','policy0','0,1,2,3,4,5','kHz','scaling_available_frequencies',steps,'384000','3628800','787200','1555200',status)))[0]

class RangeModelTest(unittest.TestCase):
 def test_live_style_values_and_effective_cap(self):
  p=policy(); model=display_model(p); self.assertEqual(model['choices'][-1]['label'],'3628.8 MHz');self.assertEqual(model['effective_max_hz'],1555200000);self.assertEqual(len(model['choices']),3)
 def test_units_and_exact_decimal(self):
  self.assertEqual(as_hz('1555.2','MHz'),1555200000);self.assertEqual(as_hz('342','MHz'),342000000)
  with self.assertRaises(ValueError):as_hz('1555.2','unknown')
  with self.assertRaises(ValueError):as_hz('0.01','Hz')
 def test_missing_table(self):
  p=policy('-','unavailable_native_fallback');self.assertEqual(display_model(p)['choices'],[])
  self.assertEqual(reconcile(p,[{'token':'x','value':384,'unit':'MHz'}],confirmed_policy_mapping=True,confirmed_units=True)['decision'],'keep_native')
 def test_invalid_and_duplicate(self):
  for steps in ('384000,384000','1,384000','1555200,384000'):
   with self.subTest(steps=steps),self.assertRaises(ValueError):policy(steps)
 def test_no_unverified_mapping(self):
  opts=[{'token':'a','value':384,'unit':'MHz'}];self.assertEqual(reconcile(policy(),opts)['options'],opts)
 def test_exact_subset_preserves_native_token(self):
  opts=[{'token':'native0','value':384,'unit':'MHz'},{'token':'native1','value':'1555.2','unit':'MHz'},{'token':'notreal','value':4000,'unit':'MHz'}]
  r=reconcile(policy(),opts,confirmed_policy_mapping=True,confirmed_units=True)
  self.assertEqual([x['token'] for x in r['options']],['native0','native1']);self.assertEqual(r['hardware_only_hz'],[3628800000]);self.assertEqual(r['excluded_native_hz'],[4000000000]);self.assertEqual(r['options'][1]['display_label'],'1555.2 MHz')
 def test_no_overlap_falls_back(self):
  opts=[{'token':'a','value':100,'unit':'MHz'}];self.assertEqual(reconcile(policy(),opts,confirmed_policy_mapping=True,confirmed_units=True)['decision'],'keep_native')
 def test_duplicate_tokens_or_unknown_units(self):
  for opts in ([{'token':'a','value':384,'unit':'MHz'},{'token':'a','value':1555200,'unit':'kHz'}],[{'token':'a','value':384,'unit':'?'}]):
   self.assertEqual(reconcile(policy(),opts,confirmed_policy_mapping=True,confirmed_units=True)['decision'],'keep_native')
 def test_real_variant_independent_of_firmware(self):
  p=parse_table(table(('cpu','policy6','6,7','kHz','scaling_available_frequencies','768000,4396800','768000','4608000','883200','4396800','available'),('gpu','kgsl-3d0','-','Hz','gpu_available_frequencies','160000000,1300000000','-','-','-','-','available')))
  self.assertEqual(display_model(p[0])['choices'][-1]['label'],'4396.8 MHz');self.assertEqual(display_model(p[0])['hardware_max_hz'],4608000000);self.assertEqual(display_model(p[1])['choices'][-1]['label'],'1300 MHz')
if __name__=='__main__':unittest.main(verbosity=2)
