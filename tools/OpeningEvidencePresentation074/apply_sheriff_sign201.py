"""Build reviewed private sheriff-sign component from pinned179 addon and licensed assets. No installation."""
from pathlib import Path
import argparse,json,struct,sys,zlib
from derive_sign_assets201 import derive,need,sha,Refusal
BASE='1502832EB3A7618AC25EBAA6D12DD889DB221CAF405493E5A9A46EAD431703E3'
TARGET='24D5FA86236A147104783B6F7ECD01C3AFAEBF58BE195008D7B365943CF06089'
def patch(data,m,inverse=False):
 need(m['schemaVersion']==1 and m['plugin']=='TLMCommonwealthOpening141.esp','Manifest schema');need(m['parent179AddonSHA256']==BASE and m['candidate201AddonSHA256']==TARGET,'Manifest pins');need(sha(data)==(TARGET if inverse else BASE),'Exact private addon required');before=bytes.fromhex(m['beforeOwnedHeaderHex']);after=bytes.fromhex(m['afterOwnedHeaderHex']);stat=bytes.fromhex(m['newOwnedSTATRecordHex']);ref=bytes.fromhex(m['newOwnedREFRRecordHex']);need(stat[:4]==b'STAT'and struct.unpack_from('<I',stat,12)[0]==0x3000896,'STAT identity');need(ref[:4]==b'REFR'and struct.unpack_from('<I',ref,12)[0]==0x3000897,'REFR identity');statgroup=b'GRUP'+struct.pack('<I',24+len(stat))+b'STAT'+struct.pack('<i',0)+b'\0'*8+stat;insert=[];cellhits=[];removed=[];headers=[]
 def walk(a,z,depth=0):
  out=[]
  while a<z:
   need(a+24<=z,'Truncated record');kind,n=struct.unpack_from('<4sI',data,a)
   if kind==b'GRUP':
    need(n>=24 and a+n<=z,'Invalid group');label,typ=struct.unpack_from('<Ii',data,a+8);body=walk(a+24,a+n,depth+1)
    if depth==0 and data[a+8:a+12]==b'WRLD'and typ==0:
     insert.append(a)
     if not inverse:out.append(statgroup)
    if(label,typ)==(0xDDE6,9):
     cellhits.append(a)
     if not inverse:body+=ref
    if depth==0 and data[a+8:a+12]==b'STAT'and typ==0:need(inverse and not body,'Existing STAT group collision');a+=n;continue
    out.append(kind+struct.pack('<I',24+len(body))+data[a+8:a+24]+body);a+=n
   else:
    need(a+24+n<=z,'Invalid record boundary');fid=struct.unpack_from('<I',data,a+12)[0];rec=data[a:a+24+n]
    if fid==0:headers.append(a);need(rec==(after if inverse else before),'Header differs');rec=before if inverse else after
    if fid in[0x3000896,0x3000897]:need(inverse and rec==({0x3000896:stat,0x3000897:ref}[fid]),'Owned ID collision');removed.append(fid)
    else:out.append(rec)
    a+=24+n
  need(a==z,'Boundary mismatch');return b''.join(out)
 result=walk(0,len(data));need(len(insert)==len(cellhits)==len(headers)==1,'One world/cell/header required');need(len(removed)==(2 if inverse else 0),'Removal inventory');need(sha(result)==(BASE if inverse else TARGET),'Output hash differs');return result

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True,help='NEW private output directory');ap.add_argument('--game-data',type=Path,help='Licensed Fallout4 Data folder; forward only');ap.add_argument('--inverse',action='store_true');a=ap.parse_args()
 try:
  need(a.input.is_file(),'Input missing');need(not a.output.exists()and not a.output.is_symlink(),'Output must be NEW');need(a.output.resolve()!=a.input.resolve(),'Output/input differ');m=json.loads(Path(__file__).with_name('sheriff_sign201.json').read_text(encoding='utf8'));original=a.input.read_bytes();result=patch(original,m,a.inverse);need(patch(result,m,not a.inverse)==original,'Inverse failed before write');files={'TLMCommonwealthOpening141.esp':result}
  if not a.inverse:
   need(a.game_data is not None and a.game_data.is_dir(),'Licensed Data directory required');need(not a.output.resolve().is_relative_to(a.game_data.resolve()),'Do not output inside game Data');files.update(derive(a.game_data));texture=Path(__file__).resolve().parents[2]/'assets/meridian/signage/MercySheriff201_d.dds';b=texture.read_bytes();need(sha(b)==m['ownedTextureSHA256'],'Owned texture differs');files['Textures/TLM/Signs/MercySheriff184_d.dds']=b
   for path,pin in m['derivedPrivateFilesSHA256'].items():need(sha(files[path])==pin,'Private derived file differs')
  a.output.mkdir(parents=True,exist_ok=False)
  for path,b in files.items():
   dest=a.output/path;dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('xb')as f:f.write(b)
  print(json.dumps({'createdNewPrivateOutput':True,'inverse':a.inverse,'files':{k:sha(v)for k,v in files.items()},'installed':False,'uploadPrivateOutput':False},indent=2));return 0
 except(Refusal,KeyError,TypeError,ValueError,struct.error,IndexError,zlib.error)as e:print('Refused: '+str(e),file=sys.stderr);return 2
 except OSError as e:print('I/O refused: '+type(e).__name__,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
