import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "read_profile.py"
spec = importlib.util.spec_from_file_location("read_profile", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# Minimal synthetic fixture for the four observed fields, not an OEM configuration.
def fixture(lo="384:614", hi="1555:3283", gpu_lo="160", gpu_hi="1100"):
    return ('<?xml version="1.0"?><xml><group>'
            f'<item name="minFreq" value="{lo}"/>'
            f'<item name="maxFreq" value="{hi}"/>'
            f'<item name="gpuMinFreq" value="{gpu_lo}"/>'
            f'<item name="gpuMaxFreq" value="{gpu_hi}"/>'
            '</group></xml>').encode()

class ReadProfile(unittest.TestCase):
    def test_observed_values(self):
        r=mod.read_profile(fixture())
        self.assertEqual(r["cpu"],{"Gold":{"min":"384","max":"1555"},"Prime":{"min":"614","max":"3283"}})
        self.assertEqual(r["gpu"],{"min":"160","max":"1100"})
        self.assertFalse(r["active_profile_verified"])
        self.assertFalse(r["effective_state_verified"])

    def test_multiple_explicit(self):
        data=b"Header A\n"+fixture()+b"\nHeader B\n"+fixture(hi="1996:3283")
        self.assertEqual(mod.read_profile(data,2)["cpu"]["Gold"]["max"],"1996")
        with self.assertRaises(ValueError): mod.read_profile(data)
        with self.assertRaises(ValueError): mod.read_profile(data,3)
        with self.assertRaises(ValueError): mod.read_profile(data,0)

    def test_decimal_precision(self):
        r=mod.read_profile(fixture(hi="1555.2:3283.2"))
        self.assertEqual(r["cpu"]["Prime"]["max"],"3283.2")

    def test_bad_frequency(self):
        for data in (fixture(lo="384"), fixture(lo="384:614:615"), fixture(gpu_lo="-1"),
                     fixture(gpu_hi="1e3"), fixture(gpu_hi=" NaN"), fixture(gpu_hi="100:200")):
            with self.subTest(data=data), self.assertRaises(ValueError): mod.read_profile(data)

    def test_inverted(self):
        for data in (fixture(lo="2000:614"),fixture(gpu_lo="1200")):
            with self.subTest(data=data), self.assertRaises(ValueError): mod.read_profile(data)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            mod.read_profile(fixture().replace(b"</group>",b'<item name="minFreq" value="384:614"/></group>'))

    def test_missing(self):
        with self.assertRaises(ValueError): mod.read_profile(fixture().replace(b'name="gpuMaxFreq"',b'name="other"'))

    def test_missing_value(self):
        with self.assertRaises(ValueError): mod.read_profile(fixture().replace(b' value="1100"',b""))

    def test_incomplete(self):
        with self.assertRaises(ValueError): mod.read_profile(fixture()[:-6])
        with self.assertRaises(ValueError): mod.read_profile(fixture()+b'<?xml version="1.0"?><xml>')

    def test_dtd(self):
        with self.assertRaises(ValueError): mod.read_profile(b'<!DOCTYPE xml [<!ENTITY x "1">]>'+fixture())

    def test_no_xml(self):
        with self.assertRaises(ValueError): mod.read_profile(b"not XML")

    def test_size_limit(self):
        with self.assertRaises(ValueError): mod.read_profile(b" "* (mod.MAX_BYTES+1))

    def test_cli_and_unchanged_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sample.xml"; original=fixture();p.write_bytes(original)
            result=subprocess.run([sys.executable,str(SCRIPT),str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["gpu"]["max"],"1100")
            self.assertEqual(p.read_bytes(),original)
            self.assertEqual(list(Path(tmp).iterdir()),[p])

if __name__=="__main__": unittest.main()
