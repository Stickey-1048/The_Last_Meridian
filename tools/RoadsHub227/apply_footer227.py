"""Reproduce only the reviewed owned227 road-hub UI footer; exact input, NEW output."""
import argparse
import json
from pathlib import Path
import struct
import sys
# Reuse the repository's existing strict record/subrecord boundary parser.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"OpeningEvidencePresentation074"))
from apply_pose import Refusal, require, sha, scan, subrecords

BASE="F52B7AB214FFAF81A889FB63F08F7A1273BA05C9106494EB48796E0F3F3B4923"
TARGET="C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2"
FORM=0x010008A0
EXPECTED={'schemaVersion': 1, 'plugin': 'TheLastMeridian.esp', 'recordFormKey': '0008A0:TheLastMeridian.esp', 'runtimeRecordID': '010008A0', 'editorID': 'TLM_MSG_MB_Hub', 'parentSHA256': 'F52B7AB214FFAF81A889FB63F08F7A1273BA05C9106494EB48796E0F3F3B4923', 'targetSHA256': 'C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2', 'beforeRecordSHA256': 'ECD5AABC77575876985B903646D78C133447018F3873DA2C3F835510379009B6', 'afterRecordSHA256': 'DBBB336D311C4D6F77FB960E36C3A01146391755EBFC37D77CDBF6608997BAB2', 'oldFooter': 'Mercy briefing. Three roads and the qualified Four Flags entry are available.', 'newFooter': 'Ask about a road. You can decide where to travel afterward.'}

def patch(data,manifest,inverse=False):
    require(manifest==EXPECTED,"Exact reviewed footer manifest required")
    require(sha(data)==(TARGET if inverse else BASE),"Exact pinned input required")
    records,groups=scan(data)
    require(FORM in records,"Missing handoff message")
    start,end=records[FORM];record=data[start:end]
    require(record[:4]==b"MESG","Unexpected target type")
    require(sha(record)==manifest["afterRecordSHA256" if inverse else "beforeRecordSHA256"],"Unexpected target bytes")
    parts=subrecords(data,start,end)
    require([data[p:p+n]for tag,p,n in parts if tag==b"EDID"]==[b"TLM_MSG_MB_Hub\0"],"Unexpected or duplicate identity")
    require([data[p:p+n]for tag,p,n in parts if tag==b"ITXT"]==[b"The rail.\0",b"The river.\0",b"Red Hollow.\0",b"Not now.\0"],"Button order/wording changed")
    require(sum(tag==b"DESC"for tag,p,n in parts)==1,"Exactly one description required")
    old,new=(manifest["newFooter"],manifest["oldFooter"])if inverse else(manifest["oldFooter"],manifest["newFooter"])
    output_parts=[]
    for tag,pos,size in parts:
        value=data[pos:pos+size]
        if tag==b"DESC":
            require(value.count(old.encode("ascii"))==1,"Exact unique UI footer required")
            value=value.replace(old.encode("ascii"),new.encode("ascii"),1)
        output_parts.append(tag+struct.pack("<H",len(value))+value)
    payload=b"".join(output_parts)
    replacement=record[:4]+struct.pack("<I",len(payload))+record[8:24]+payload
    require(sha(replacement)==manifest["beforeRecordSHA256" if inverse else "afterRecordSHA256"],"Unexpected edited record")
    # This finite rewrite is the existing inquiry-directions172 producer pattern.
    def walk(a,z):
        chunks=[]
        while a<z:
            tag,size=struct.unpack_from("<4sI",data,a)
            if tag==b"GRUP":
                body=walk(a+24,a+size)
                chunks.append(tag+struct.pack("<I",len(body)+24)+data[a+8:a+24]+body);a+=size
            else:
                fid=struct.unpack_from("<I",data,a+12)[0]
                chunks.append(replacement if fid==FORM else data[a:a+24+size]);a+=24+size
        require(a==z,"Invalid rewrite boundary")
        return b"".join(chunks)
    output=walk(0,len(data));after,after_groups=scan(output)
    require(set(after)==set(records),"Record identities changed")
    for fid,(a,z)in records.items():
        x,y=after[fid];require(fid==FORM or data[a:z]==output[x:y],"Unselected record changed")
    require(len(groups)==len(after_groups),"Group count changed")
    require(all(data[a:a+4]+data[a+8:a+24]==output[b:b+4]+output[b+8:b+24]for a,b in zip(groups,after_groups)),"Unselected group metadata changed")
    require(sha(output)==(BASE if inverse else TARGET),"Full output differs from reviewed candidate")
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--inverse",action="store_true")
    args=parser.parse_args()
    try:
        require(not args.output.exists()and not args.output.is_symlink(),"Output must be NEW")
        require(args.input.is_file()and args.input.resolve()!=args.output.resolve(),"Distinct input file required")
        manifest=json.loads(Path(__file__).with_name("footer227.json").read_text(encoding="utf-8"))
        source=args.input.read_bytes();output=patch(source,manifest,args.inverse)
        require(patch(output,manifest,not args.inverse)==source,"Full inverse differs")
        with args.output.open("xb")as target:target.write(output)
        print(json.dumps({"SHA256":sha(output),"createdNewOutput":True,"installed":False}))
        return 0
    except(Refusal,KeyError,ValueError,TypeError,struct.error,OSError)as error:
        print("Refused: "+str(error),file=sys.stderr)
        return 2
if __name__=="__main__":raise SystemExit(main())
