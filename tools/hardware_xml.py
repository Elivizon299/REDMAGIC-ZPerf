"""Update a ZPerf-owned report XML from an Alpha12 capability export.

The report format is intentionally distinct from native OEM configuration.
No system file is read or written; the output must be a new local file.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

MAX_BYTES = 1024 * 1024
ROOT = "zperf-hardware-report"
SCHEMA = "zperf.hardware-report.v1"


def read_limited(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Input too large")
    return data


def integer(n, positive=False):
    if type(n) is not int or n < (1 if positive else 0) or n > 10**12:
        raise ValueError("Invalid integer hardware value")
    return n


def generate(template, profile):
    if len(template) > MAX_BYTES:
        raise ValueError("Invalid template")
    text = template.decode("utf-8-sig")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("Invalid template")
    doc = ET.fromstring(text)
    if doc.tag != ROOT or doc.get("schema") != SCHEMA:
        raise ValueError("Only the ZPerf-owned report schema is accepted")
    if profile.get("schema") != "zperf.hardware-profile.v1":
        raise ValueError("Expected Alpha12 hardware profile JSON")
    policies = profile.get("policies")
    if not isinstance(policies, list) or len(policies) > 128 or not policies:
        raise ValueError("Invalid policies")
    old = doc.findall("hardware")
    if len(old) > 1:
        raise ValueError("Duplicate hardware sections")
    report = ET.Element("hardware", {"source": "alpha12", "native-integration": "unverified"})
    seen_policies, seen_cpus = set(), set()
    cpu_count = gpu_count = 0
    for p in policies:
        kind, name, unit = p["kind"],p["policy"],p["unit"]
        if kind == "cpu":
            if unit != "kHz" or not re.fullmatch(r"policy[0-9]+",name):
                raise ValueError("Invalid CPU policy")
            cpu_count += 1
        elif kind == "gpu":
            if name != "kgsl-3d0" or unit != "Hz":
                raise ValueError("Invalid GPU policy")
            gpu_count += 1
        else:
            raise ValueError("Unknown hardware kind")
        if name in seen_policies or gpu_count > 1:
            raise ValueError("Duplicate policy")
        seen_policies.add(name)
        cpus = p["cpu_ids"]
        if not isinstance(cpus,list) or (kind=="cpu" and not cpus) or (kind=="gpu" and cpus):
            raise ValueError("Invalid CPU IDs")
        for cpu in cpus:
            if integer(cpu) > 4095 or cpu in seen_cpus:
                raise ValueError("Duplicate or invalid CPU ID")
            seen_cpus.add(cpu)
        node = ET.SubElement(report,"policy",{"kind":kind,"id":name,"unit":unit,
                                               "cpu-ids":",".join(str(c) for c in cpus)})
        choices = p["supported_steps"]
        if not isinstance(choices,list) or len(choices)>4096:
            raise ValueError("Invalid step list")
        if any(integer(n,True) != n for n in choices) or choices != sorted(set(choices)):
            raise ValueError("Unsorted or duplicate steps")
        if kind=="gpu" and any(n<1000000 for n in choices):
            raise ValueError("GPU frequency units must be Hz")
        if integer(p["step_count"]) != len(choices):
            raise ValueError("Step count mismatch")
        available=bool(choices)
        if p.get("status") != ("available" if available else "unavailable_native_fallback"):
            raise ValueError("Inconsistent status")
        node.set("status","available" if available else "unavailable")
        for n in choices:
            mhz=format(Decimal(n)/(1000 if unit=="kHz" else 1000000),"f")
            if "." in mhz:
                mhz=mhz.rstrip("0").rstrip(".")
            ET.SubElement(node,"step",{"raw":str(n),"mhz":mhz})
        for field in ("hardware_min_reported","hardware_max_reported","effective_min_sample","effective_max_sample"):
            val=p.get(field)
            if val is not None: ET.SubElement(node,"sample",{"field":field,"raw":str(integer(val,True))})
    if not cpu_count or profile.get("cpu_policies") != cpu_count or profile.get("gpu_policies") != gpu_count:
        raise ValueError("Policy count mismatch")
    report.set("cpu-policy-count", str(cpu_count))
    report.set("known-cpu-count",str(len(seen_cpus)))
    report.set("gpu-policy-count",str(gpu_count))
    if old:
        index=list(doc).index(old[0]);doc.remove(old[0]);doc.insert(index,report)
    else:
        doc.append(report)
    return ET.tostring(doc,encoding="utf-8",xml_declaration=True)


def output_file(path, data):
    p = Path(path)
    target = p.resolve()
    if target == Path("/") or any(target==Path(x) or Path(x) in target.parents
                                  for x in ("/sys","/proc","/dev","/data","/system","/vendor","/system_ext")):
        raise ValueError("Output must be a new local report")
    with p.open("xb") as f:
        f.write(data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input_xml",type=Path)
    p.add_argument("output_xml",type=Path)
    p.add_argument("hardware_json",type=Path)
    args=p.parse_args()
    try:
        result=generate(read_limited(args.input_xml),json.loads(read_limited(args.hardware_json)))
        output_file(args.output_xml,result)
    except (OSError,ValueError,TypeError,AttributeError,KeyError,ET.ParseError) as e:
        print("HARDWARE_XML_ERROR: "+str(e),file=sys.stderr)
        return 1
    return 0

if __name__=="__main__": raise SystemExit(main())
