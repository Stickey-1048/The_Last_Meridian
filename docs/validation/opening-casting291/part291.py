"""Fixed-parent project-owned clue model delta; no game assets are distributed."""
from pathlib import Path
import argparse,hashlib,struct,importlib.util,sys
sys.dont_write_bytecode=True
PARENT='825D7F9E05568C10C2DD7B1FC77B1E19BF2011C9098A856438994EFED01C2FE5'
MAIN='C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
TARGET='A60A66C6833F33256C0A446CC3A6B91DA29404D5B9C99A336877B79F13549A31'
PARSER='85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C'
BASE='1B549A2077E22390145E9F940A823944BA66E93ADE54E5DF727D3390FE5903A2'
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
def require(c,m):
 if not c:raise ValueError(m)
def transform(data,main,p,inverse=False):
 rows,groups=p.scan(data);fid=0x1000835
 if not inverse:require(fid not in rows,'Occupied835 override')
 require(sha(data)==(TARGET if inverse else PARENT),'Wrong input hash')
 head=rows[0][0];v,c,n=struct.unpack('<fII',dict(p.tags(head))[b'HEDR']);require(v==1 and c==(178 if inverse else 177)and n==0x8B1,'Header contract')
 header=p.rebuild(head,[(k,struct.pack('<fII',v,c-1 if inverse else c+1,n)if k==b'HEDR'else val)for k,val in p.tags(head)])
 if not inverse:
  require(main is not None and sha(main)==MAIN,'Wrong project main')
  master,_=p.scan(main);base=master[fid][0];require(base[:4]==b'ACTI'and sha(base)==BASE,'Wrong835 donor')
  derived=p.rebuild(base,[(k,b'Props\\AutoParts\\AutoPart03.nif\0'if k==b'MODL'else struct.pack('<6h',-7,-14,0,7,7,5)if k==b'OBND'else val)for k,val in p.tags(base)])
  data=p.rewrite(data,{0:header});out=[];i=0;done=False
  while i<len(data):
   kind,size=struct.unpack_from('<4sI',data,i);ln=size if kind==b'GRUP'else size+24;chunk=data[i:i+ln]
   if kind==b'GRUP'and chunk[8:12]==b'ACTI'and struct.unpack_from('<i',chunk,12)[0]==0:require(not done,'Duplicate ACTI group');chunk=chunk[:4]+struct.pack('<I',size+len(derived))+chunk[8:]+derived;done=True
   if kind==b'GRUP'and chunk[8:12]==b'WRLD'and not done:out.append(b'GRUP'+struct.pack('<I',24+len(derived))+b'ACTI'+struct.pack('<i',0)+b'\0'*8+derived);done=True
   out.append(chunk);i+=ln
  require(done and i==len(data),'Missing WRLD/ACTI authority');result=b''.join(out)
  rr,_=p.scan(result);require(set(rr)==set(rows)|{fid}and all(rr[f]==q for f,q in rows.items()if f!=0),'Old records or paths changed')
 else:
  require(fid in rows and rows[fid][0][:4]==b'ACTI','Missing835 override')
  def walk(a,z):
   out=[]
   while a<z:
    kind,size=struct.unpack_from('<4sI',data,a)
    if kind==b'GRUP':
     b=walk(a+24,a+size)
     if b:out.append(kind+struct.pack('<I',24+len(b))+data[a+8:a+24]+b)
     a+=size
    else:
     f=struct.unpack_from('<I',data,a+12)[0]
     if f!=fid:out.append(header if f==0 else data[a:a+24+size])
     a+=24+size
   require(a==z,'Invalid inverse bounds');return b''.join(out)
  result=walk(0,len(data))
 require(sha(result)==(PARENT if inverse else TARGET),'Expected output hash')
 return result
def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['forward','inverse']);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--main',type=Path);ap.add_argument('--parser',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 try:
  require(not a.output.exists()and not a.output.is_symlink(),'Occupied output');require(a.output.resolve()!=a.input.resolve(),'Input overwrite');require(a.main is None or a.output.resolve()!=a.main.resolve(),'Main overwrite');require(sha(a.parser.read_bytes())==PARSER,'Wrong public parser')
  s=importlib.util.spec_from_file_location('bounded_plugin_bytes291',a.parser);p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
  original=a.input.read_bytes();result=transform(original,a.main.read_bytes()if a.main else None,p,a.mode=='inverse')
  if a.mode=='forward':require(transform(result,None,p,True)==original,'Whole inverse differs')
  a.output.parent.mkdir(parents=True,exist_ok=True)
  with a.output.open('xb')as f:f.write(result)
  print(sha(result))
 except(ValueError,OSError,KeyError,struct.error)as e:ap.error(str(e))
if __name__=='__main__':main()
