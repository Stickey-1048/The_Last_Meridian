"""Derive the finite owned workshop231 addon from exact local inputs. No installation."""
from pathlib import Path
import argparse,json,struct,zlib,hashlib,sys
BASE='182D92D1A3B047235C8A0CC804F2EE49071C213E81C37AC692C230BA7F8EA94A'
TARGET='76651536485A22F414918E223B31A0A3906862E956BAB1BE811C9387B97B4F3B'
META_PIN='201880FC45F09E96166AFF322575DBCA8D92276195504A8D2C2CE7B1C16634F2'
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

def derive(master,world,meta):
 need(master is not None and master.name.lower()=='fallout4.esm','Explicit licensed Fallout4.esm required');need(world is not None and sha(world.read_bytes())==meta['worldDonorSHA256'],'Exact local TLMWorldSlice.esp required');wr=inventory(world.read_bytes());wanted={int(q['formId'],16)for q in meta['newOverrides']if q['sourcePlugin']=='Fallout4.esm'};found={}
 with master.open('rb')as f:
  def walk(end,parents):
   while f.tell()<end:
    at=f.tell();h=f.read(24);need(len(h)==24,'Master header');k,n=struct.unpack_from('<4sI',h)
    if k==b'GRUP':need(n>=24 and at+n<=end,'Master group');walk(at+n,parents+[[*struct.unpack_from('<Ii',h,8)]]);continue
    need(at+n+24<=end,'Master boundary');fid=struct.unpack_from('<I',h,12)[0]
    if fid in wanted:need(fid not in found,'Duplicate native');found[fid]=(h+f.read(n),parents)
    else:f.seek(n,1)
  walk(master.stat().st_size,[])
 need(set(found)==wanted,'Missing licensed reference');out={}
 for q in meta['newOverrides']:
  fid=int(q['formId'],16);source=found if q['sourcePlugin']=='Fallout4.esm'else wr;need(fid in source,'Missing source reference');rec,parents=source[fid];need(sha(rec)==q['sourceRecordSHA256']and parents==q['sourceParentLabels'],'Source reference provenance differs');t=dict(tags(rec));need(rec[:4]==b'REFR'and struct.unpack_from('<I',rec,8)[0]==0,'Source reference kind/flags');need(set(t)<={b'EDID',b'NAME',b'XSCL',b'DATA'}and struct.unpack('<I',t[b'NAME'])[0]==int(q['sourceBaseFormId'],16),'Unexpected source script/base/parent')
  if q['action']=='InitiallyDisabled flag only':rec=rec[:8]+struct.pack('<I',0x800)+rec[12:]
  else:need(q['action']=='DATA-only reposition','Override action');rec=rebuild(rec,[(k,struct.pack('<6f',*q['targetPose'])if k==b'DATA'else v)for k,v in tags(rec)])
  need(sha(rec)==q['targetRecordSHA256'],'Derived override differs');out[fid]=rec
 return out

def patch(data,meta,overrides=None,inverse=False,original=None):
 need(meta['schemaVersion']==1 and meta['plugin']=='TLMCommonwealthOpening141.esp'and meta['parentAddonSHA256']==BASE and meta['candidateAddonSHA256']==TARGET,'Manifest pins');need(sha(data)==(TARGET if inverse else BASE),'Exact input required');base=original if inverse else data;need(base is not None and sha(base)==BASE,'Exact original addon required for inverse');old=inventory(base);cur=inventory(data);ids={int(q['formId'],16)for q in meta['newOverrides']};need(ids=={0x1C9405,0x2000B15,0x482AD}and not ids&set(old),'Exact new override identities');parts=tags(old[CELL][0]);ct=dict(parts);need(struct.unpack_from('<I',old[CELL][0],8)[0]==meta['expectedCELLFlags']==0x40080,'Preserve existing NoPreVis flags');need(ct[b'XPRI']==b''.join(struct.pack('<I',int(s,16))for s in meta['XPRILiteral']),'Exact five-entry PreVis index required')
 nm,nw=struct.unpack_from('<II',ct[b'XCRI']);need(nm==meta['meshCountBefore']==36 and nw==210,'Combine counters');meshes=list(struct.unpack_from('<'+'I'*nm,ct[b'XCRI'],8));pairs=list(struct.iter_unpack('<II',ct[b'XCRI'][8+4*nm:]));need(len(pairs)==meta['pairCountBefore']==105,'Combine pairs');release=meta['releaseMeshId'];released=[p for p in pairs if p[1]==release];need(release==1735849388 and meshes.count(release)==1 and len(released)==11 and {f'{f:08X}'for f,m in released}==set(meta['releasedMembers']),'Exact complete eleven-member group');need(not {f for f,m in released}&{int(v,16)for v in meta['XPRILiteral']},'Released render group conflicts with PreVis-only refs');ms=[m for m in meshes if m!=release];ps=[p for p in pairs if p[1]!=release];need(not any(f==0x1C9405 for f,m in ps),'Disabled rubble remains combined');x=struct.pack('<II',len(ms),len(ps)*2)+struct.pack('<'+'I'*len(ms),*ms)+b''.join(struct.pack('<II',*p)for p in ps)
 changes={CELL:old[CELL][0]if inverse else rebuild(old[CELL][0],[(k,x if k==b'XCRI'else v)for k,v in parts])};hp=tags(old[0][0]);need(list(struct.unpack('<fII',dict(hp)[b'HEDR']))==meta['headerBefore']==[1.,149,2208]and meta['headerAfter']==[1.,152,2208],'Header allocation');changes[0]=old[0][0]if inverse else rebuild(old[0][0],[(k,struct.pack('<fII',*meta['headerAfter'])if k==b'HEDR'else v)for k,v in hp])
 for q in meta['fieldChanges']:
  fid=int(q['formId'],16);need(fid in[0x3000815,0x3000817]and sha(old[fid][0])==q['beforeRecordSHA256'],'Owned cabinet baseline');need(dict(tags(old[fid][0]))[b'DATA']==struct.pack('<6f',*q['beforePose']),'Owned before pose');rec=rebuild(old[fid][0],[(k,struct.pack('<6f',*q['afterPose'])if k==b'DATA'else v)for k,v in tags(old[fid][0])]);need(sha(rec)==q['afterRecordSHA256'],'Owned cabinet replacement');changes[fid]=old[fid][0]if inverse else rec
 need(set(changes)=={0,CELL,0x3000815,0x3000817},'Exact four old records');expected={int(q['formId'],16):q['targetRecordSHA256']for q in meta['newOverrides']}
 if inverse:
  need(ids<=set(cur)and all(sha(cur[f][0])==expected[f]for f in ids),'Exact override removal');overrides={f:cur[f][0]for f in ids}
 else:need(overrides is not None and set(overrides)==ids and all(sha(overrides[f])==expected[f]for f in ids),'Exact derived overrides required')
 hits=[];removed=[]
 def walk(a,z):
  out=[]
  while a<z:
   k,n=struct.unpack_from('<4sI',data,a)
   if k==b'GRUP':
    b=walk(a+24,a+n)
    if struct.unpack_from('<Ii',data,a+8)==(CELL,9):
     hits.append(a)
     if not inverse:b+=b''.join(overrides[int(q['formId'],16)]for q in meta['newOverrides'])
    out.append(k+struct.pack('<I',len(b)+24)+data[a+8:a+24]+b);a+=n
   else:
    fid=struct.unpack_from('<I',data,a+12)[0];rec=data[a:a+24+n]
    if inverse and fid in ids:removed.append(fid)
    else:out.append(changes.get(fid,rec))
    a+=24+n
  need(a==z,'Rewrite boundary');return b''.join(out)
 result=walk(0,len(data));need(len(hits)==1 and len(removed)==(3 if inverse else 0),'One target group/three removals');after=inventory(result);need(set(after)==(set(old)if inverse else set(old)|ids),'Record inventory');need(all(after[f]==row for f,row in old.items()if f not in changes),'Unselected record/path differs');need(sha(result)==(BASE if inverse else TARGET),'Exact output differs');return result

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);ap.add_argument('--master',type=Path,help='Licensed Fallout4.esm; forward only');ap.add_argument('--world',type=Path,help='Pinned private TLMWorldSlice.esp; forward only');ap.add_argument('--original',type=Path,help='Exact parent addon; inverse only');ap.add_argument('--inverse',action='store_true');a=ap.parse_args()
 try:
  need(a.input.is_file()and not a.output.exists()and not a.output.is_symlink(),'Input file and NEW output required');need(a.input.resolve()!=a.output.resolve()and not a.output.resolve().is_relative_to(Path(__file__).resolve().parent),'Keep private output outside public packet');mp=Path(__file__).with_name('workshop231.json');need(sha(mp.read_bytes())==META_PIN,'Exact reviewed metadata required');meta=json.loads(mp.read_text(encoding='utf8'));data=a.input.read_bytes();need(sha(data)==(TARGET if a.inverse else BASE),'Exact input required before donor reads')
  if a.inverse:
   need(a.original is not None and a.original.is_file(),'Explicit original parent required');base=a.original.read_bytes();result=patch(data,meta,inverse=True,original=base);target=inventory(data);ov={int(q['formId'],16):target[int(q['formId'],16)][0]for q in meta['newOverrides']};need(patch(result,meta,overrides=ov)==data,'Forward recovery failed before writing')
  else:
   need(a.master is not None and a.world is not None and a.original is None,'Forward needs licensed master and pinned world');need(not a.output.resolve().is_relative_to(a.master.resolve().parent),'Forward output inside licensed Data refused');ov=derive(a.master,a.world,meta);result=patch(data,meta,overrides=ov);need(patch(result,meta,inverse=True,original=data)==data,'Whole inverse failed before writing')
  with a.output.open('xb')as f:f.write(result)
  print(json.dumps({'createdNewPrivateOutput':True,'inverse':a.inverse,'SHA256':sha(result),'installed':False,'uploadPrivateOutput':False}));return 0
 except(Refusal,KeyError,TypeError,ValueError,struct.error,IndexError,zlib.error)as e:print('Refused: '+str(e),file=sys.stderr);return 2
 except OSError as e:print('I/O refused: '+type(e).__name__,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
