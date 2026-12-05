"""Reproduce only the reviewed142 ->145 optional Ada private voice identity."""
import argparse
import json
from pathlib import Path
import struct
import sys
from apply_pose import PLUGIN, Refusal, require, scan, sha, subrecords

BASE = "DD9249059272537CC03A7D19FA959504E0BD6D04A2ABD287F422D5A5CBE2754B"
TARGET = "FE75B2CF21E071516B66878273D222B36C8E5556EBF844CE7BCE5CB8E80979DD"
QID, VID, DONOR = 0x020008FD, 0x03000894, 0x03000884


def rebuild(rec, parts, fid=None):
    body = b"".join(tag+struct.pack("<H",len(value))+value for tag,value in parts)
    return rec[:4]+struct.pack("<I",len(body))+rec[8:12]+struct.pack("<I",fid if fid is not None else struct.unpack_from("<I",rec,12)[0])+rec[16:24]+body


def patch(data, manifest, inverse=False):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == PLUGIN, "Unexpected manifest")
    require(manifest["parent142SHA256"] == BASE and manifest["candidate145SHA256"] == TARGET, "Unexpected pins")
    require(manifest["beforeBytes"] == 677281 and manifest["afterBytes"] == 677387, "Unexpected sizes")
    require(sha(data) == (TARGET if inverse else BASE) and len(data) == (677387 if inverse else 677281), "Exact pinned input required")
    records,groups = scan(data)
    def parts(fid):
        start,end = records[fid]
        return [(tag,data[p:p+n]) for tag,p,n in subrecords(data,start,end)]
    header = parts(0)
    require([v.rstrip(b"\0").decode("ascii") for t,v in header if t == b"MAST"] == ["Fallout4.esm","TheLastMeridian.esp","TLMWorldSlice.esp"], "Unexpected masters")
    require(sum(t == b"HEDR" for t,v in header) == 1 and struct.unpack("<fII",dict(header)[b"HEDR"]) == ((1.0,133,0x895) if inverse else (1.0,132,0x894)), "Unexpected header count/nextID")
    q = manifest["quest"]
    require(q["formKey"] == "0008FD:TLMWorldSlice.esp" and q["vmadHead"] == [6,2] and q["propertyCount"] == 128 and q["propertyCountOffset"] == 21 and q["propertyInsertOffset"] == 6542, "Unexpected exact quest VMAD schema")
    rec = data[records[QID][0]:records[QID][1]]
    prefix,target_prefix = ("after","before") if inverse else ("before","after")
    require(rec[:4] == b"QUST" and sha(rec) == q[prefix+"RecordSHA256"], "Unexpected quest record")
    qp = parts(QID)
    require(sum(t == b"VMAD" for t,v in qp) == 1, "Duplicate/missing quest VMAD")
    vm = dict(qp)[b"VMAD"]
    require(sha(vm) == q[prefix+"VMADSHA256"] and struct.unpack_from("<HHH",vm) == (6,2,1), "Unexpected VMAD hash/header")
    require(struct.unpack_from("<H",vm,6)[0] == 12 and vm[8:20] == b"TLM:Act1Walk", "Unexpected attached script identity")
    require(struct.unpack_from("<H",vm,21)[0] == (129 if inverse else 128), "Unexpected script property count")
    p = manifest["property"]
    require(p == {"name":"PikeRecordedVoice","kind":1,"state":1,"alias":-1,"targetFormKey":"000894:TLMCommonwealthOpening141.esp"}, "Only optional Ada property admitted")
    prop = struct.pack("<H",len(p["name"]))+p["name"].encode("ascii")+bytes([1,1])+struct.pack("<HhI",0,-1,VID)
    at = q["propertyInsertOffset"]
    if inverse:
        require(vm[at:at+len(prop)] == prop, "Unexpected appended property")
        require(sha(vm[at+len(prop):]) == q["oldTailSHA256"], "Alias/fragment tail changed")
        newvm = vm[:21]+struct.pack("<H",128)+vm[23:at]+vm[at+len(prop):]
    else:
        require(sha(vm[at:]) == q["oldTailSHA256"], "Alias/fragment tail changed")
        newvm = vm[:21]+struct.pack("<H",129)+vm[23:at]+prop+vm[at:]
    require(sha(newvm) == q[target_prefix+"VMADSHA256"], "Changed VMAD differs")
    newquest = rebuild(rec,[(t,newvm if t == b"VMAD" else v) for t,v in qp])
    require(sha(newquest) == q[target_prefix+"RecordSHA256"], "Changed quest differs")

    vt = manifest["voiceType"]
    require(vt["formKey"] == "000894:TLMCommonwealthOpening141.esp" and vt["donorFormKey"] == "000884:TLMCommonwealthOpening141.esp" and vt["editorId"] == "TLM_PRIVATE_VT_AdaPikeNoDefaultDialogue" and vt["flags"] == 2, "Only female/no-default Ada type admitted")
    donor = data[records[DONOR][0]:records[DONOR][1]]
    vp = parts(DONOR)
    require(donor[:4] == b"VTYP" and [t for t,v in vp] == [b"EDID",b"DNAM"] and dict(vp)[b"DNAM"] == b"\0", "Unexpected existing voice donor")
    newvt = rebuild(donor,[(t,vt["editorId"].encode("ascii")+b"\0" if t == b"EDID" else b"\2") for t,v in vp],VID)
    require(sha(newvt) == vt["recordSHA256"], "New voice type differs")
    if inverse:
        require(VID in records and data[records[VID][0]:records[VID][1]] == newvt, "Unexpected inverse type")
    else:
        require(VID not in records, "New voice ID collision")
    old_header = data[records[0][0]:records[0][1]]
    new_header = rebuild(old_header,[(t,struct.pack("<fII",1.0,132 if inverse else 133,0x894 if inverse else 0x895) if t == b"HEDR" else v) for t,v in header])
    hits = []
    def rewrite(start,end):
        out,offset = [],start
        while offset < end:
            tag,size = struct.unpack_from("<4sI",data,offset)
            if tag == b"GRUP":
                body = rewrite(offset+24,offset+size)
                if struct.unpack_from("<i",data,offset+12)[0] == 0 and data[offset+8:offset+12] == b"VTYP":
                    hits.append(offset)
                    if not inverse:
                        body += newvt
                out.append(tag+struct.pack("<I",24+len(body))+data[offset+8:offset+24]+body)
                offset += size
            else:
                fid = struct.unpack_from("<I",data,offset+12)[0]
                if not (inverse and fid == VID):
                    out.append(new_header if fid == 0 else newquest if fid == QID else data[offset:offset+24+size])
                offset += 24+size
        require(offset == end, "Rewrite boundary mismatch")
        return b"".join(out)
    output = rewrite(0,len(data))
    require(len(hits) == 1, "Exactly one existing VTYP group required")
    after,after_groups = scan(output)
    require(set(after) == (set(records)-{VID} if inverse else set(records)|{VID}), "Unexpected record inventory")
    require(len(groups) == len(after_groups) and all(data[a+8:a+24] == output[b+8:b+24] for a,b in zip(groups,after_groups)), "Group metadata changed")
    require(all(data[s:e] == output[after[f][0]:after[f][1]] for f,(s,e) in records.items() if f not in {0,QID,VID}), "Unrelated record changed")
    require(sha(output) == (BASE if inverse else TARGET), "Full output differs")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--inverse",action="store_true")
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW; overwrite refused")
        m = json.loads(Path(__file__).with_name("ada_voice145.json").read_text(encoding="utf-8"))
        data = args.input.read_bytes()
        result = patch(data,m,args.inverse)
        require(patch(result,m,not args.inverse) == data, "Complete inverse mismatch")
        with args.output.open("xb") as output:
            output.write(result)
        print(json.dumps({"createdNewOutput":True,"sha256":sha(result),"installed":False,"inverse":args.inverse}))
    except (Refusal,ValueError,KeyError,TypeError,IndexError,struct.error) as error:
        print("Refused: "+str(error),file=sys.stderr)
        return 2
    except OSError as error:
        print("I/O refused: "+type(error).__name__,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
