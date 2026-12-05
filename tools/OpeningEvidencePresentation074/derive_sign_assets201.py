"""Derive PRIVATE plaque assets from user's licensed Fallout4 archives; never upload results."""
from pathlib import Path
import struct,zlib,hashlib
class Refusal(ValueError):pass
def need(ok,why):
 if not ok:raise Refusal(why)
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
def read_member(root,archive,member):
 path=root/archive
 with path.open('rb')as f:
  h=f.read(24);need(len(h)==24,'Archive header truncated');magic,ver,typ,count,off=struct.unpack('<4sI4sIQ',h);need(magic==b'BTDX'and ver==1 and typ==b'GNRL'and count<1000000,'Unsupported archive');rows=[struct.unpack('<I4sIIQIII',f.read(36))for _ in range(count)];f.seek(off)
  for row in rows:
   n=struct.unpack('<H',f.read(2))[0];name=f.read(n).decode().replace('\\','/').lower()
   if name!=member.lower():continue
   need(row[6]<1000000 and row[5]<1000000,'Unexpected member size');f.seek(row[4]);b=f.read(row[5]or row[6]);need(len(b)==(row[5]or row[6]),'Truncated member');b=zlib.decompress(b)if row[5]else b;need(len(b)==row[6],'Unpacked size differs');return b
 raise Refusal('Required licensed member missing')
def parts(n):
 p=n.index(b'\n')+1;ver,end,user,count,bs=struct.unpack_from('<IBIII',n,p);p+=17;need((ver,end,user,bs)==(0x14020007,1,12,130)and count<1000,'Unexpected NIF format')
 for _ in range(4):l=n[p];p+=1+l
 nt=struct.unpack_from('<H',n,p)[0];p+=2;types=[]
 for _ in range(nt):l=struct.unpack_from('<I',n,p)[0];p+=4;types.append(n[p:p+l].decode());p+=l
 ids=struct.unpack_from('<'+'H'*count,n,p);p+=2*count;sizes=struct.unpack_from('<'+'I'*count,n,p);p+=4*count;start=p;ns,maxs=struct.unpack_from('<II',n,p);p+=8;need(ns<1000,'Unexpected string count');strings=[]
 for _ in range(ns):l=struct.unpack_from('<I',n,p)[0];p+=4;strings.append(n[p:p+l].decode());p+=l
 endstrings=p;ng=struct.unpack_from('<I',n,p)[0];p+=4+4*ng;blocks=[]
 for typ,size in zip(ids,sizes):need(p+size<=len(n),'NIF block boundary');blocks.append((types[typ],p,n[p:p+size]));p+=size
 return strings,start,endstrings,blocks

def derive(root):
 n=read_member(root,'Fallout4 - Meshes.ba2','meshes/setdressing/signage/signwrightsinn01.nif');need(sha(n)=='5073714D2FEF58C7EF07AA8B1D0B4BF359D78E92BA4787270D0CDBE9F257800C','Licensed donor NIF differs');strings,ss,se,blocks=parts(n);old='materials\\SetDressing\\Signage\\SignStores01.BGSM';new='materials\\TLM\\Signs\\MercySheriff184.bgsm';need(strings.count(old)==1,'Unique donor material required');st=[new if v==old else v for v in strings];table=struct.pack('<II',len(st),max(len(x.encode())for x in st))+b''.join(struct.pack('<I',len(x.encode()))+x.encode()for x in st);patch=bytearray(n);changed=0
 for typ,at,b in blocks:
  if typ not in['BSTriShape','BSSubIndexTriShape']:continue
  extra=struct.unpack_from('<I',b,4)[0];o=100+4*extra;desc=struct.unpack_from('<Q',b,o)[0];stride=(desc&15)*4;nt,nv,ln=struct.unpack_from('<IHI',b,o+8);start=o+18;uv=((desc>>8)&15)*4;need(stride==20 and uv==8 and nv==184,'Donor vertex schema differs');v=[struct.unpack_from('<3e',b,start+i*stride)for i in range(nv)];mins=[min(p[j]for p in v)for j in range(3)];maxs=[max(p[j]for p in v)for j in range(3)];mid=(mins[0]+maxs[0])/2
  for i,(x,y,z)in enumerate(v):
   u=(y-mins[1])/(maxs[1]-mins[1])if x>=mid else(maxs[1]-y)/(maxs[1]-mins[1]);w=(maxs[2]-z)/(maxs[2]-mins[2]);pos=at+start+i*stride+uv;patch[pos:pos+4]=struct.pack('<2e',max(0,min(1,u)),max(0,min(1,w)));changed+=1
 need(changed==184,'UV count differs');mesh=bytes(patch[:ss])+table+bytes(patch[se:]);need(sha(mesh)=='BC3FCDEEC8E50C1402EB2D6C1AEF0BE718F0A009389C0E1FE79A651D8AB10018','Derived mesh differs')
 bg=read_member(root,'Fallout4 - Materials.ba2','materials/setdressing/signage/signstores01.bgsm');need(sha(bg)=='0DAE1A28B4F911CDDF7BE09430B88340E23F7105CD24D17016991EF68279E9DE','Licensed donor material differs');old=b'setdressing/signage/signstores01_d.dds\0';new=b'TLM/Signs/MercySheriff184_d.dds\0';need(struct.unpack_from('<I',bg,63)[0]==len(old)and bg[67:67+len(old)]==old,'Diffuse field differs');material=bg[:63]+struct.pack('<I',len(new))+new+bg[67+len(old):];need(sha(material)=='2102F3A593500DBDB9EDD4CDB738012F1558A3DF996BE7247FE8661D9453B804','Derived material differs');return{'Meshes/TLM/Signs/MercySheriff184.nif':mesh,'Materials/TLM/Signs/MercySheriff184.bgsm':material}
