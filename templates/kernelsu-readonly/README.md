# Read-only KernelSU template (not a release)

The existing Alpha12 diagnostics are in `module/`; this separate skeleton
does not replace them. The ID is distinct, no overlay is mounted, and both
boot lifecycle entries are inert. Action only displays the template status.
No external scripts or native helper are executed.

The intended entry points follow the
[KernelSU module guide](https://kernelsu.org/guide/module.html).
The standard update metadata keys are described in the
[KernelSU Modules release guide](https://github.com/KernelSU-Modules/tools/blob/main/docs/developers/releasing.md).

`update.example.json` is intentionally inactive. A real `update.json` requires
an approved, published immutable ZIP asset, validated checksum, release notes,
a version code greater than the installed version, and a URL that the manager
can access. The project repository is private and no Alpha13 stable release is
published; no authenticated URL or token is embedded. Do not point
`module.prop` at an unpublished or private update endpoint.

No installation, system writes, automatic updates, or hardware compatibility
claims are implied by this skeleton.
