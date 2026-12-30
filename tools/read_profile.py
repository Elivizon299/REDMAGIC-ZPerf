"""Read an explicitly supplied plaintext XML export, never the device or OEM store."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

MAX_BYTES = 1024 * 1024
FIELDS = ("minFreq", "maxFreq", "gpuMinFreq", "gpuMaxFreq")
NUM = re.compile(r"(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,6})?\Z")
DOC = re.compile(r"(?:<\?xml\s[^?]*\?>\s*)?<xml(?:\s[^<>]*)?>.*?</xml\s*>", re.S)


def documents(data: bytes):
    if len(data) > MAX_BYTES:
        raise ValueError("XML export exceeds size limit")
    text = data.decode("utf-8-sig")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("DTD and entity declarations are not accepted")
    # The exported text can contain section headers and multiple XML documents.
    matches = list(DOC.finditer(text))
    if not matches:
        raise ValueError("No complete plaintext XML document")
    outside = DOC.sub("", text)
    if re.search(r"<\s*(?:\?xml\b|/?xml\b)", outside, re.I):
        raise ValueError("Incomplete XML document")
    return [m.group(0) for m in matches]


def number(text):
    if not NUM.fullmatch(text):
        raise ValueError("Expected a nonnegative decimal MHz value")
    return text


def read_profile(data: bytes, document=None):
    docs = documents(data)
    if document is None:
        if len(docs) != 1:
            raise ValueError("Multiple documents: select explicitly with --document (1-based)")
        document = 1
    if not 1 <= document <= len(docs):
        raise ValueError("Document index out of range")
    root = ET.fromstring(docs[document - 1])
    if root.tag != "xml":
        raise ValueError("Unexpected root")
    values = {}
    for element in root.iter("item"):
        key = element.get("name")
        if key not in FIELDS:
            continue
        if key in values:
            raise ValueError("Duplicate frequency field: " + key)
        if "value" not in element.attrib:
            raise ValueError("Missing value: " + key)
        raw = element.attrib["value"]
        parts = raw.split(":")
        expected = 2 if key in ("minFreq", "maxFreq") else 1
        if len(parts) != expected:
            raise ValueError("Invalid frequency field: " + key)
        values[key] = [number(p) for p in parts]
    if set(values) != set(FIELDS):
        raise ValueError("Missing frequency fields: " + ", ".join(sorted(set(FIELDS) - set(values))))
    for lo, hi in zip(values["minFreq"], values["maxFreq"]):
        if Decimal(lo) > Decimal(hi):
            raise ValueError("CPU minimum exceeds maximum")
    if Decimal(values["gpuMinFreq"][0]) > Decimal(values["gpuMaxFreq"][0]):
        raise ValueError("GPU minimum exceeds maximum")
    return {
        "source": "user_supplied_plaintext_xml",
        "document": document,
        "document_count": len(docs),
        "unit": "MHz",
        "effective_state_verified": False,
        "active_profile_verified": False,
        "cpu": {cluster: {"min": lo, "max": hi} for cluster, lo, hi in
                zip(("Gold", "Prime"), values["minFreq"], values["maxFreq"])},
        "gpu": {"min": values["gpuMinFreq"][0], "max": values["gpuMaxFreq"][0]},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("export", type=Path, help="Local, user-exported plaintext XML file")
    p.add_argument("--document", type=int, help="Explicit 1-based document index")
    args = p.parse_args()
    try:
        with args.export.open("rb") as f:
            result = read_profile(f.read(MAX_BYTES + 1), args.document)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, ET.ParseError) as e:
        print("PROFILE_READ_ERROR: " + str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
