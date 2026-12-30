import hashlib, os, pathlib, shutil, subprocess, tempfile, unittest, json, time, shlex
MODULE=pathlib.Path(__file__).resolve().parents[1]/'module'
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(str(v)+'\n')
def hashes(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
class Integrated(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.r=pathlib.Path(self.temp.name);self.sys=self.r/'sys';self.proc=self.r/'proc';self.cpuset=self.r/'cpuset';self.profiles=self.r/'profiles';self.stock=self.r/'stock';self.active=self.r/'active';self.bin=self.r/'bin';self.bin.mkdir()
        self.env=dict(os.environ,PATH=str(self.bin)+':'+os.environ['PATH']); self.mod=self.r/'module';shutil.copytree(MODULE,self.mod)
        for name,body in {'getprop':'case "$1" in ro.product.model) echo NX809J;; ro.soc.model) echo SM8850;; ro.build.display.id) echo REDMAGICOS11.5.9_GB;; *) echo true;; esac','settings':'case "$*" in "get global performance_mode_value") echo 5;; *liquid_cooling_flow_speed_mode) echo fast;; *) echo 0;; esac','pm':'exit 1','logcat':'exit 1','dumpsys':'echo Registered providers:'}.items():
            p=self.bin/name;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o755)
        for idx,cpus,steps,maximum in [(0,'0 1 2 3 4 5','384000 787200 1555200 3628800',3628800),(6,'6 7','768000 883200 2438400 4396800',4608000)]:
            cpu=self.sys/'devices/system/cpu'; d=cpu/f'cpufreq/policy{idx}'
            low=steps.split()[0]; high=steps.split()[-1]
            for k,v in {'related_cpus':cpus,'affected_cpus':cpus,'scaling_available_frequencies':steps,'cpuinfo_min_freq':low,'cpuinfo_max_freq':maximum,'scaling_min_freq':steps.split()[1],'scaling_max_freq':high,'scaling_cur_freq':low,'scaling_governor':'walt','walt/pl':1,'walt/hispeed_load':90,'walt/hispeed_freq':steps.split()[2]}.items():put(d/k,v)
            for k,v in {'min_cpus':0,'max_cpus':len(cpus.split())}.items():put(cpu/f'cpu{idx}/core_ctl'/k,v)
        g=self.sys/'class/kgsl/kgsl-3d0'
        for k,v in {'gpu_available_frequencies':'160000000 191000000 967000000 1200000000','min_clock_mhz':160,'max_clock_mhz':1200,'idle_timer':80}.items():put(g/k,v)
        for k,v in {'fan_enable':1,'fan_speed_count':16000,'fan_speed_level':4}.items():put(self.sys/'kernel/fan'/k,v)
        for k,v in {'enable':1,'speed':80,'freq':195}.items():put(self.proc/'driver/micropump'/k,v)
        put(self.sys/'class/power_supply/battery/temp',230);put(self.profiles/'gp_pkg_config','synthetic');put(self.profiles/'gp_user1','synthetic')
        for rel in ('gp_disp_name','gp_disp_path','gp_default','gp_pkg_config','SM8850/gp_disp_name','SM8850/gp_disp_path','SM8850/gp_default'):
            put(self.stock/rel,'synthetic-config'); put(self.active/rel,'synthetic-config')
        for group,val in [('top-app','0-7'),('foreground','0-7'),('background','0-1'),('system-background','0-3')]:put(self.cpuset/group/'cpus',val)
    def run_action(self):
        return subprocess.run(['sh',str(self.mod/'action.sh'),str(self.sys),str(self.cpuset),str(self.proc),str(self.profiles),str(self.stock),str(self.active)],env=self.env,capture_output=True,text=True,timeout=15)
    def test_real_entrypoint(self):
        before={x:hashes(x) for x in (self.sys,self.proc,self.cpuset,self.profiles,self.stock,self.active,self.mod)};r=self.run_action(); self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('CPU_POLICIES=2 AVAILABLE=2 GPU_POLICIES=1 AVAILABLE=1',r.stdout);self.assertIn('[PASS] Hardware table structure and units',r.stdout);self.assertIn('gp_group_cpu_highspeed_freq 2/2',r.stdout);self.assertIn('TOTAL=15',r.stdout);self.assertIn('cooling.pump.speed_command=80',r.stdout);self.assertIn('not measured flow or RPM',r.stdout);self.assertIn('INTEGRATION=BLOCKED_NATIVE_MAPPING',r.stdout);self.assertIn('RELEASE_READY=NO',r.stdout);self.assertEqual(before,{x:hashes(x) for x in before})
    def test_missing_gpu(self):
        (self.sys/'class/kgsl/kgsl-3d0/gpu_available_frequencies').unlink();r=self.run_action();self.assertEqual(r.returncode,0);self.assertIn('[BLOCKED] Incomplete or inconsistent hardware frequency table',r.stdout)
    def test_missing_cooling(self):
        (self.proc/'driver/micropump/speed').unlink();r=self.run_action();self.assertIn('[UNKNOWN] Pump telemetry unavailable',r.stdout)
    def test_tamper(self):
        (self.mod/'integration-check.awk').write_text('tampered');r=self.run_action();self.assertNotEqual(r.returncode,0);self.assertNotIn('cooling.pump.',r.stdout)
    def test_removed_installer(self):
        (self.mod/'customize.sh').unlink();r=self.run_action();self.assertEqual(r.returncode,0);self.assertIn('INSTALLER_HOOK_REMOVED',r.stdout)
    def test_unknown_profile(self):
        (self.profiles/'gp_pkg_config').unlink();r=self.run_action();self.assertIn('[WARN] Mode/binding not verified stable',r.stdout)
    def test_bad_table(self):
        put(self.sys/'devices/system/cpu/cpufreq/policy0/scaling_available_frequencies','384000 9900000');r=self.run_action();self.assertIn('[BLOCKED] Incomplete or inconsistent hardware frequency table',r.stdout)
    def test_duplicate_cpu(self):
        put(self.sys/'devices/system/cpu/cpufreq/policy6/related_cpus','5 7');r=self.run_action();self.assertIn('[BLOCKED] Incomplete or inconsistent hardware frequency table',r.stdout)
    def test_mode_switch_mid_capture(self):
        p=self.bin/'settings';p.write_text('#!/bin/sh\ncase "$*" in "get global performance_mode_value") if [ -e "'+str(self.r/'sample')+'" ]; then echo 2; else touch "'+str(self.r/'sample')+'"; echo 5;fi;; *) echo 0;; esac\n');r=self.run_action();self.assertIn('sample.mode_binding=changed_during_capture',r.stdout);self.assertIn('[WARN] Mode/binding not verified stable',r.stdout)
    def test_detached_capture(self):
        # Use the actual capture-job worker/cache with the offline fixture.
        entry=shlex.quote(str(self.mod/'integrated-diagnostics.sh'));args=' '.join(shlex.quote(str(p)) for p in (self.sys,self.cpuset,self.proc,self.profiles))
        shim=self.bin/'sh';shim.write_text('#!/bin/sh\nif [ "$1" = '+entry+' ]; then exec /bin/sh "$1" '+args+'; fi\nexec /bin/sh "$@"\n');shim.chmod(0o755)
        def job(*args):return subprocess.run(['/bin/sh',str(self.mod/'capture-job.sh'),*args],env=self.env,capture_output=True,text=True,timeout=10)
        before={x:hashes(x) for x in (self.sys,self.proc,self.cpuset,self.profiles,self.stock,self.active)}
        for expected in ('READY_A','READY_AB'):
            self.assertIn('STARTED',job('start','0').stdout)
            deadline=time.monotonic()+12
            while time.monotonic()<deadline:
                state=job('status').stdout.strip()
                if state==expected: break
                if state=='ERROR':self.fail(job('error').stdout)
                time.sleep(.1)
            self.assertEqual(state,expected)
            self.assertIn('ZPerf unified integration audit',job('current').stdout)
        self.assertIn('INTEGRATION=BLOCKED_NATIVE_MAPPING',job('previous').stdout)
        self.assertEqual(before,{x:hashes(x) for x in before})
        self.assertEqual(job('clear').stdout.strip(),'EMPTY')
    def test_stock_config_gate(self):
        r=self.run_action();self.assertIn('native.config.matches=7',r.stdout);self.assertIn('native.config.differs=0',r.stdout);self.assertIn('native.oem_provider=not_detected_in_provider_listing',r.stdout);self.assertIn('NATIVE_INTEGRATION_GATE=BLOCKED_NO_VERIFIED_STOCK_UPDATE_ROUTE',r.stdout)
    def test_changed_config_not_overwritten(self):
        put(self.active/'gp_disp_name','changed');before=hashes(self.active);r=self.run_action();self.assertIn('native.config.gp_disp_name=differs_from_stock',r.stdout);self.assertIn('native.config.differs=1',r.stdout);self.assertEqual(before,hashes(self.active))
    def test_missing_or_symlink(self):
        (self.active/'gp_default').unlink();(self.active/'gp_disp_path').unlink();(self.active/'gp_disp_path').symlink_to(self.stock/'gp_disp_path');r=self.run_action();self.assertIn('native.config.unavailable=2',r.stdout)
    def test_provider_found_still_blocked(self):
        (self.bin/'dumpsys').write_text('#!/bin/sh\necho nubia.healthy.config_mgr.provider\n');r=self.run_action();self.assertIn('native.oem_provider=detected_metadata_only',r.stdout);self.assertIn('native.update_authorization=unverified',r.stdout);self.assertIn('native.update_action=not_attempted',r.stdout)
    def test_relative_action_path(self):
        r=subprocess.run(['/bin/sh','action.sh',str(self.sys),str(self.cpuset),str(self.proc),str(self.profiles),str(self.stock),str(self.active)],cwd=self.mod,env=self.env,capture_output=True,text=True,timeout=15);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('NATIVE_INTEGRATION_GATE=BLOCKED',r.stdout)
    def test_custom_fan_advisory(self):
        put(self.sys/'kernel/fan/fan_speed_level',2);r=self.run_action();self.assertIn('Custom mode: fast fan preference with reduced level',r.stdout)
    def test_registry_and_group_consistency(self):
        r=self.run_action();schema=json.loads((self.mod/'native-schema.json').read_text());self.assertEqual(len(schema['groups']),15)
        for group in schema['groups']: self.assertIn(' '+group+' ',r.stdout)
        self.assertEqual(hashlib.sha256((self.mod/'compatibility.tsv').read_bytes()).hexdigest(),'d7fc4d0e8f0f8e8258f15ca8a659dd1e734800a2b0025a5fbca302e20c2de570')
if __name__=='__main__':unittest.main(verbosity=2)
