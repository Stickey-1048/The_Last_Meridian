"""Reproduce only the reviewed075/079 ->080 placed-part rotation-X correction."""
import argparse
import json
from pathlib import Path
import struct
import sys

from apply_pose import PLUGIN, Refusal, require, scan, sha, subrecords

BASE = "E3EF2CC595A0D84357B59436A48CFF9769E1B98B7C9C2CAFB485BB751FC3FD84"
TARGET = "F71C079C3149326729C72CF2DBA85D495C5E10FDBDE082F471BF5FAFF2D91759"
KEY = "000903:TLMWorldSlice.esp"


def patch(data, manifest):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == PLUGIN, "Unexpected manifest")
    require(manifest["base079SHA256"] == BASE and manifest["target080SHA256"] == TARGET, "Unexpected manifest hashes")
    require(len(data) == manifest["bytes"] == 675893 and sha(data) == BASE, "Exact079 base hash/size required")
    edit = manifest["record"]
    require(edit["formKey"] == KEY and edit["recordType"] == "REFR" and edit["fieldsChanged"] == ["DATA.rotationX"], "Only approved903 rotation-X permitted")
    records, groups = scan(data)
    header = subrecords(data, *records[0])
    masters = [data[p:p + n].rstrip(b"\0").decode("ascii") for tag, p, n in header if tag == b"MAST"]
    require(len(masters) == len(set(masters)) and PLUGIN not in masters, "Duplicate/unexpected master list")
    maps, normalized = masters + [PLUGIN], {}
    for fid, extent in records.items():
        if not fid:
            continue
        require(fid >> 24 < len(maps), "Invalid master index")
        key = f"{fid & 0xFFFFFF:06X}:{maps[fid >> 24]}"
        require(key not in normalized, "Duplicate normalized record ID")
        normalized[key] = extent
    require(KEY in normalized, "Missing approved reference")
    start, end = normalized[KEY]
    record = data[start:end]
    require(record[:4] == b"REFR" and sha(record) == edit["beforeRecordSHA256"] and sha(record[:24]) == edit["recordHeaderSHA256"], "Unexpected original record/header")
    parts = subrecords(data, start, end)
    tags = [t for t, p, n in parts]
    require(len(tags) == len(set(tags)), "Duplicate target subrecord")
    require([[t.decode("ascii"), n] for t, p, n in parts] == edit["subrecordShape"], "Unexpected target shape")
    fields = {t: (p, n) for t, p, n in parts}
    p, n = fields[b"EDID"]
    require(data[p:p + n] == edit["editorId"].encode("ascii") + b"\0", "Unexpected editor ID")
    p, n = fields[b"DATA"]
    before = struct.pack("<6f", *edit["beforePoseF32"])
    after = struct.pack("<6f", *edit["afterPoseF32"])
    require(n == 24 and data[p:p + n] == before, "Unexpected original pose")
    require(before[:12] == after[:12] and before[16:] == after[16:], "Only rotation-X may change")
    output = bytearray(data)
    output[p + 12:p + 16] = after[12:16]
    require(sha(output[start:end]) == edit["afterRecordSHA256"], "Edited record does not match reviewed080")
    inverse = bytearray(output)
    inverse[p + 12:p + 16] = before[12:16]
    require(inverse == data, "Byte outside rotation-X changed")
    require(all(output[a:a + 24] == data[a:a + 24] for a in groups), "Group header changed")
    require(all(output[s:e] == data[s:e] for s, e in records.values() if (s, e) != (start, end)), "Unselected record changed")
    require(len(output) == len(data) and sha(output) == TARGET, "Full output does not match reviewed080")
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW; overwrite refused")
        require(args.input.is_file() and args.input.stat().st_size == 675893, "Exact079 input size required")
        manifest = json.loads(Path(__file__).with_name("part080.json").read_text(encoding="utf-8"))
        result = patch(args.input.read_bytes(), manifest)
        with args.output.open("xb") as target:
            target.write(result)
        print(json.dumps({"createdNewOutput": True, "bytes": len(result), "sha256": sha(result), "changedRecords": 1, "installed": False}))
    except (Refusal, ValueError, KeyError, TypeError, struct.error) as error:
        print("Refused: " + str(error), file=sys.stderr)
        return 2
    except OSError as error:
        print("I/O refused: " + type(error).__name__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
