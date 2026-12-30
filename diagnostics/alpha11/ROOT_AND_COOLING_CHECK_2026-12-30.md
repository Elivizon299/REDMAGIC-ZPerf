# NX809J / 11.5.9_GB — root and cooling follow-up, 2026-12-30
Scope: authorized physical phone, KernelSU, SELinux Enforcing, no reboot, no edits to native configs. Alpha11 remains the installed diagnostic build; this is an audit checkpoint, not a release.

## Native availability
* Root identity: UID 0, KernelSU context, Enforcing.
* The existing public-method availability probe for a single factory-readable table returned `READER_NO_RESULT` under UID 0 as it did under ordinary Termux. No returned contents were printed. The native method is implemented in `libnubia_runtime.so`; this result does not identify the exact internal check.
* Registered zperfcubeservice is a separate native daemon. Its shell help failed with a failed transaction; gamecubeservice reports no shell command implementation; mindsyncservice help exposed no command. No hidden Binder transactions were invoked.
* Factory and live platform table hashes match. CubeServer parses/caches its native tables; restarting the UI alone is not demonstrated to reload the backend. No altered configuration was mounted.
* ReZygisk is installed; no hook or injection performed. Native integration and native table remapping remain unverified.

## Cooling physical test
Baseline at ~20°C, stock Balance (1). Stock controls only; no direct driver writes.
| Phase | Mode | Fan enabled | Level | RPM | NBFan requests full speed | Pump request |
|---|---:|---:|---:|---:|---|---|
| Balance | 1 | 1 | 4 | 16380 | true | enabled, 80 |
| Custom | 5 | 1 | 2 | 8560 | true | enabled, 80 |
| Stock fan off/on re-request | 5 | 1 | 2 | 8080 | true | enabled, 80 |
| Restored Balance | 1 | 1 | 4 | 16387 | true | enabled, 80 |

Stock fan re-request does not resolve the level drop. PWM read returned I/O error; fan level and RPM are independent observed readings. Pump speed=80 is the request, not measured RPM.
Static CubeServer inspection identifies the FanSpeed component's level calculation and driver writer. It arbitrates automatic and policy requests; an additional stock condition can cap the level at 2. The runtime source of the specific cap has not been established (no matching FanSpeed log). Do not defeat that cap or thermal safeguards.
The initial scripted return to Balance missed the correct panel; fallback left the game, then the original app and Balance were restored via the verified stock UI. Final: 20°C, mode 1, level 4, 16380 RPM, pump requested on, SELinux Enforcing. All 11 previously backed-up native files compared equal. No reboot.
 
## Release gate
Items 1 and 2 remain open; item 3 has a reproducible conflict, but no validated repair. Keep Alpha11 private. Do not mark native integration or unified hardware test as passed.
