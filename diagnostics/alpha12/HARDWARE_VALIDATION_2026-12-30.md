# Alpha12 device validation — NX809J, REDMAGICOS11.5.9_GB

* Build `0.10-alpha12-hardware-profile`, versionCode 10. ZIP 24,530 bytes; SHA-256 `9f54240e79ee7e5f655b6bebc14d8338d984a63d675357016b51ca0f5d88d2bc`.
* 35/35 offline tests passed, including captured real frequency fixture, malformed inputs, exact units and separate policy limits. JavaScript syntax passed.
* Stock KernelSU installation completed; module remains skip_mount. Prior Alpha11 backed up and verified; only our own diagnostic runtime files were synchronized to match the staged version (no reboot). Live package integrity verified.
* Live export: complete=true, native_integration=not_verified; policy0 28 steps 384–3628.8 MHz; policy6 27 steps 768–4396.8 MHz; GPU 18 steps 160–1200 MHz. CPU6 reported hardware maximum 4608 MHz is not a listed step. Effective restrictions are separate from reported supported steps. Null GPU effective limits remain unknown.
* Actual installed KernelSU Action: EXIT=0, ERRORS=0 WARNINGS=0, CPU 2/2 GPU 1/1, hardware structure and units PASS.
* All 11 stock and saved profile files compared byte-for-byte to baseline, unchanged. SELinux Enforcing. Final observed mode=1, battery 23°C; modes were not changed by the module. No reboot, no native config/clock/cooling writes.
* UI code includes the JSON export button; actual phone test invoked the shell exporter, not the rendered button. Native integration and cooling repair remain unverified/unfinished. Do not publish a stable release.
