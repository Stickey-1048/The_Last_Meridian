"""Reproduce only the reviewed095 ->106 six passive roadside rock references."""
import argparse
import json
from pathlib import Path
import struct
import sys
from apply_pose import PLUGIN, Refusal, require, scan, sha, subrecords

BASE = "A7557399DD1325DE9F84580A5D0193F9274C5E27F62481AE57AFFB72B8698A1A"
TARGET = "D18A69CFBFC07C18826E349C8AE8C6E3B27BB86E04839FD0BDFE8B862BCEB600"
OWN = "TLMCommonwealthOpening141.esp"
EXPECTED = {2186: (194459, 'LowerLip'), 2187: (194459, 'RoadsideLip'), 2188: (194459, 'BendToe'), 2189: (194459, 'RockSide'), 2190: (194459, 'UpperRise'), 2191: (194459, 'WoodlandLandmark')}


def patch(data, manifest):
    require(manifest["schemaVersion"] == 1 and manifest["plugin"] == PLUGIN, "Unexpected manifest")
    require(manifest["base095SHA256"] == BASE and manifest["target106SHA256"] == TARGET, "Unexpected manifest hashes")
    require(len(data) == manifest["beforeBytes"] == 676220 and sha(data) == BASE, "Exact095 base required")
    records, groups = scan(data)
    hs, he = records[0]
    hp = subrecords(data, hs, he)
    masters = [data[p:p+n].rstrip(b"\0").decode("ascii") for t,p,n in hp if t == b"MAST"]
    require(len(masters) == len(set(masters)) and OWN not in masters and masters[0] == "Fallout4.esm", "Unexpected masters")
    own_index = len(masters)
    require(own_index == 3 and manifest["templateFormKey"] == "000850:" + OWN, "Unexpected template binding")
    template_id = own_index << 24 | 0x850
    require(template_id in records, "Missing owned template")
    ts, te = records[template_id]
    template = data[ts:te]
    tp = subrecords(data, ts, te)
    require(template[:4] == b"REFR" and struct.unpack_from("<I", template, 8)[0] == 0, "Unexpected template type/flags")
    require([t for t,p,n in tp] == [b"EDID", b"NAME", b"DATA"] and sha(template) == manifest["templateRecordSHA256"], "Unexpected template shape/hash")
    require(sha(data[hs:he]) == manifest["beforeHeaderSHA256"], "Unexpected header")
    hedr = [(p,n) for t,p,n in hp if t == b"HEDR"]
    require(len(hedr) == 1 and hedr[0][1] == 12, "Unexpected HEDR shape")
    pos = hedr[0][0]
    require(struct.unpack_from("<fII", data, pos) == (1.0,122,0x88A), "Unexpected count/nextID")
    header = bytearray(data[hs:he])
    header[pos+4:pos+12] = struct.pack("<II",128,0x890)
    require(sha(header) == manifest["afterHeaderSHA256"], "Unexpected edited header")
    edits = manifest["records"]
    require(len(edits) == 6, "Exactly six references required")
    new = {}
    for local, edit in zip(EXPECTED, edits):
        base, role = EXPECTED[local]
        fid = own_index << 24 | local
        require(fid not in records and fid not in new, "New ID collision")
        require(edit["formKey"] == f"{local:06X}:" + OWN and edit["baseFormKey"] == f"{base:06X}:Fallout4.esm" and edit["editorId"] == "TLM_VERGE106_" + role, "Unexpected reference/base identity")
        parts = [(b"EDID",edit["editorId"].encode("ascii")+b"\0"),(b"NAME",struct.pack("<I",base)),(b"DATA",struct.pack("<6f",*edit["poseF32"])),(b"XSCL",struct.pack("<f",edit["scaleF32"]))]
        body = b"".join(t+struct.pack("<H",len(v))+v for t,v in parts)
        rec = template[:4]+struct.pack("<I",len(body))+template[8:12]+struct.pack("<I",fid)+template[16:24]+body
        require(sha(rec) == edit["recordSHA256"], "New reference differs from reviewed106")
        new[fid] = rec

    def rewrite(source, header_bytes, append_bytes=b"", remove=()):
        hits = []
        def walk(start,end):
            out = []
            at = start
            while at < end:
                tag,size = struct.unpack_from("<4sI", source, at)
                if tag == b"GRUP":
                    body = walk(at+24,at+size)
                    if struct.unpack_from("<Ii",source,at+8) == (0xDDE6,9):
                        hits.append(at)
                        # The unchanged template must belong to this exact group path.
                        if append_bytes:
                            require(at+24 <= ts < te <= at+size, "Template outside target cell group")
                            body += append_bytes
                    out.append(tag+struct.pack("<I",24+len(body))+source[at+8:at+24]+body)
                    at += size
                else:
                    fid = struct.unpack_from("<I",source,at+12)[0]
                    if fid not in remove:
                        out.append(header_bytes if fid == 0 else source[at:at+24+size])
                    at += 24+size
            require(at == end, "Unexpected rewrite boundary")
            return b"".join(out)
        result = walk(0,len(source))
        require(len(hits) == 1, "Exactly one target temporary-cell group required")
        return result

    output = rewrite(data,bytes(header),b"".join(new.values()))
    after, after_groups = scan(output)
    require(set(after) == set(records)|set(new), "Unexpected record inventory")
    require(len(groups) == len(after_groups) and all(data[a+8:a+24] == output[b+8:b+24] for a,b in zip(groups,after_groups)), "Group metadata changed")
    require(all(data[s:e] == output[after[fid][0]:after[fid][1]] for fid,(s,e) in records.items() if fid), "Old record changed")
    require(rewrite(output,data[hs:he],remove=set(new)) == data, "Complete inverse differs")
    require(len(output) == manifest["afterBytes"] == 676843 and sha(output) == TARGET, "Full output differs from reviewed106")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "Output must be NEW; overwrite refused")
        require(args.input.is_file() and args.input.stat().st_size == 676220, "Exact095 input size required")
        manifest = json.loads(Path(__file__).with_name("verge106.json").read_text(encoding="utf-8"))
        result = patch(args.input.read_bytes(),manifest)
        with args.output.open("xb") as target:
            target.write(result)
        print(json.dumps({"createdNewOutput":True,"sha256":sha(result),"newReferences":6,"installed":False}))
    except (Refusal,ValueError,KeyError,TypeError,struct.error,IndexError) as error:
        print("Refused: "+str(error),file=sys.stderr)
        return 2
    except OSError as error:
        print("I/O refused: "+type(error).__name__,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
