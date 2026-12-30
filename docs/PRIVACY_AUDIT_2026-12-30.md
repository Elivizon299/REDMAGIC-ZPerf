# Privacy audit — 2026-12-30

Scope: all seven available Git branches at the time of the read-only audit.
The repository remained private.

- Reachable commits: 109
- Unique historical blobs inspected: 166
- Unique historical paths: 120
- Large/unreadable objects: 0
- Binary or ZIP blobs: 0

No matches were found for the tested credential/token formats, private/public
SSH key material, credential assignments, non-example personal emails, IPv4 or
IPv6 literals, MAC addresses, or values identified as device serials/IMEIs.
No historical file named `zperf_user_dump.txt` or `zperf_xml_dump.txt` was found.
One usage example references the former filename only; it contains no dump.
No committed `.log` files, credential-like filenames or workflow definitions
were found. No push-triggered Actions runs were returned for the seven branch
heads. Generic credential words in tests and profile-label names in WebUI
source were not actual credential or profile fingerprint values.

This is a pattern-based audit, not a mathematical proof that every possible
secret or identifying detail is absent. It covers the reachable repository
history and the observed workflow metadata, not deleted remote refs, external
logs, uncommitted files, or the owner's separately assembled ZIP. It does not
certify the safety, origin, or reproducibility of that ZIP.

License scope: the MIT license applies to original project code and
documentation for which the project has rights; it does not grant rights to
proprietary OEM firmware, third-party binaries, or other third-party material.
The separately built experimental archive and native integration source are
not included in this audit or in the repository's offline-tools release.
