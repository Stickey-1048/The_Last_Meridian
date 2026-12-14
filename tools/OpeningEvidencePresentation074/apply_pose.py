"""Reproduce only the reviewed025 ->069 owned-addon pose delta. Standard library only."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

BASE = "6C116B379E09E1DEAA2947D882770D3A7605F601277D749761E9313914D51912"
TARGET = "620DFC1DFBA321AEE99FA6C60FAD5188B39B677027B2F7D2A0AD3F78C3EB3A63"
PLUGIN = "TLMCommonwealthOpening141.esp"
ALLOWED = {"000804:TLMWorldSlice.esp", "000880:TLMCommonwealthOpening141.esp", "0008FF:TLMWorldSlice.esp"}


class Refusal(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Refusal(message)


def sha(data):
    return hashlib.sha256(data).hexdigest().upper()


def scan(data):
    """Validate24-byte record/group boundaries; leave unselected payloads opaque."""
    records, groups = {}, []

    def walk(start, end, depth):
        require(depth <= 16, "Unexpected group nesting")
        at = start
        while at < end:
            require(at + 24 <= end, "Truncated record/group header")
            tag, size = struct.unpack_from("<4sI", data, at)
            if tag == b"GRUP":
                require(size >= 24 and at + size <= end, "Invalid group extent")
                groups.append(at)
                walk(at + 24, at + size, depth + 1)
                at += size
            else:
                require(at + 24 + size <= end, "Invalid record extent")
                fid = struct.unpack_from("<I", data, at + 12)[0]
                require(fid not in records, "Duplicate record ID")
                records[fid] = (at, at + 24 + size)
                at += 24 + size
        require(at == end, "Unconsumed group bytes")

    walk(0, len(data), 0)
    require(0 in records and records[0][0] == 0 and data[:4] == b"TES4", "Missing initial TES4")
    return records, groups


def subrecords(data, start, end):
    result, at = [], start + 24
    require(not (struct.unpack_from("<I", data, start + 8)[0] & 0x40000), "Compressed target/header refused")
    while at < end:
        require(at + 6 <= end, "Truncated subrecord header")
        tag, size = struct.unpack_from("<4sH", data, at)
        require(tag != b"XXXX", "Unexpected extended target/header subrecord")
        require(at + 6 + size <= end, "Invalid subrecord extent")
        result.append((tag, at + 6, size))
        at += 6 + size
    require(at == end, "Unconsumed subrecord bytes")
    return result


def patch(data, manifest):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == PLUGIN, "Unexpected manifest")
    require(manifest["base025SHA256"] == BASE and manifest["target069SHA256"] == TARGET, "Unexpected manifest hashes")
    require(len(data) == manifest["bytes"] == 675893 and sha(data) == BASE, "Exact025 base hash/size required")
    edits = manifest["records"]
    require(len(edits) == 3 and {r["formKey"] for r in edits} == ALLOWED, "Exactly three distinct approved records required")
    records, groups = scan(data)
    header = subrecords(data, *records[0])
    masters = [data[p:p + n].rstrip(b"\0").decode("ascii") for tag, p, n in header if tag == b"MAST"]
    require(len(masters) == len(set(masters)) and PLUGIN not in masters, "Duplicate/unexpected master list")
    maps = masters + [PLUGIN]
    normalized = {}
    for fid, extent in records.items():
        if not fid:
            continue
        index = fid >> 24
        require(index < len(maps), "Invalid master index")
        key = f"{fid & 0xFFFFFF:06X}:{maps[index]}"
        require(key not in normalized, "Duplicate normalized record ID")
        normalized[key] = extent
    output = bytearray(data)
    changed_extents = []
    for edit in edits:
        require(edit["formKey"] in normalized, "Missing approved record")
        start, end = normalized[edit["formKey"]]
        record = data[start:end]
        require(record[:4] == b"REFR" and edit["recordType"] == "REFR", "Unexpected record type")
        require(sha(record) == edit["beforeRecordSHA256"] and sha(record[:24]) == edit["recordHeaderSHA256"], "Unexpected original record/header")
        parts = subrecords(data, start, end)
        tags = [tag for tag, p, n in parts]
        require(len(tags) == len(set(tags)), "Duplicate target subrecord")
        require([[tag.decode("ascii"), n] for tag, p, n in parts] == edit["subrecordShape"], "Unexpected target shape")
        fields = {tag: (p, n) for tag, p, n in parts}
        p, n = fields[b"EDID"]
        require(data[p:p + n] == edit["editorId"].encode("ascii") + b"\0", "Unexpected editor ID")
        p, n = fields[b"DATA"]
        before, after = struct.pack("<6f", *edit["beforePoseF32"]), struct.pack("<6f", *edit["afterPoseF32"])
        require(n == 24 and data[p:p + n] == before and before[12:] == after[12:], "Unexpected pose/rotation")
        output[p:p + 12] = after[:12]
        if b"XSCL" in fields:
            scale_at, scale_size = fields[b"XSCL"]
            old_scale, new_scale = struct.pack("<f", edit["beforeScaleF32"]), struct.pack("<f", edit["afterScaleF32"])
            require(scale_size == 4 and data[scale_at:scale_at + 4] == old_scale, "Unexpected original scale")
            if edit["formKey"] == "000880:TLMCommonwealthOpening141.esp":
                require(edit["fieldsChanged"] == ["DATA.xyz", "XSCL"] and edit["afterScaleF32"] == 1.5, "Only approved crate enlargement allowed")
                output[scale_at:scale_at + 4] = new_scale
            else:
                require(old_scale == new_scale and edit["fieldsChanged"] == ["DATA.xyz"], "Other scale changes refused")
        else:
            require(edit["beforeScaleF32"] is None and edit["afterScaleF32"] is None and edit["fieldsChanged"] == ["DATA.xyz"], "Unexpected scale insertion")
        require(sha(output[start:end]) == edit["afterRecordSHA256"], "Edited record does not match reviewed069")
        require(output[start:start + 24] == data[start:start + 24], "Record header changed")
        changed_extents.append((start, end))
    require(all(output[at:at + 24] == data[at:at + 24] for at in groups), "Group header changed")
    require(all(output[start:end] == data[start:end] for start, end in records.values() if (start, end) not in changed_extents), "Unselected record changed")
    require(len(output) == len(data) and sha(output) == TARGET, "Full output does not match reviewed069")
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW; overwrite refused")
        require(args.input.is_file() and args.input.stat().st_size == 675893, "Exact025 input size required")
        manifest = json.loads(Path(__file__).with_name("poses.json").read_text(encoding="utf-8"))
        result = patch(args.input.read_bytes(), manifest)
        # All parsing, record checks and the full target hash succeed BEFORE creating output.
        with args.output.open("xb") as target:
            target.write(result)
        print(json.dumps({"createdNewOutput": True, "bytes": len(result), "sha256": sha(result), "changedRecords": 3, "installed": False}))
    except (Refusal, ValueError, KeyError, TypeError, struct.error) as error:
        print("Refused: " + str(error), file=sys.stderr)
        return 2
    except OSError as error:
        print("I/O refused: " + type(error).__name__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
