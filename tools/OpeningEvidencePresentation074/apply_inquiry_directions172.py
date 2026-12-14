"""Two owned first-inquiry objective captions only; exact-parent, NEW-output recipe."""
import argparse
import json
from pathlib import Path
import struct
import sys
from apply_pose import Refusal, require, sha, scan, subrecords

BASE = "8C390153C4A3E9E65511B3A46EA9DB490B0A8D162FD82880704AB5F892FF58EE"
TARGET = "A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD"
FORM = 0x02000B6B
EDITS = {
 10: ("Ask Ada Pike about the railway's brake repairs", "Ask Ada Pike in Mercy Crossing when the railway last bought brake shoes"),
 20: ("Tell Pritchard what Ada said", "Return to Pritchard's cabin in Mercy Crossing with Ada's account"),
}


def patch(data, manifest, inverse=False):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == "TLMWorldSlice.esp", "Unexpected recipe")
    require(manifest["parentSHA256"] == BASE and manifest["targetSHA256"] == TARGET, "Unexpected pins")
    require(manifest["questFormKey"] == "000B6B:TLMWorldSlice.esp" and manifest["questRuntimeRecordID"] == "02000B6B", "Unexpected quest")
    require(manifest["editorId"] == "TLM_FirstBrakeInquiry", "Unexpected identity")
    require(manifest["objectives"] == [{"id": k, "before": a, "after": b} for k, (a, b) in EDITS.items()], "Unexpected caption edits")
    require(sha(data) == (TARGET if inverse else BASE), "Exact pinned input required")
    records, _ = scan(data)
    require(FORM in records, "Missing inquiry quest")
    start, end = records[FORM]
    record = data[start:end]
    require(record[:4] == b"QUST", "Unexpected target type")
    require(sha(record) == manifest["afterRecordSHA256" if inverse else "beforeRecordSHA256"], "Unexpected quest bytes")
    parts = subrecords(data, start, end)
    edids = [data[p:p+n] for tag, p, n in parts if tag == b"EDID"]
    require(edids == [b"TLM_FirstBrakeInquiry\0"], "Unexpected or duplicate editor identity")
    output_parts, objective, hits = [], None, []
    for tag, pos, size in parts:
        value = data[pos:pos+size]
        if tag == b"QOBJ":
            require(size == 2, "Unexpected objective index shape")
            objective = struct.unpack("<H", value)[0]
        if tag == b"NNAM":
            require(objective in EDITS and objective not in hits, "Unexpected or duplicate objective caption")
            before, after = EDITS[objective]
            old, new = (after, before) if inverse else (before, after)
            require(value == old.encode("ascii") + b"\0", "Original objective text differs")
            value = new.encode("ascii") + b"\0"
            hits.append(objective)
        output_parts.append(tag + struct.pack("<H", len(value)) + value)
    require(hits == [10, 20], "Both exact objectives required")
    payload = b"".join(output_parts)
    replacement = record[:4] + struct.pack("<I", len(payload)) + record[8:24] + payload
    require(sha(replacement) == manifest["beforeRecordSHA256" if inverse else "afterRecordSHA256"], "Unexpected edited quest")
    def walk(a, z):
        chunks = []
        while a < z:
            tag, size = struct.unpack_from("<4sI", data, a)
            if tag == b"GRUP":
                body = walk(a+24, a+size)
                chunks.append(tag + struct.pack("<I", len(body)+24) + data[a+8:a+24] + body)
                a += size
            else:
                fid = struct.unpack_from("<I", data, a+12)[0]
                chunks.append(replacement if fid == FORM else data[a:a+24+size])
                a += 24+size
        require(a == z, "Invalid rewrite boundary")
        return b"".join(chunks)
    output = walk(0, len(data))
    after_records, _ = scan(output)
    require(set(after_records) == set(records), "Record identities changed")
    for fid, (a, z) in records.items():
        x, y = after_records[fid]
        require(fid == FORM or data[a:z] == output[x:y], "Unselected record changed")
    require(sha(output) == (BASE if inverse else TARGET), "Full output differs from reviewed candidate")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW")
        require(args.input.is_file() and args.input.resolve() != args.output.resolve(), "Distinct input file required")
        manifest = json.loads(Path(__file__).with_name("inquiry_directions172.json").read_text(encoding="utf-8"))
        source = args.input.read_bytes()
        output = patch(source, manifest, args.inverse)
        require(patch(output, manifest, not args.inverse) == source, "Full inverse differs")
        with args.output.open("xb") as target:
            target.write(output)
        print(json.dumps({"SHA256": sha(output), "createdNewOutput": True, "installed": False}))
        return 0
    except (Refusal, KeyError, ValueError, TypeError, struct.error, OSError) as error:
        print("Refused: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
