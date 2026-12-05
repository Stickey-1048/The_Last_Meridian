"""Reproduce owned wreck-station223 on a pinned private addon. Creates a NEW output; never installs."""
from pathlib import Path
import argparse,hashlib,json,struct,sys,zlib
BASE='24D5FA86236A147104783B6F7ECD01C3AFAEBF58BE195008D7B365943CF06089'
TARGET='182D92D1A3B047235C8A0CC804F2EE49071C213E81C37AC692C230BA7F8EA94A'
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
class Refusal(ValueError):pass
def need(ok,why):
 if not ok:raise Refusal(why)
def tags(data):
 p=0
 while p<len(data):
  need(p+6<=len(data),'Subrecord header');k,n=struct.unpack_from('<4sH',data,p);p+=6;need(k!=b'XXXX'and p+n<=len(data),'Unsupported owned subrecord');yield k,data[p:p+n];p+=n
def make(template,fid,parts):
 body=b''.join(k+struct.pack('<H',len(v))+v for k,v in parts)
 return template[:4]+struct.pack('<I',len(body))+template[8:12]+struct.pack('<I',fid)+template[16:24]+body
def records(data):
 rows={}
 def walk(a,z):
  while a<z:
   need(a+24<=z,'Record header');kind,n=struct.unpack_from('<4sI',data,a)
   if kind==b'GRUP':need(n>=24 and a+n<=z,'Group boundary');walk(a+24,a+n);a+=n
   else:
    need(a+24+n<=z,'Record boundary');fid=struct.unpack_from('<I',data,a+12)[0];need(fid not in rows,'Duplicate FormID');rows[fid]=data[a:a+24+n];a+=24+n
  need(a==z,'Container boundary')
 walk(0,len(data));return rows
def patch(data,m,inverse=False):
 need(m['schemaVersion']==1 and m['plugin']=='TLMCommonwealthOpening141.esp','Manifest schema')
 need(m['parentAddonSHA256']==BASE and m['candidateAddonSHA256']==TARGET,'Manifest pins');need(sha(data)==(TARGET if inverse else BASE),'Exact private addon required')
 rows=records(data);changes={};stat=[];refs=[];newids=set();header=rows[0]
 need(list(struct.unpack('<fII',dict(tags(header[24:]))[b'HEDR']))==m['headerAfter'if inverse else'headerBefore'],'HEDR differs')
 changes[0]=make(header,0,[(k,struct.pack('<fII',*m['headerBefore'if inverse else'headerAfter'])if k==b'HEDR'else v)for k,v in tags(header[24:])])
 for q in m['fieldChanges']:
  fid=int(q['formId'],16);rec=rows[fid];need(rec[:4]==b'REFR'and sha(rec)==q['afterRecordSHA256'if inverse else'beforeRecordSHA256'],'Owned record differs');fields=q['fields'];updates={}
  for tag,values in fields.items():
   need(tag in['DATA','XSCL'],'Owned field allowlist');fmt='<6f'if tag=='DATA'else'<f';before=struct.pack(fmt,*values['after'if inverse else'before']);after=struct.pack(fmt,*values['before'if inverse else'after']);need(dict(tags(rec[24:]))[tag.encode()]==before,'Field baseline differs');updates[tag.encode()]=after
  changes[fid]=make(rec,fid,[(k,updates.get(k,v))for k,v in tags(rec[24:])]);need(sha(changes[fid])==q['beforeRecordSHA256'if inverse else'afterRecordSHA256'],'Owned replacement differs')
 template=rows[int(m['staticHeaderAndDNAMTemplate'],16)];need(template[:4]==b'STAT','Static template');dnam=dict(tags(template[24:]))[b'DNAM']
 for q in m['newOwnedStatics']:
  fid=int(q['formId'],16);rec=make(template,fid,[(b'EDID',q['editorId'].encode()+b'\0'),(b'OBND',struct.pack('<6h',*q['bounds'])),(b'MODL',q['model'].encode()+b'\0'),(b'DNAM',dnam)]);need(sha(rec)==q['recordSHA256'],'New owned STAT differs');stat.append(rec);newids.add(fid)
 template=rows[int(m['referenceHeaderTemplate'],16)];need(template[:4]==b'REFR','Reference template')
 for q in m['newOwnedReferences']:
  fid=int(q['formId'],16);rec=make(template,fid,[(b'EDID',q['editorId'].encode()+b'\0'),(b'NAME',struct.pack('<I',int(q['baseFormId'],16))),(b'DATA',struct.pack('<6f',*q['pose'])),(b'XSCL',struct.pack('<f',q['scale']))]);need(sha(rec)==q['recordSHA256'],'New owned REFR differs');refs.append(rec);newids.add(fid)
 need(newids=={0x3000899,0x300089A,0x300089B,0x300089D,0x300089E,0x300089F},'Exact six owned IDs');expected={struct.unpack_from('<I',r,12)[0]:r for r in stat+refs}
 for fid in newids:need((fid in rows and rows[fid]==expected[fid])if inverse else fid not in rows,'New ID collision or removal mismatch')
 hits={'STAT':0,'CELL':0,'header':0};removed=[]
 def walk(a,z):
  out=[]
  while a<z:
   kind,n=struct.unpack_from('<4sI',data,a)
   if kind==b'GRUP':
    label,typ=struct.unpack_from('<Ii',data,a+8);body=walk(a+24,a+n)
    if data[a+8:a+12]==b'STAT'and typ==0:
     hits['STAT']+=1
     if not inverse:body+=b''.join(stat)
    if(label,typ)==(int(m['temporaryChildCell'],16),9):
     hits['CELL']+=1
     if not inverse:body+=b''.join(refs)
    out.append(kind+struct.pack('<I',24+len(body))+data[a+8:a+24]+body);a+=n
   else:
    fid=struct.unpack_from('<I',data,a+12)[0];rec=data[a:a+24+n]
    if fid==0:hits['header']+=1
    if inverse and fid in newids:removed.append(fid)
    else:out.append(changes.get(fid,rec))
    a+=24+n
  need(a==z,'Boundary mismatch');return b''.join(out)
 result=walk(0,len(data));need(hits=={'STAT':1,'CELL':1,'header':1},'Unique insertion containers');need(len(removed)==(6 if inverse else 0),'Removal inventory');need(sha(result)==(BASE if inverse else TARGET),'Output hash differs');return result
def licensed_inputs(game,m):
 # Read only three actual native donor records; do not export record/mesh bytes.
 wanted={int(q['id'],16):q for q in m['licensedNativeDonors']};need(set(wanted)=={0x4B273,0x4D1F3,0x4D1F6},'Donor allowlist')
 with(game/'Fallout4.esm').open('rb')as f:
  f.seek(0,2);end=f.tell();f.seek(0)
  while f.tell()<end and wanted:
   h=f.read(24);need(len(h)==24,'Native header');kind,n,flags,fid=struct.unpack_from('<4sIII',h)
   if kind==b'GRUP':need(n>=24,'Native group');continue
   if fid not in wanted:f.seek(n,1);continue
   b=f.read(n);q=wanted.pop(fid);need(kind.decode()==q['recordKind']and sha(h+b)==q['rawRecordSHA256'],'Licensed native donor differs');payload=zlib.decompress(b[4:])if flags&0x40000 else b;t=dict(tags(payload));need(t[b'MODL'].rstrip(b'\0').decode()==q['model'],'Native model differs')
 need(not wanted,'Missing native donors')
 names={'meshes/'+q['model'].lower().replace('\\','/'):q['NIF_SHA256']for q in m['licensedNativeDonors']}
 with(game/'Fallout4 - Meshes.ba2').open('rb')as f:
  magic,ver,kind,count,offset=struct.unpack('<4sI4sIQ',f.read(24));need(magic==b'BTDX'and ver==1 and kind==b'GNRL','Licensed mesh archive format');entries=[struct.unpack('<I4sIIQIII',f.read(36))for _ in range(count)];f.seek(offset)
  for row in entries:
   name=f.read(struct.unpack('<H',f.read(2))[0]).decode().lower().replace('\\','/')
   if name not in names:continue
   at=f.tell();f.seek(row[4]);b=f.read(row[5]or row[6]);b=zlib.decompress(b)if row[5]else b;f.seek(at);need(sha(b)==names.pop(name),'Licensed mesh differs')
 need(not names,'Missing licensed meshes')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True,help='NEW private output directory');ap.add_argument('--game-data',type=Path,help='Licensed Data folder; forward only');ap.add_argument('--inverse',action='store_true');a=ap.parse_args()
 try:
  need(a.input.is_file(),'Input missing');need(not a.output.exists()and not a.output.is_symlink(),'Output must be NEW');need(not a.output.resolve().is_relative_to(Path(__file__).resolve().parent),'Private output must stay outside publication packet');m=json.loads(Path(__file__).with_name('wreck_station223.json').read_text(encoding='utf8'));original=a.input.read_bytes();result=patch(original,m,a.inverse);need(patch(result,m,not a.inverse)==original,'Full inverse failed before write')
  if not a.inverse:
   need(a.game_data is not None and a.game_data.is_dir(),'Licensed Data folder required');need(not a.output.resolve().is_relative_to(a.game_data.resolve()),'Forward output inside licensed game Data refused');licensed_inputs(a.game_data,m)
  a.output.mkdir(parents=True,exist_ok=False)
  with(a.output/m['plugin']).open('xb')as f:f.write(result)
  print(json.dumps({'createdNewPrivateOutput':True,'inverse':a.inverse,'pluginSHA256':sha(result),'installed':False,'uploadPrivateOutput':False},indent=2));return 0
 except(Refusal,KeyError,TypeError,ValueError,struct.error,IndexError,zlib.error,UnicodeError)as e:print('Refused: '+str(e),file=sys.stderr);return 2
 except OSError as e:print('I/O refused: '+type(e).__name__,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
