"""Exact123 ->136 sparse shelf and existing-owned footing edits; no assets/install."""
import argparse
import json
from pathlib import Path
import struct
import sys
import zlib
from apply_pose import PLUGIN, Refusal, require, scan, sha, subrecords

BASE = "2AED06905F65BDC4C566B90A2ECDFF6298D1870B9ED3E10AC09AB716C6F5D052"
TARGET = "DD9249059272537CC03A7D19FA959504E0BD6D04A2ABD287F422D5A5CBE2754B"
WORLD = "TLMWorldSlice.esp"
OWN = PLUGIN
ALLOWED = {
    "0008FE:"+WORLD: ("ACHR",[2]), "000B57:"+WORLD: ("REFR",[2]),
    "000880:"+OWN: ("REFR",[2,3,4]),
    **{f"{fid:06X}:"+WORLD: ("REFR",list(range(6))) for fid in [0x8FF,0x901,0x902,0x903,0x904]},
    "000887:"+OWN: ("REFR",[2,3,4]),
    **{f"{fid:06X}:"+OWN: ("REFR",[0,1,2,3,4]) for fid in [0x888,0x889]},
    **{f"{fid:06X}:"+OWN: ("REFR",[2,3,4]) for fid in [0x88A,0x88B,0x88C,0x88D]},
    "000900:"+WORLD: ("REFR",[2]), "000918:"+WORLD: ("REFR",[2]),
    "000810:"+OWN: ("REFR",[0,1,2,3,4]), "000811:"+OWN: ("REFR",[0,1,2]),
}


def payload_parts(body):
    result, at = [], 0
    while at < len(body):
        require(at+6 <= len(body), "Truncated LAND subrecord")
        tag,size = struct.unpack_from("<4sH",body,at)
        require(tag != b"XXXX" and at+6+size <= len(body), "Unexpected LAND field boundary")
        result.append((tag,at+6,size))
        at += 6+size
    require(at == len(body), "Unconsumed LAND payload")
    return result


def transform(data, manifest, inverse=False):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == PLUGIN, "Unexpected manifest")
    require(manifest["parent123SHA256"] == BASE and manifest["candidate136SHA256"] == TARGET, "Unexpected pins")
    require(manifest["beforeBytes"] == 677264 and manifest["afterBytes"] == 677281, "Unexpected sizes")
    require(len(data) == (677281 if inverse else 677264) and sha(data) == (TARGET if inverse else BASE), "Exact pinned input required")
    records, groups = scan(data)
    hp = subrecords(data,*records[0])
    masters = [data[p:p+n].rstrip(b"\0").decode("ascii") for t,p,n in hp if t == b"MAST"]
    require(masters == ["Fallout4.esm","TheLastMeridian.esp",WORLD], "Unexpected master identities")
    names, normalized = masters+[OWN], {}
    for fid,extent in records.items():
        if not fid:
            continue
        require(fid>>24 < len(names), "Invalid master index")
        key = f"{fid&0xFFFFFF:06X}:{names[fid>>24]}"
        require(key not in normalized, "Duplicate normalized ID")
        normalized[key] = (fid,*extent)
    prefix = "after" if inverse else "before"
    target_prefix = "before" if inverse else "after"
    edits = manifest["poses"]
    require(len(edits) == 19 and {e["formKey"] for e in edits} == set(ALLOWED), "Exactly19 approved poses required")
    replacements = {}
    for edit in edits:
        key = edit["formKey"]
        require(key in normalized, "Missing owned reference")
        fid,start,end = normalized[key]
        rec = data[start:end]
        kind,indices = ALLOWED[key]
        require(rec[:4] == kind.encode("ascii") and edit["recordType"] == kind and edit["changedFloatIndices"] == indices, "Unexpected type/pose field mask")
        require(sha(rec) == edit[prefix+"RecordSHA256"] and sha(rec[:24]) == edit["recordHeaderSHA256"], "Unexpected reference/header")
        parts = subrecords(data,start,end)
        require([[t.decode("ascii"),n] for t,p,n in parts] == edit["subrecordShape"], "Unexpected reference shape")
        require(sum(t == b"EDID" for t,p,n in parts) == 1 and sum(t == b"DATA" for t,p,n in parts) == 1, "Duplicate/missing target field")
        fields = {t:(p,n) for t,p,n in parts}
        p,n = fields[b"EDID"]
        require(data[p:p+n] == edit["editorId"].encode("ascii")+b"\0", "Unexpected editor ID")
        p,n = fields[b"DATA"]
        old = struct.pack("<6f",*edit[prefix+"PoseF32"])
        new = struct.pack("<6f",*edit[target_prefix+"PoseF32"])
        require(n == 24 and data[p:p+n] == old, "Unexpected original pose")
        require([i for i in range(6) if old[4*i:4*i+4] != new[4*i:4*i+4]] == indices, "Unexpected changed float inventory")
        edited = bytearray(rec)
        for i in indices:
            edited[p-start+4*i:p-start+4*i+4] = new[4*i:4*i+4]
        require(sha(edited) == edit[target_prefix+"RecordSHA256"], "Edited pose differs")
        replacements[fid] = bytes(edited)

    land = manifest["land"]
    require(land["formKey"] == "00F29B:Fallout4.esm" and land["recordType"] == "LAND" and land["compressionLevel"] == 6 and land["payloadBytes"] == 19626, "Unexpected LAND identity/shape")
    fid,start,end = normalized[land["formKey"]]
    rec = data[start:end]
    require(rec[:4] == b"LAND" and struct.unpack_from("<I",rec,8)[0] == 0x40000, "Unexpected LAND type/compression flags")
    require(sha(rec) == land[prefix+"RecordSHA256"] and sha(rec[8:24]) == land["headerTailSHA256"], "Unexpected LAND/header")
    require(struct.unpack_from("<I",rec,24)[0] == 19626, "Unexpected uncompressed length")
    body = zlib.decompress(rec[28:])
    require(len(body) == 19626 and sha(body) == land[prefix+"PayloadSHA256"], "Unexpected LAND payload")
    parts = payload_parts(body)
    require([[t.decode("ascii"),n] for t,p,n in parts] == land["subrecordShape"], "Unexpected LAND subrecords")
    require(len(land["fields"]) == 2 and {f["tag"] for f in land["fields"]} == {"VHGT","VNML"}, "Only height/normal fields permitted")
    edited_body = bytearray(body)
    for field in land["fields"]:
        tag = field["tag"].encode("ascii")
        matched = [(p,n) for t,p,n in parts if t == tag]
        require(len(matched) == 1, "Duplicate/missing LAND target field")
        p,n = matched[0]
        count = 19 if tag == b"VHGT" else 103
        require(n == field["bytes"] == (1096 if tag == b"VHGT" else 3267) and len(field["changedBytes"]) == count, "Unexpected sparse mask size")
        offsets = []
        for triple in field["changedBytes"]:
            require(len(triple) == 3 and all(type(v) is int for v in triple), "Integer sparse triples required")
            index,before,after = triple
            require((4 <= index < 1093 if tag == b"VHGT" else 0 <= index < 3267) and 0 <= before <= 255 and 0 <= after <= 255 and before != after, "Sparse field bounds refused")
            old,new = (after,before) if inverse else (before,after)
            require(body[p+index] == old, "Sparse original byte mismatch")
            edited_body[p+index] = new
            offsets.append(index)
        require(offsets == sorted(set(offsets)), "Duplicate/unordered sparse offsets")
    require(sha(edited_body) == land[target_prefix+"PayloadSHA256"], "Edited LAND payload differs")
    packed = struct.pack("<I",len(edited_body))+zlib.compress(bytes(edited_body),6)
    edited_land = rec[:4]+struct.pack("<I",len(packed))+rec[8:24]+packed
    require(sha(edited_land) == land[target_prefix+"RecordSHA256"], "Compressed LAND differs; compatible zlib output required")
    replacements[fid] = edited_land

    def rewrite(start,end):
        out,at = [],start
        while at < end:
            tag,size = struct.unpack_from("<4sI",data,at)
            if tag == b"GRUP":
                body = rewrite(at+24,at+size)
                out.append(tag+struct.pack("<I",24+len(body))+data[at+8:at+24]+body)
                at += size
            else:
                form_id = struct.unpack_from("<I",data,at+12)[0]
                out.append(replacements.get(form_id,data[at:at+24+size]))
                at += 24+size
        require(at == end, "Invalid rewrite boundary")
        return b"".join(out)
    output = rewrite(0,len(data))
    after,after_groups = scan(output)
    require(set(after) == set(records) and len(groups) == len(after_groups), "Record/group inventory changed")
    require(all(data[a+8:a+24] == output[b+8:b+24] for a,b in zip(groups,after_groups)), "Non-size group metadata changed")
    require(all(data[s:e] == output[after[f][0]:after[f][1]] for f,(s,e) in records.items() if f not in replacements), "Unselected record changed")
    require(sha(output) == (BASE if inverse else TARGET) and len(output) == (677264 if inverse else 677281), "Full output differs")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--inverse",action="store_true")
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW; overwrite refused")
        manifest = json.loads(Path(__file__).with_name("shelf136.json").read_text(encoding="utf-8"))
        data = args.input.read_bytes()
        result = transform(data,manifest,args.inverse)
        require(transform(result,manifest,not args.inverse) == data, "Complete inverse mismatch")
        with args.output.open("xb") as target:
            target.write(result)
        print(json.dumps({"createdNewOutput":True,"sha256":sha(result),"installed":False,"inverse":args.inverse}))
    except (Refusal,ValueError,KeyError,TypeError,struct.error,zlib.error,IndexError) as error:
        print("Refused: "+str(error),file=sys.stderr)
        return 2
    except OSError as error:
        print("I/O refused: "+type(error).__name__,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
