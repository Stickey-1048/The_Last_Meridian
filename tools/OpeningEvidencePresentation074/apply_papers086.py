"""Reproduce only the reviewed084 ->086 two-paper XYZ-only framing delta."""
import argparse
import json
from pathlib import Path
import struct
import sys

from apply_pose import PLUGIN, Refusal, require, scan, sha, subrecords

BASE = "F71C079C3149326729C72CF2DBA85D495C5E10FDBDE082F471BF5FAFF2D91759"
TARGET = "E22977959F83B15280F82CC9C7CED04A319A9632F470ED73F741036A7DEA70F7"
# Exact record types and writable DATA byte counts, independent of the manifest.
ALLOWED = {
    "000901:TLMWorldSlice.esp": ("REFR", 12),
    "000902:TLMWorldSlice.esp": ("REFR", 12),
}


def patch(data, manifest):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == PLUGIN, "Unexpected manifest")
    require(manifest["base084SHA256"] == BASE and manifest["target086SHA256"] == TARGET, "Unexpected manifest hashes")
    require(len(data) == manifest["bytes"] == 675893 and sha(data) == BASE, "Exact084 base hash/size required")
    edits = manifest["records"]
    require(len(edits) == 2 and {r["formKey"] for r in edits} == set(ALLOWED), "Exactly two distinct approved records required")
    records, groups = scan(data)
    header = subrecords(data, *records[0])
    masters = [data[p:p + n].rstrip(b"\0").decode("ascii") for tag, p, n in header if tag == b"MAST"]
    require(len(masters) == len(set(masters)) and PLUGIN not in masters, "Duplicate/unexpected master list")
    maps, normalized = masters + [PLUGIN], {}
    for fid, extent in records.items():
        if not fid:
            continue
        index = fid >> 24
        require(index < len(maps), "Invalid master index")
        key = f"{fid & 0xFFFFFF:06X}:{maps[index]}"
        require(key not in normalized, "Duplicate normalized record ID")
        normalized[key] = extent
    output, allowed_ranges, changed_extents = bytearray(data), [], []
    for edit in edits:
        key = edit["formKey"]
        require(key in normalized, "Missing approved record")
        kind, count = ALLOWED[key]
        start, end = normalized[key]
        record = data[start:end]
        require(record[:4] == kind.encode("ascii") and edit["recordType"] == kind, "Unexpected record type")
        require(sha(record) == edit["beforeRecordSHA256"] and sha(record[:24]) == edit["recordHeaderSHA256"], "Unexpected original record/header")
        parts = subrecords(data, start, end)
        tags = [tag for tag, p, n in parts]
        require(len(tags) == len(set(tags)), "Duplicate target subrecord")
        require([[tag.decode("ascii"), n] for tag, p, n in parts] == edit["subrecordShape"], "Unexpected target shape")
        fields = {tag: (p, n) for tag, p, n in parts}
        p, n = fields[b"EDID"]
        require(data[p:p + n] == edit["editorId"].encode("ascii") + b"\0", "Unexpected editor ID")
        p, n = fields[b"DATA"]
        before = struct.pack("<6f", *edit["beforePoseF32"])
        after = struct.pack("<6f", *edit["afterPoseF32"])
        require(n == 24 and data[p:p + n] == before, "Unexpected original pose")
        expected_fields = ["DATA.xyz"] if count == 12 else ["DATA.xyz", "DATA.rotation"]
        require(edit["fieldsChanged"] == expected_fields, "Unexpected writable field mask")
        require(before[count:] == after[count:], "Unapproved rotation change")
        output[p:p + count] = after[:count]
        allowed_ranges.append((p, p + count))
        changed_extents.append((start, end))
        require(sha(output[start:end]) == edit["afterRecordSHA256"], "Edited record does not match reviewed086")
    # Recover the complete original byte stream by reversing only permitted fields.
    inverse = bytearray(output)
    for start, end in allowed_ranges:
        inverse[start:end] = data[start:end]
    require(inverse == data, "A byte outside the permitted DATA fields changed")
    require(all(output[at:at + 24] == data[at:at + 24] for at in groups), "Group header changed")
    require(all(output[s:e] == data[s:e] for s, e in records.values() if (s, e) not in changed_extents), "Unselected record changed")
    require(len(output) == len(data) and sha(output) == TARGET, "Full output does not match reviewed086")
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW; overwrite refused")
        require(args.input.is_file() and args.input.stat().st_size == 675893, "Exact084 input size required")
        manifest = json.loads(Path(__file__).with_name("papers086.json").read_text(encoding="utf-8"))
        result = patch(args.input.read_bytes(), manifest)
        # Verify the complete result before exclusive output creation; no installation.
        with args.output.open("xb") as target:
            target.write(result)
        print(json.dumps({"createdNewOutput": True, "bytes": len(result), "sha256": sha(result), "changedRecords": 2, "installed": False}))
    except (Refusal, ValueError, KeyError, TypeError, struct.error) as error:
        print("Refused: " + str(error), file=sys.stderr)
        return 2
    except OSError as error:
        print("I/O refused: " + type(error).__name__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
