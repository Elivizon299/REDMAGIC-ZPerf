# Offline profile export reader

Reads a local, user-provided plaintext XML document or a text export containing multiple XML documents. No root, OEM parser, device access, network, encryption, mounting, system configuration changes or automatic application of values.

Usage:

    python3 tools/read_profile.py exported_profile.xml
    python3 tools/read_profile.py zperf_user_dump.txt --document 2

Document selection is explicit; the index does not identify the active profile.
The four observed item names are minFreq, maxFreq (two MHz values, Gold:Prime),
gpuMinFreq and gpuMaxFreq (one MHz value each). The report preserves decimal
precision as strings. It reports saved values only; no active or effective
clock status is inferred, nor does this tool authorize them as hardware steps.

Errors, missing fields, duplicate fields, ambiguous multi-document input,
malformed values and DTD/entity declarations are rejected. Other parameters
are deliberately not interpreted as frequency limits.

Tests:

    python3 tests/test_read_profile.py
    python3 tests/test_hardware_profile.py
    python3 tests/test_integration.py

Tests use minimal synthetic XML, not OEM configuration copies. The existing
Alpha12 hardware capability generator remains unchanged. This offline reader
is not a deployable Alpha13 release or a native Game Space integration.
