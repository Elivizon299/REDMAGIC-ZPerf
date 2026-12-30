# NX809J: observed stock Custom UI versus actual frequency steps

Date: 2026-12-30. Firmware: REDMAGICOS11.5.9_GB. Source: user screenshots of the stock Game Space editor and the previously authorized read-only CPUFreq/KGSL probe on the same device. This document contains only setting labels and device capability numbers, not account information or images. It is evidence for development, not a profile or instructions to set frequencies.

## Frequency label comparison

| Group | Stock labels (MHz) | Actual discrete steps | Actual visible table range (MHz) | Labels equal to an actual step, or its truncated integer |
|---|---|---:|---|---|
| CPU big | 384, 960, 1555, 1996, 2400, 2745, 2918, 3072, 3321, 3532 | 28 | 384–3628.8 | 384, 1555, 1996, 2745 |
| CPU super | 614, 1401, 1958, 2438, 2841, 3283, 3801, 4089, 4204, 4320 | 27 | 768–4396.8 | 2438 |
| GPU | 160, 222, 342, 389, 443, 525, 607, 660, 734, 832, 900, 967, 1100 | 18 | 160–1200 | 160, 222, 342, 967 |

The same CPU display arrays occur in the CPU switching-frequency group. UI CPU super starts at 614 MHz, below the observed 768 MHz available minimum; GPU stock upper label is 1100 MHz, while the actual list includes 1200 MHz. The CPU super cpuinfo maximum is 4608 MHz but is not an available step. Exact integer labels alone do not establish the underlying requested values. Existing physical tests also showed UI 2400 → 2496 MHz readback. Never reinterpret or relabel an opaque stock token without verifying its true semantics and the native apply path.

## Additional stock controls visibly present

| Group | Visible options or control |
|---|---|
| CPU core performance / PL | Big and super switches |
| CPU load | 10,20,30,40,50,60,70,80,90,95 (both clusters) |
| CPU core count | Big 0–6, super 0–2; distinguish counts from system CPU IDs |
| CPU switching frequency | Same visible label arrays as CPU range |
| GPU idle | 80,100,250,500,1000,5000,10000 (unit not verified here) |
| CPU migration | Up/down dropdown, observed 95%/85%; other presets not captured |
| Computing capacity | 0,10,20,30,40,50,60,70,80,90,95 |
| CPUSet | 0-1,0-3,0-5,6-7,4-7,0-7 for four displayed categories |
| Scheduler optimal core selection | 0,4,3,2,1 |
| Scheduler minimum task utilization for boost | 95,90,80,70,60,51,40,30,20,10 |
| Scheduler minimum task utilization for colocation | 10,20,35,40,50,60,70,80,90,95 |
| Scheduler wakeup threads threshold | 1000,500,250,100,50,20,10,4 |
| LLCC access frequency (big/super) | 350k,533k,600k,806k |
| LLCC IO-percent parameter (big/super) | 50,60,70,80,90,110,120,130,140,150,160; native tuning unit, not a measured percentage |
| IPM LLCC and DDR (both clusters) | 400,1000,2000,4000,8000,10000,16000 |
| LLCC cache bus big | 350k,533k,806k,933k |
| LLCC cache bus super | 350k,533k,600k,806k,933k,1066k,1211k |
| DDR cache bus big | 547k,1353k,1555k,2092k,3187k,3686k |
| DDR cache bus super | 547k,1353k,1555k,2092k,3187k,3686k,4224k,4761k |
| Filesystem | Heading visible; control values not in these screenshots |

Do not use these labels as universal firmware-independent values. Actual CPU/GPU tables can be compared now; LLCC/DDR/other controls require their own native units, device capability and readback. GameSpace's real source is CustomPerfProfileManager.parseProfile, reading the stock MindSyncManager getter; a standalone getter probe returned no Map. No UI adaptation has yet been demonstrated.

## Saved-profile observation (real device)

The user pressed the disk-arrow button in stock Custom; a new named profile appeared in the selector. Read-only device metadata showed a newly created `gp_user3` (3520 bytes), and `gp_pkg_config` (640 bytes) updated immediately afterward, under `/data/system/cubeusercfg/`. Exact correspondence of serial to display name is not verified. Both files are opaque binary; the display name and sample key `minFreq` were not found as plaintext. CubeServer `S.N0(Bundle,String)` constructs `gp_user` plus serial and calls its native persistence method. The files were not copied, decrypted, or modified. An authorized native export or documented readback remains necessary for saved slider values. This is not evidence of dynamic UI integration.
