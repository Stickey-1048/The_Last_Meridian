"""150 add exact reviewed rail895 while preserving145Ada voice894. Creates NEW output only."""
from pathlib import Path
import argparse,json,struct,hashlib,sys
BASE='FE75B2CF21E071516B66878273D222B36C8E5556EBF844CE7BCE5CB8E80979DD'
TARGET='D0BD8B867BC675FF4C75AF96879E2E5EEF418CE0A69740C0DFDB87C2A41588DB'
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
class Refusal(ValueError):pass
def require(ok,reason):
 if not ok:raise Refusal(reason)
def patch(data,manifest,inverse=False):
 require(manifest['schemaVersion']==1 and manifest['plugin']=='TLMCommonwealthOpening141.esp','Unexpected manifest')
 require(manifest['parent145SHA256']==BASE and manifest['candidate150SHA256']==TARGET,'Unexpected manifest pins')
 require(sha(data)==(TARGET if inverse else BASE),'Exact pinned input required')
 ref=bytes.fromhex(manifest['newReferenceHex']);require(ref[:4]==b'REFR'and struct.unpack_from('<I',ref,12)[0]==0x3000895,'Unexpected new reference')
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
    if fid==0x3000895:
     require(inverse and rec==ref,'New ID collision or unexpected reference');removed.append(fid)
    else:out.append(rec)
    a+=24+size
  require(a==z,'Unexpected boundary');return b''.join(out)
 output=walk(0,len(data));require(len(hits)==1,'Exactly one target cell group required');require(len(removed)==(1 if inverse else 0),'Unexpected removal count');require(sha(output)==(BASE if inverse else TARGET),'Output differs from reviewed payload');return output
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--inverse',action='store_true');a=ap.parse_args()
 try:
  require(not a.output.exists()and not a.output.is_symlink(),'Output must be NEW; overwrite refused');require(a.input.is_file(),'Input must be a file');require(a.input.resolve()!=a.output.resolve(),'Input/output must differ');m=json.loads(Path(__file__).with_name('compose150.json').read_text(encoding='utf-8'));source=a.input.read_bytes();result=patch(source,m,a.inverse);require(patch(result,m,not a.inverse)==source,'Complete inverse differs from exact input')
  with a.output.open('xb')as target:target.write(result)
  print(json.dumps({'createdNewOutput':True,'SHA256':sha(result),'installed':False,'inverse':a.inverse}));return 0
 except(Refusal,KeyError,TypeError,ValueError,struct.error,IndexError)as e:print('Refused: '+str(e),file=sys.stderr);return 2
 except OSError as e:print('I/O refused: '+type(e).__name__,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
