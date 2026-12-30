import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import test_hardware_profile
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"tools/hardware_xml.py"
spec=importlib.util.spec_from_file_location("hardware_xml",SCRIPT)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
TEMPLATE=(ROOT/"tools/hardware-report-template.xml").read_bytes()

def profile():
    # Exercise the actual Alpha12 generator using its existing captured fixture.
    return test_hardware_profile.HardwareProfile().valid()

class HardwareXml(unittest.TestCase):
    def test_actual_generator(self):
        root=ET.fromstring(mod.generate(TEMPLATE,profile()))
        self.assertEqual(root.tag,"zperf-hardware-report")
        self.assertEqual(root.find("hardware").get("known-cpu-count"),"8")
        self.assertEqual([len(x.findall("step")) for x in root.findall("hardware/policy")],[28,27,18])
        self.assertEqual([x.findall("step")[-1].get("mhz") for x in root.findall("hardware/policy")],
                         ["3628.8","4396.8","1200"])
        self.assertIsNotNone(root.find("note"))
    def test_three_policies(self):
        p=profile();extra=copy.deepcopy(p["policies"][0]);extra["policy"]="policy8";extra["cpu_ids"]=[8,9]
        p["policies"].insert(2,extra);p["cpu_policies"]=3
        h=ET.fromstring(mod.generate(TEMPLATE,p)).find("hardware")
        self.assertEqual((h.get("cpu-policy-count"),h.get("known-cpu-count")),("3","10"))
    def test_no_vendor_format(self):
        with self.assertRaises(ValueError):mod.generate(b"<xml/>",profile())
    def test_dtd(self):
        with self.assertRaises(ValueError):mod.generate(b"<!DOCTYPE xml>"+TEMPLATE,profile())
    def test_duplicate_hardware(self):
        with self.assertRaises(ValueError):
            mod.generate(b'<zperf-hardware-report schema="zperf.hardware-report.v1"><hardware/><hardware/></zperf-hardware-report>',profile())
    def test_replace_existing(self):
        out=mod.generate(TEMPLATE,profile());out2=mod.generate(out,profile())
        self.assertEqual(out,out2)
    def test_duplicate_cpu(self):
        p=profile();p["policies"][1]["cpu_ids"]=[0,7]
        with self.assertRaises(ValueError):mod.generate(TEMPLATE,p)
    def test_bad_step_count(self):
        p=profile();p["policies"][0]["step_count"]=1
        with self.assertRaises(ValueError):mod.generate(TEMPLATE,p)
    def test_unsorted(self):
        p=profile();p["policies"][0]["supported_steps"].reverse()
        with self.assertRaises(ValueError):mod.generate(TEMPLATE,p)
    def test_unknown(self):
        p=profile();p["policies"][0]["supported_steps"]=[];p["policies"][0]["step_count"]=0;p["policies"][0]["status"]="unavailable_native_fallback"
        h=ET.fromstring(mod.generate(TEMPLATE,p)).find("hardware/policy")
        self.assertEqual(h.get("status"),"unavailable");self.assertEqual(h.findall("step"),[])
    def test_cli_and_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,c=[Path(tmp)/name for name in ("template.xml","report.xml","hardware.json")]
            a.write_bytes(TEMPLATE);c.write_text(json.dumps(profile()))
            argv=[sys.executable,str(SCRIPT),str(a),str(b),str(c)]
            r=subprocess.run(argv,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr);data=b.read_bytes()
            self.assertNotEqual(subprocess.run(argv,capture_output=True).returncode,0)
            self.assertEqual(b.read_bytes(),data);self.assertEqual(a.read_bytes(),TEMPLATE)

    def test_template_inert_and_update_inactive(self):
        p=ROOT/"templates/kernelsu-readonly"
        prop=(p/"module.prop").read_text()
        self.assertNotIn("updateJson=",prop)
        self.assertEqual(json.loads((p/"update.example.json").read_text())["zipUrl"],"")
        for f in ("customize.sh","post-fs-data.sh","service.sh","action.sh"):
            self.assertEqual(subprocess.run(["sh","-n",str(p/f)]).returncode,0)
        for f in ("post-fs-data.sh","service.sh","action.sh"):
            r=subprocess.run(["sh",str(p/f)],capture_output=True)
            self.assertEqual(r.returncode,0)
            self.assertNotIn(b"mount",r.stdout)

if __name__=="__main__": unittest.main()
