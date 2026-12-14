"""120 reproduce reviewed three-prop bench kit on exact117. Creates NEW output only."""
from pathlib import Path
import argparse,json,struct,hashlib,sys
BASE='C871118AF938284390BDB6132BB8CF9D869C296E8A0FCCDD7FB766AF1842DC84'
TARGET='2AED06905F65BDC4C566B90A2ECDFF6298D1870B9ED3E10AC09AB716C6F5D052'
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
class Refusal(ValueError):pass
def require(ok,reason):
 if not ok:raise Refusal(reason)
def patch(data,manifest,inverse=False):
 require(manifest['schemaVersion']==1 and manifest['plugin']=='TLMCommonwealthOpening141.esp','Unexpected manifest')
 require(manifest['parent117SHA256']==BASE and manifest['candidate120SHA256']==TARGET,'Unexpected manifest pins')
 require(sha(data)==(TARGET if inverse else BASE),'Exact pinned input required')
 new={int(k,16):bytes.fromhex(v)for k,v in manifest['newReferencesHex'].items()};require(set(new)==set(range(0x3000891,0x3000894)),'Unexpected reference inventory');require(all(v[:4]==b'REFR' and struct.unpack_from('<I',v,12)[0]==k for k,v in new.items()),'Unexpected reference identity');ref=b''.join(new.values())
 before=bytes.fromhex(manifest['beforeHeaderHex']);after=bytes.fromhex(manifest['afterHeaderHex']);hits=[];removed=[]
 def walk(a,z):
  out=[]
  while a<z:
   require(a+24<=z,'Truncated record/group header');kind,size=struct.unpack_from('<4sI',data,a)
   if kind==b'GRUP':
    require(size>=24 and a+size<=z,'Invalid group boundary');body=walk(a+24,a+size)
    if struct.unpack_from('<Ii',data,a+8)==(0xDDE6,9):
     hits.append(a)
     if not inverse:body+=ref
    out.append(kind+struct.pack('<I',24+len(body))+data[a+8:a+24]+body);a+=size
   else:
    require(a+24+size<=z,'Invalid record boundary');fid=struct.unpack_from('<I',data,a+12)[0];rec=data[a:a+24+size]
    if fid==0:
     require(rec==(after if inverse else before),'Unexpected input header');rec=before if inverse else after
    if fid in new:
     require(inverse and rec==new[fid],'New ID collision or unexpected reference');removed.append(fid)
    else:out.append(rec)
    a+=24+size
  require(a==z,'Unexpected boundary');return b''.join(out)
 output=walk(0,len(data));require(len(hits)==1,'Exactly one target cell group required');require(len(removed)==(3 if inverse else 0),'Unexpected removal count');require(sha(output)==(BASE if inverse else TARGET),'Output differs from reviewed payload');return output
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--inverse',action='store_true');a=ap.parse_args()
 try:
  require(not a.output.exists()and not a.output.is_symlink(),'Output must be NEW; overwrite refused');require(a.input.is_file(),'Input must be a file');require(a.input.resolve()!=a.output.resolve(),'Input/output must differ');m=json.loads(Path(__file__).with_name('supplies120.json').read_text(encoding='utf-8'));source=a.input.read_bytes();result=patch(source,m,a.inverse);require(patch(result,m,not a.inverse)==source,'Complete inverse differs from exact input')
  with a.output.open('xb')as target:target.write(result)
  print(json.dumps({'createdNewOutput':True,'SHA256':sha(result),'installed':False,'inverse':a.inverse}));return 0
 except(Refusal,KeyError,TypeError,ValueError,struct.error,IndexError)as e:print('Refused: '+str(e),file=sys.stderr);return 2
 except OSError as e:print('I/O refused: '+type(e).__name__,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
