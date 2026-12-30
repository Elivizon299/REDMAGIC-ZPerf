# ZPerf release and update gate

The repository stays private until the user confirms the native Game Space integration works on a real device. A successful standalone collector or offline unit tests alone are not release criteria.

- The device supplies each CPUFreq/KGSL frequency table. Do not infer available steps from a model or firmware marketing maximum. Current effective limits are separate.
- Verify the stock Game Space option-to-policy binding and actual units; preserve native option tokens and the stock apply lifecycle. Unknown or ambiguous mappings leave the native interface unchanged. An advertised hardware-only frequency is not proof the stock controller accepts it.
- Preserve thermal protections, SELinux, original APKs and signatures; no user/UID impersonation, service authorization bypass, guessed transactions, or direct hardware knob writes. Confirm rollback and normal mode on physical devices.
- Before public release, inspect repository contents/history for proprietary firmware binaries, private logs, signed download tokens, user data and secrets. Do not expose anything outside approved project code/docs.
- Only after confirmed operation and user authorization, publish a pre-release with exact tested scope, immutable ZIP, increasing `versionCode`, SHA-256 and changelog. Keep diagnostic probe separate from the main module ID.
- Enable module-manager update checks at the public release. `updateJson` should point to HTTPS JSON on the repository. Supply `version`, `versionCode`, `zipUrl`, `changelog` from the actual published artifact; publish its independently verified digest alongside it. Never embed GitHub tokens. Do not enable a live feed that leads to an unpublished or unverified asset.

Official references: https://kernelsu.org/guide/module.html and https://topjohnwu.github.io/Magisk/guides.html.
