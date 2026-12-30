# NX809J: supervised stock mode/profile switch

Date: 2026-12-30, REDMAGICOS11.5.9_GB. The device owner explicitly authorized switching modes. Native Game Space UI in the Mobile Legends lobby; no match, no profile parameter edits or direct sysfs writes. Installed diagnostic package was alpha5; SSH read-only capture used the same validated nodes as alpha6. This is a live readback test, not validation of the alpha6 ZIP itself.

- Original selected Custom profile `profile_1`, engine mode 5. Selected existing `profile`, verified visible UI name, closed editor, engine still 5. All 18 observed effective settings matched the original. No inference that all saved settings are identical, only the measured subset. Profile identity cannot be inferred from identical readbacks.
- Custom 5 → Rise 2 changed 11 of 18 observed effective settings. CPU big cap 3628800→2745600 kHz, prime cap 4396800→2880000 kHz; big WALT hispeed load 90→30; WALT hispeed frequency 1555200→1228800 and 2438400→1132800 kHz; GPU max power level 0→4; background CPU set 0-3→0-1; LLCC gold/prime min 350000→282000; LLCC prime IO 120→80; DDR gold IPM 400→3000. Raw GPU max clock did not change (1200000000 Hz).
- Returned to original `profile_1` (visually confirmed) and Rise 2. All 18 Rise baseline values matched restoration. Battery temperature reported 15→22°C. No changes to thermal settings or cooling.

Conclusion: actual applied values are detectable while the game is foreground, but the native profile name is not exposed to the external diagnostic getter. No automatic native profile table correction demonstrated.
