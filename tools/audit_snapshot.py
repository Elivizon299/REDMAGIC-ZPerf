"""Inspect a user-exported directory snapshot and compare saved vs sampled limits.

Never connects to Android, reads the live sysfs tree, mounts, modifies a vendor
table, identifies an active profile from its filename, or applies frequencies.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import stat
import sys
import xml.etree.ElementTree as ET

from read_profile import MAX_BYTES, read_profile

POLICY = re.compile(r"policy(0|[1-9][0-9]{0,3})$")
UINT = re.compile(r"[0-9]{1,12}$")
CPU_TOKEN = re.compile(r"([0-9]{1,4})(?:-([0-9]{1,4}))?$")
DISPLAY = ("gp_disp_name", "gp_disp_path")


def snapshot_root(path):
    def reject_live(p):
        if p == Path("/") or any(
            p == Path(x) or Path(x) in p.parents for x in ("/sys", "/proc", "/dev", "/data")
        ):
            raise ValueError("Supply a local exported snapshot directory, not a live system path")
    reject_live(Path(path).absolute())
    p = Path(path).resolve(strict=True)
    reject_live(p)
    if not p.is_dir():
        raise ValueError("Snapshot must be a directory")
    return p


def local(root, key):
    """Reject traversal and every symlink component. Missing paths are allowed."""
    rel = Path(key)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("Invalid snapshot-relative path")
    p = root
    for part in rel.parts:
        p = p / part
        if p.is_symlink():
            raise ValueError("Symbolic links are not accepted in snapshots")
    return p


def regular(p):
    try:
        return stat.S_ISREG(p.stat().st_mode)
    except FileNotFoundError:
        return False


def read(root, key, limit=65536):
    p = local(root, key)
    if not p.exists():
        return None
    if not regular(p):
        raise ValueError("Expected regular snapshot file")
    with p.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Snapshot file exceeds size limit")
    return data.decode("utf-8-sig").strip()


def cpu_set(text):
    if text is None:
        return None
    if not text:
        raise ValueError("Empty CPU set")
    out = set()
    for t in re.split(r"[,\s]+", text):
        m = CPU_TOKEN.fullmatch(t)
        if not m:
            raise ValueError("Invalid CPU set")
        start, last = int(m[1]), int(m[2] or m[1])
        if start > last or last > 4095:
            raise ValueError("Invalid CPU range")
        for n in range(start, last + 1):
            if n in out:
                raise ValueError("Overlapping CPU ranges")
            out.add(n)
    return sorted(out)


def scalar(text):
    if text is None:
        return None
    if not UINT.fullmatch(text) or int(text) <= 0:
        raise ValueError("Invalid frequency sample")
    return int(text)


def steps(text):
    if text is None:
        return []
    values = sorted(set(scalar(t) for t in text.split()))
    if not values:
        raise ValueError("Empty frequency table")
    return values


def inventory(root):
    system = "data/system"
    directory = local(root, system + "/cube")
    groups = []
    if directory.is_dir():
        candidates = [directory]
        for child in sorted(directory.iterdir()):
            if child.is_symlink():
                continue
            if child.is_dir():
                candidates.append(child)
        for folder in candidates:
            paths = {name: (folder / name).relative_to(root).as_posix()
                     for name in DISPLAY if not (folder / name).is_symlink()
                     and regular(folder / name)}
            if paths:
                groups.append({"directory": folder.relative_to(root).as_posix(),
                               "complete_pair": len(paths) == 2, "files": paths})
    profiles = []
    for i in range(1, 4):
        rel = f"{system}/cubeusercfg/gp_user{i}"
        if regular(local(root, rel)):
            profiles.append({"id": i, "path": rel})
    return {"table_candidates": groups, "profile_candidates": profiles,
            "selected_table_verified": False, "active_profile_verified": False}


def hardware(root):
    cpu_base = "sys/devices/system/cpu"
    online = cpu_set(read(root, cpu_base + "/online"))
    present = cpu_set(read(root, cpu_base + "/present"))
    base = local(root, cpu_base + "/cpufreq")
    policies, seen = [], set()
    if base.is_dir():
        names = sorted((p.name for p in base.iterdir() if POLICY.fullmatch(p.name)),
                       key=lambda name: int(name[6:]))
        for name in names:
            prefix = cpu_base + "/cpufreq/" + name
            if not local(root, prefix).is_dir():
                raise ValueError("Expected policy directory")
            cpus = cpu_set(read(root, prefix + "/related_cpus"))
            if cpus is not None:
                if seen.intersection(cpus):
                    raise ValueError("CPU appears in multiple cpufreq policies")
                seen.update(cpus)
            choices = steps(read(root, prefix + "/scaling_available_frequencies"))
            lo = scalar(read(root, prefix + "/scaling_min_freq"))
            hi = scalar(read(root, prefix + "/scaling_max_freq"))
            if lo is not None and hi is not None and lo > hi:
                raise ValueError("Inverted CPU sample")
            policies.append({"policy": name, "cpu_ids": cpus, "unit": "kHz",
                             "supported_steps": choices,
                             "effective_min": lo, "effective_max": hi,
                             "online_cpus": None if online is None or cpus is None
                             else sorted(set(online).intersection(cpus))})
    complete = present is not None and bool(policies) and all(p["cpu_ids"] is not None for p in policies)
    if present is not None and set(present) != seen:
        complete = False
    if online is not None and not set(online).issubset(seen):
        complete = False
    gpu_base = "sys/class/kgsl/kgsl-3d0"
    gpu = None
    if local(root, gpu_base).is_dir():
        available = read(root, gpu_base + "/gpu_available_frequencies")
        source = "gpu_available_frequencies"
        if available is None:
            source = "devfreq/available_frequencies"
            available = read(root, gpu_base + "/" + source)
        gpu = {"unit": "Hz", "step_source": source if available is not None else None,
               "supported_steps": steps(available),
               "max_gpuclk": scalar(read(root, gpu_base + "/max_gpuclk")),
               "devfreq_min": scalar(read(root, gpu_base + "/devfreq/min_freq")),
               "devfreq_max": scalar(read(root, gpu_base + "/devfreq/max_freq"))}
        if any(v < 1000000 for v in gpu["supported_steps"]):
            raise ValueError("GPU steps not in Hz")
        for field in ("max_gpuclk", "devfreq_min", "devfreq_max"):
            if gpu[field] is not None and gpu[field] < 1000000:
                raise ValueError("GPU sample not in Hz")
    return {"policy_count": len(policies), "known_cpu_count": len(seen),
            "topology_complete": complete, "present_cpus": present,
            "online_cpus": online, "policies": policies, "gpu": gpu}


def compare_value(mhz, sample, choices, scale):
    requested = Decimal(mhz) * scale
    exact_step = requested in choices
    same_label = [n for n in choices if int(Decimal(n) / scale) == Decimal(mhz)]
    if not choices:
        step = "unavailable"
    elif exact_step:
        step = "exact"
    elif same_label:
        step = "integer_display_label_only"
    else:
        step = "not_listed"
    if sample is None:
        status = "unavailable"
    elif requested == sample:
        status = "equal"
    elif int(Decimal(sample) / scale) == Decimal(mhz):
        status = "integer_display_label_only"
    else:
        status = "different"
    return {"saved_mhz": mhz, "sample_raw": sample, "step_match": step,
            "sample_match": status}


def compare(profile, hw, mapping):
    names = set(profile["cpu"])
    if set(mapping) != names or len(set(mapping.values())) != len(mapping):
        raise ValueError("Explicit one-to-one mapping required for every known profile cluster")
    policies = {p["policy"]: p for p in hw["policies"]}
    if not set(mapping.values()).issubset(policies):
        raise ValueError("Unknown policy in mapping")
    cpu = {}
    for cluster, name in mapping.items():
        values, p = profile["cpu"][cluster], policies[name]
        cpu[cluster] = {"policy": name, "online_cpus": p["online_cpus"],
                        "min": compare_value(values["min"], p["effective_min"],
                                             p["supported_steps"], 1000),
                        "max": compare_value(values["max"], p["effective_max"],
                                             p["supported_steps"], 1000)}
    g = hw["gpu"] or {}
    gpu = {"min_devfreq": compare_value(profile["gpu"]["min"], g.get("devfreq_min"),
                                         g.get("supported_steps", []), 1000000),
           "max_gpuclk": compare_value(profile["gpu"]["max"], g.get("max_gpuclk"),
                                        g.get("supported_steps", []), 1000000),
           "max_devfreq": compare_value(profile["gpu"]["max"], g.get("devfreq_max"),
                                         g.get("supported_steps", []), 1000000)}
    return {"cpu": cpu, "gpu": gpu,
            "unmapped_policies": sorted(set(policies) - set(mapping.values())),
            "online_core_target_verified": False,
            "active_profile_verified": False, "causal_application_verified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot", type=Path, help="Local snapshot tree containing sys/ and optionally data/system/")
    p.add_argument("--profile", type=Path, help="Explicit plaintext XML export, separate from snapshot")
    p.add_argument("--document", type=int)
    p.add_argument("--map", action="append", default=[], metavar="CLUSTER=POLICY")
    a = p.parse_args()
    try:
        root = snapshot_root(a.snapshot)
        hw = hardware(root)
        report = {"schema": "zperf.offline-snapshot-audit.v1", "offline_only": True,
                  "inventory": inventory(root), "hardware": hw, "comparison": None}
        if a.profile is not None:
            mapping = {}
            for item in a.map:
                key, sep, value = item.partition("=")
                if not sep or not key or not value or key in mapping:
                    raise ValueError("Invalid or duplicate mapping")
                mapping[key] = value
            with a.profile.open("rb") as f:
                profile = read_profile(f.read(MAX_BYTES + 1), a.document)
            report["comparison"] = compare(profile, hw, mapping)
        elif a.document is not None or a.map:
            raise ValueError("Mapping/document requires an explicit profile")
        print(json.dumps(report, indent=2))
    except (OSError, UnicodeError, ValueError, ET.ParseError) as e:
        print("SNAPSHOT_AUDIT_ERROR: " + str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
