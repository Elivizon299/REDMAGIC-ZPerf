# Model-independent offline snapshot audit

This script consumes local files exported by the user. It never connects to
a device, changes system state, substitutes OEM configuration, or generates
an installable module.

## Inputs

A local directory with a copy of relevant read-only hardware samples, e.g.:

- `sys/devices/system/cpu/{present,online}`
- `sys/devices/system/cpu/cpufreq/policy*/{related_cpus,scaling_available_frequencies,scaling_min_freq,scaling_max_freq}`
- `sys/class/kgsl/kgsl-3d0/{gpu_available_frequencies,max_gpuclk}`
- optional `sys/class/kgsl/kgsl-3d0/devfreq/{available_frequencies,min_freq,max_freq}`

If the directory contains the optional mirrored `data/system/cube` and
`data/system/cubeusercfg` trees, the tool inventories candidate filenames
only, including direct and one-level platform directory pairs. It does not
read those native containers, decode their content, or infer selection
from a filename or platform name.

A separate user-supplied plaintext profile export can be compared against
the hardware samples. Its known profile schema currently has exactly two
named cluster entries, Gold and Prime. Bind them explicitly to policies
using verified evidence; no order-based guess is made. The program reports
unmapped policies for additional clusters. A three-cluster native profile
schema is not known and must not be invented.

## Run

    python3 tools/audit_snapshot.py exported_snapshot

For a separately exported XML with a verified mapping (example only):

    python3 tools/audit_snapshot.py exported_snapshot --profile profile.xml --map Gold=policy0 --map Prime=policy6

For multiple XML documents, specify `--document 2` (one-based example).

The portable JSON reports all discovered policy groups, CPU IDs, online
cores, exact raw frequency steps and currently sampled limits. It compares
saved values with sample values and supported steps separately. Whole-MHz
labels that might be truncated are marked as label matches, not exact
frequency equality. Missing values are unavailable. An equal sample does
not prove that a particular profile applied the value or that Custom was
active. The number of cpufreq policies is not asserted to be the number
of physical clusters.

## Test

    python3 tests/test_audit_snapshot.py
    python3 tests/test_read_profile.py
    python3 tests/test_hardware_profile.py
    python3 tests/test_integration.py

The RM10 and RM12 fixtures are explicitly synthetic. RM11 uses several
previously measured frequency steps in a synthetic snapshot. These are
not hardware validation on other models, and not evidence of compatibility
with the native Custom UI. Alpha12 module and build package remain unchanged.
