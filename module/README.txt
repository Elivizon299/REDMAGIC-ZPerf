REDMAGIC ZPerf Universal 0.10-alpha4 вЂ” OFFLINE CANDIDATE, NOT HARDWARE VERIFIED.
Exact build and active GameAssist / CubeServer match is used for native flag activation.
Unknown pairs install inactive rather than fail. No RRO or selector correction, no
direct profile/sysfs/thermal/clock writes. Parameters remain native to the device.
NX809S hardware support is pending independent verification. Existing working ZPerf
versions may include a selector correction or layout overlay absent from this alpha;
do not replace a working module until acceptance. Disable/remove ZPerf before OTA
or ROM changes; installation-time activation is not a post-OTA compatibility check.
Select normal performance mode before install/remove; manually Soft restart.

On boot a one-shot read-only collector saves frequency-table.tsv inside the module.
CPU steps come from each CPUFreq policy scaling_available_frequencies, kHz.
GPU steps come from KGSL/devfreq reported Hz; dynamic limits are separate.
Missing or inconsistent table = native fallback, never guessed values.
The collected table is a slider input model; stock GameAssist UI is not modified yet.

Action button runs readable PASS/WARN/ERROR validation for package hashes, syntax,
active component compatibility, native flag and live CPU/GPU frequency tables.
Action only reports. It never changes settings, selects mode, restarts or writes sysfs.

Installed integrity manifest excludes customize.sh: KernelSU removes the install hook. Runtime files remain mandatory; full ZIP checksum covers all files.
