"""Synthetic topologies; only RM11 step examples reflect prior captures."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from audit_snapshot import compare, cpu_set, hardware, inventory, snapshot_root
from read_profile import read_profile
from test_read_profile import fixture

class Snapshot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, key, text):
        p=self.root/key
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(text)

    def policy(self, name, cpus, frequencies, minval=None, maxval=None):
        prefix="sys/devices/system/cpu/cpufreq/"+name+"/"
        self.write(prefix+"related_cpus", cpus)
        if frequencies is not None:
            self.write(prefix+"scaling_available_frequencies",frequencies)
        if minval is not None:
            self.write(prefix+"scaling_min_freq",str(minval))
        if maxval is not None:
            self.write(prefix+"scaling_max_freq",str(maxval))

    def gpu(self, frequencies="160000000 1100000000 1200000000", maximum="1100000000"):
        prefix="sys/class/kgsl/kgsl-3d0/"
        if frequencies is not None: self.write(prefix+"gpu_available_frequencies",frequencies)
        if maximum is not None: self.write(prefix+"max_gpuclk",maximum)

    def profile(self):
        return read_profile(fixture())

    def two(self):
        self.policy("policy0","0 1 2 3 4 5","384000 1555200 3628800",384000,1555200)
        self.policy("policy6","6 7","768000 3283200 4396800",768000,3283200)
        self.write("sys/devices/system/cpu/online","0-7")
        self.write("sys/devices/system/cpu/present","0-7")
        self.gpu()

    def test_rm10_synthetic(self):
        self.policy("policy2","2 3 4 5 6 7","500000 2000000 3500000",500000,2000000)
        self.policy("policy0","0 1","700000 2400000 4320000",700000,2400000)
        self.gpu("160000000 1000000000","1000000000")
        h=hardware(self.root)
        self.assertEqual(h["policy_count"],2)
        self.assertEqual(h["known_cpu_count"],8)
        self.assertEqual([p["policy"] for p in h["policies"]],["policy0","policy2"])
        self.assertEqual(h["gpu"]["supported_steps"][-1],1000000000)

    def test_rm11_captured_step_examples(self):
        self.two();h=hardware(self.root)
        self.assertTrue(h["topology_complete"])
        self.assertEqual(h["policies"][0]["supported_steps"][-1],3628800)
        self.assertEqual(h["policies"][1]["supported_steps"][-1],4396800)
        c=compare(self.profile(),h,{"Gold":"policy0","Prime":"policy6"})
        self.assertEqual(c["cpu"]["Gold"]["max"]["sample_match"],"integer_display_label_only")
        self.assertEqual(c["cpu"]["Prime"]["min"]["step_match"],"not_listed")
        self.assertEqual(c["gpu"]["max_gpuclk"]["sample_match"],"equal")
        self.assertFalse(c["causal_application_verified"])

    def test_rm12_hypothetical(self):
        self.policy("policy0","0-3","300000 1500000",300000,1500000)
        self.policy("policy4","4-7","500000 3000000",500000,3000000)
        self.policy("policy8","8-9","768000 4700000",768000,4700000)
        self.write("sys/devices/system/cpu/online","0-8")
        self.write("sys/devices/system/cpu/present","0-9")
        h=hardware(self.root)
        self.assertEqual((h["policy_count"],h["known_cpu_count"]),(3,10))
        self.assertEqual(h["policies"][2]["online_cpus"],[8])
        c=compare(self.profile(),h,{"Gold":"policy4","Prime":"policy8"})
        self.assertEqual(c["unmapped_policies"],["policy0"])
        self.assertFalse(c["active_profile_verified"])

    def test_discovery_no_soc_hardcoding(self):
        for f in ["cube/gp_disp_name","cube/gp_disp_path","cube/SM8750/gp_disp_name",
                  "cube/SM8750/gp_disp_path","cube/future-chip/gp_disp_name","cubeusercfg/gp_user2"]:
            self.write("data/system/"+f,"not inspected")
        a=inventory(self.root)
        self.assertEqual(len(a["table_candidates"]),3)
        self.assertEqual([x["complete_pair"] for x in a["table_candidates"]],[True,True,False])
        self.assertEqual([p["id"] for p in a["profile_candidates"]],[2])
        self.assertFalse(a["selected_table_verified"])
        self.assertFalse(a["active_profile_verified"])

    def test_no_auto_map(self):
        self.two()
        for m in ({},{"Gold":"policy0"},{"Gold":"policy0","Prime":"policy0"},
                  {"Gold":"policy0","Prime":"policy99"}):
            with self.subTest(m=m), self.assertRaises(ValueError):
                compare(self.profile(),hardware(self.root),m)

    def test_different(self):
        self.two();self.gpu(maximum="1200000000")
        c=compare(self.profile(),hardware(self.root),{"Gold":"policy0","Prime":"policy6"})
        self.assertEqual(c["gpu"]["max_gpuclk"]["sample_match"],"different")
        self.assertEqual(c["gpu"]["max_devfreq"]["sample_match"],"unavailable")

    def test_exact_decimal(self):
        self.two();p=read_profile(fixture(hi="1555.2:3283.2"))
        c=compare(p,hardware(self.root),{"Gold":"policy0","Prime":"policy6"})
        self.assertEqual(c["cpu"]["Gold"]["max"]["sample_match"],"equal")
        self.assertEqual(c["cpu"]["Gold"]["max"]["step_match"],"exact")

    def test_missing_gpu(self):
        self.policy("policy0","0 1",None);self.policy("policy2","2 3",None)
        h=hardware(self.root);self.assertIsNone(h["gpu"])
        c=compare(self.profile(),h,{"Gold":"policy0","Prime":"policy2"})
        self.assertEqual(c["gpu"]["max_gpuclk"]["sample_match"],"unavailable")
        self.assertEqual(c["cpu"]["Gold"]["max"]["step_match"],"unavailable")

    def test_online_uncovered(self):
        self.two();self.write("sys/devices/system/cpu/online","0-8")
        self.assertFalse(hardware(self.root)["topology_complete"])

    def test_duplicate_cores(self):
        self.policy("policy0","0-5","1000000");self.policy("policy6","5-7","2000000")
        with self.assertRaises(ValueError):hardware(self.root)

    def test_missing_topology(self):
        self.write("sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq","1000000")
        self.assertFalse(hardware(self.root)["topology_complete"])

    def test_bad_cpu_sets(self):
        for t in ("0-1,1-4","4-1","0-9999","foo",""):
            with self.subTest(t=t),self.assertRaises(ValueError):cpu_set(t)

    def test_bad_gpu_unit(self):
        self.gpu("160 1100")
        with self.assertRaises(ValueError):hardware(self.root)

    def test_symlink(self):
        p=self.root/"sys";p.symlink_to("/sys",target_is_directory=True)
        with self.assertRaises(ValueError):hardware(self.root)

    def test_live_root_rejected(self):
        for p in ("/","/sys","/proc","/dev"):
            with self.subTest(p=p),self.assertRaises(ValueError):snapshot_root(p)

    def test_cli_preserves_files(self):
        self.two();p=self.root/"profile.xml";p.write_bytes(fixture())
        before={x:x.read_bytes() for x in self.root.rglob("*") if x.is_file()}
        r=subprocess.run([sys.executable,str(ROOT/"tools/audit_snapshot.py"),str(self.root),
                          "--profile",str(p),"--map","Gold=policy0","--map","Prime=policy6"],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertTrue(json.loads(r.stdout)["offline_only"])
        self.assertEqual(before,{x:x.read_bytes() for x in self.root.rglob("*") if x.is_file()})

if __name__=="__main__":unittest.main()
