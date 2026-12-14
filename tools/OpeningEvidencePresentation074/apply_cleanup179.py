"""179 bounded porch vines. Derives native overrides from user master; exclusive NEW output."""
from pathlib import Path
import argparse,json,struct,zlib,hashlib,sys
BASE='234C5320D51E69273A37F047987A9E62D5C568596C388E56D2D739E1AA175833'
TARGET='1502832EB3A7618AC25EBAA6D12DD889DB221CAF405493E5A9A46EAD431703E3'
CELL=0xDDE6
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
class Refusal(ValueError):pass
def need(ok,why):
 if not ok:raise Refusal(why)
def tags(rec):
 d=rec[24:];d=zlib.decompress(d[4:])if struct.unpack_from('<I',rec,8)[0]&0x40000 else d;a=0;out=[];ext=None
 while a<len(d):
  need(a+6<=len(d),'Truncated subrecord');k,n=struct.unpack_from('<4sH',d,a);a+=6
  if k==b'XXXX':need(n==4,'Extended length');ext=struct.unpack_from('<I',d,a)[0];a+=4;continue
  n=ext if ext is not None else n;ext=None;need(a+n<=len(d),'Subrecord boundary');out.append((k,d[a:a+n]));a+=n
 need(a==len(d),'Subrecord end');return out
def rebuild(rec,parts):
 body=b''.join((b'XXXX'+struct.pack('<HI',4,len(v))+k+b'\0\0'if len(v)>65535 else k+struct.pack('<H',len(v)))+v for k,v in parts)
 if struct.unpack_from('<I',rec,8)[0]&0x40000:body=struct.pack('<I',len(body))+zlib.compress(body)
 return rec[:4]+struct.pack('<I',len(body))+rec[8:24]+body
def inventory(data):
 rows={}
 def walk(a,z,parents):
  while a<z:
   need(a+24<=z,'Truncated header');k,n=struct.unpack_from('<4sI',data,a)
   if k==b'GRUP':need(n>=24 and a+n<=z,'Group boundary');walk(a+24,a+n,parents+[[*struct.unpack_from('<Ii',data,a+8)]]);a+=n
   else:
    need(a+24+n<=z,'Record boundary');fid=struct.unpack_from('<I',data,a+12)[0];need(fid not in rows,'Duplicate record');rows[fid]=(data[a:a+24+n],parents);a+=24+n
  need(a==z,'Boundary mismatch')
 walk(0,len(data),[]);return rows
def native(master,meta):
 need(master is not None and master.name.lower()=='fallout4.esm','Explicit Fallout4.esm required');wanted={int(k,16)for k in meta['targets']};found={}
 with master.open('rb')as f:
  def walk(end,ps):
   while f.tell()<end:
    at=f.tell();h=f.read(24);need(len(h)==24,'Master truncated');k,n=struct.unpack_from('<4sI',h)
    if k==b'GRUP':need(n>=24 and at+n<=end,'Master group boundary');walk(at+n,ps+[[*struct.unpack_from('<Ii',h,8)]]);continue
    need(at+24+n<=end,'Master record boundary');fid=struct.unpack_from('<I',h,12)[0]
    if fid in wanted:need(fid not in found,'Duplicate native');found[fid]=(h+f.read(n),ps)
    else:f.seek(n,1)
   need(f.tell()==end,'Master boundary')
  walk(master.stat().st_size,[])
 need(set(found)==wanted,'Missing native target');out={}
 for fid,(rec,ps)in found.items():
  q=meta['targets'][f'{fid:08X}'];need(sha(rec)==q['rawSHA256']and ps==q['parentLabels'],'Native provenance differs');need(rec[:4]==b'REFR'and struct.unpack_from('<I',rec,8)[0]==0,'Native kind/flags');need(set(k for k,v in tags(rec))<={b'NAME',b'XSCL',b'DATA'},'Unexpected scripted/parented native')
  out[fid]=rec[:8]+struct.pack('<I',0x800)+rec[12:]
 return out
def patch(data,meta,master=None,inverse=False,original=None,check_hash=True):
 need(meta['schemaVersion']==1 and meta['parent178AddonSHA256']==BASE and meta['candidate179SHA256']==TARGET,'Manifest pins')
 if check_hash:need(sha(data)==(TARGET if inverse else BASE),'Exact input required')
 base=original if inverse else data;need(base is not None and sha(base)==BASE,'Exact original178addon needed');old=inventory(base);cur=inventory(data);targets={int(k,16)for k in meta['targets']};need(not targets&set(old),'Parent target collision');ids=set(meta['releaseMeshIds']);parts=tags(old[CELL][0]);ct=dict(parts);nm,nw=struct.unpack_from('<II',ct[b'XCRI']);need(nw%2==0,'XCRI pair count');meshes=list(struct.unpack_from(f'<{nm}I',ct[b'XCRI'],8));pairs=list(struct.iter_unpack('<II',ct[b'XCRI'][8+4*nm:]));need(len(pairs)*2==nw and len(pairs)==106 and len(meshes)==37,'Parent XCRI inventory');released=[p for p in pairs if p[1]in ids];need({f'{r:08X}':mid for r,mid in released}==meta['releasedMembers'],'Release membership differs');need(not {r for r,m in released}&{v[0]for v in struct.iter_unpack('<I',ct.get(b'XPRI',b''))},'XPRI conflict')
 ms=[v for v in meshes if v not in ids];ps=[p for p in pairs if p[1]not in ids];need(len(ms)==36 and len(ps)==105,'Release size');need(not targets&{fid for fid,mid in ps},'A disabled target remains combined');need((0x1C93FE,883756055)in ps,'Preserve FE combined membership');nx=struct.pack('<II',len(ms),2*len(ps))+struct.pack(f'<{len(ms)}I',*ms)+b''.join(struct.pack('<II',*p)for p in ps);newcell=rebuild(old[CELL][0],[(k,nx if k==b'XCRI'else v)for k,v in parts]);hp=tags(old[0][0]);v,c,n=struct.unpack('<fII',dict(hp)[b'HEDR']);need((v,c,n)==(1.,140,0x896),'Header basis');newheader=rebuild(old[0][0],[(k,struct.pack('<fII',v,141,n)if k==b'HEDR'else x)for k,x in hp]);replacements={0:old[0][0]if inverse else newheader,CELL:old[CELL][0]if inverse else newcell};refs=native(master,meta)if not inverse else {};hits=[];removed=[]
 def walk(a,z):
  out=[]
  while a<z:
   k,n=struct.unpack_from('<4sI',data,a)
   if k==b'GRUP':
    b=walk(a+24,a+n)
    if struct.unpack_from('<Ii',data,a+8)==(CELL,9):
     hits.append(a)
     if not inverse:b+=b''.join(refs[f]for f in sorted(refs))
    out.append(k+struct.pack('<I',24+len(b))+data[a+8:a+24]+b);a+=n
   else:
    fid=struct.unpack_from('<I',data,a+12)[0];rec=data[a:a+24+n]
    if fid in targets:
     need(inverse and sha(rec)==meta['targets'][f'{fid:08X}']['overrideSHA256'],'Target collision/different override');removed.append(fid)
    else:out.append(replacements.get(fid,rec))
    a+=24+n
  need(a==z,'Rewrite boundary');return b''.join(out)
 result=walk(0,len(data));need(len(hits)==1 and len(removed)==(1 if inverse else 0),'Group/removal count')
 if check_hash:need(sha(result)==(BASE if inverse else TARGET),'Output hash')
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--master',type=Path,required=True);p.add_argument('--inverse',action='store_true');p.add_argument('--original',type=Path);a=p.parse_args()
 try:
  need(not a.output.exists()and not a.output.is_symlink(),'Output must be NEW');need(a.input.is_file()and a.input.resolve()!=a.output.resolve(),'Invalid input/output');m=json.loads(Path(__file__).with_name('cleanup179.json').read_text(encoding='utf8'));data=a.input.read_bytes();base=a.original.read_bytes()if a.inverse and a.original else(data if not a.inverse else None);result=patch(data,m,a.master,a.inverse,base);need(patch(result,m,a.master,not a.inverse,base)==data,'Inverse failed before output')
  with a.output.open('xb')as f:f.write(result)
  print(json.dumps({'createdNewOutput':True,'SHA256':sha(result),'installed':False}));return 0
 except(Refusal,KeyError,TypeError,ValueError,struct.error,IndexError,zlib.error)as e:print('Refused: '+str(e),file=sys.stderr);return 2
 except OSError as e:print('I/O refused: '+type(e).__name__,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
