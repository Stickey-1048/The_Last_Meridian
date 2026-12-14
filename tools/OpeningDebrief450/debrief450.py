"""Versioned addon-only binding recipe; requires exact caller-owned local inputs."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
PARENT='71283DA0F71921A977C173A330AEC5A362DD6C22C5AF178CC7C816402A7403CF'
CANDIDATE='B05F6FFEDA1EFC5B439A46F160053C9EFC7A6C28F5EF38FDEE7642305E346549'
WORLD='E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423'
WAV='38A198D24180456ABF9FD0193BCAE13B20E3402584E9959F815B51361125F4E8'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
OWNER=0x020008FD;SOUND=0x030008BD;PROPERTY=b'RecordedDebriefSaved450'
ENTRY=struct.pack('<H',len(PROPERTY))+PROPERTY+bytes([1,1])+struct.pack('<HHI',0,65535,SOUND)
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def need(x,m):
 if not x:raise ValueError(m)
def parser(path):
 need(sha(path.read_bytes())in PARSERS,'unapproved parser representation')
 spec=importlib.util.spec_from_file_location('debrief_plugin_bytes',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p
def vmad(v):
 a=6;need(struct.unpack_from('<HHH',v)==(6,2,1),'unexpected script layout')
 def string():
  nonlocal a
  n=struct.unpack_from('<H',v,a)[0];a+=2;x=v[a:a+n];a+=n;return x
 def skip(t):
  nonlocal a
  if t==1:a+=8
  elif t==2:string()
  elif t in (3,4):a+=4
  elif t==5:a+=1
  elif t in (11,12,13,14,15):
   n=struct.unpack_from('<I',v,a)[0];a+=4
   for _ in range(n):skip(t-10)
  else:raise ValueError('unexpected property type')
 need(string()==b'TLM:Act1Walk','unexpected owner script');a+=1;count_at=a;n=struct.unpack_from('<H',v,a)[0];a+=2;entries=[]
 for _ in range(n):
  start=a;name=string();typ,st=struct.unpack_from('<BB',v,a);a+=2;skip(typ);entries.append((name,start,a))
 return count_at,n,a,entries
def groups(data):
 at=0
 while at<len(data):
  kind,n=struct.unpack_from('<4sI',data,at);size=n if kind==b'GRUP'else 24+n;need(size>=24 and at+size<=len(data),'invalid root size');yield kind,data[at:at+size];at+=size
 need(at==len(data),'root length')
def is_sound_group(kind,chunk):return kind==b'GRUP'and chunk[8:12]==b'SNDR'and struct.unpack_from('<i',chunk,12)[0]==0
def inverse(data,p):
 need(sha(data)==CANDIDATE,'wrong candidate generation');rows,_=p.scan(data);quest=rows[OWNER][0];v=dict(p.tags(quest))[b'VMAD'];at,n,end,entries=vmad(v);name,start,stop=entries[-1];need(name==PROPERTY and v[start:stop]==ENTRY,'appended property mismatch');nv=v[:at]+struct.pack('<H',n-1)+v[at+2:start]+v[end:];oldq=p.rebuild(quest,[(k,nv if k==b'VMAD'else b)for k,b in p.tags(quest)])
 sound=rows[SOUND][0];parts=[];found=0
 for kind,chunk in groups(data):
  if is_sound_group(kind,chunk):
   need(chunk.endswith(sound),'descriptor is not last');found+=1;chunk=chunk[:4]+struct.pack('<I',len(chunk)-len(sound))+chunk[8:-len(sound)]
   if len(chunk)==24:chunk=b''
  parts.append(chunk)
 need(found==1,'one descriptor group required');header=rows[0][0];oldh=p.rebuild(header,[(k,b[:4]+struct.pack('<II',struct.unpack_from('<I',b,4)[0]-1,0x8BD)if k==b'HEDR'else b)for k,b in p.tags(header)]);out=p.rewrite(b''.join(parts),{0:oldh,OWNER:oldq});need(sha(out)==PARENT,'whole inverse mismatch');return out
def forward(parent,world,wav,p):
 need(sha(parent)==PARENT,'wrong parent generation');need(sha(world)==WORLD,'wrong world generation');need(sha(wav)==WAV,'wrong approved recording');rows,_=p.scan(parent);wr,_=p.scan(world);need(SOUND not in rows and 0x030008BE not in rows,'occupied owned ID');quest=rows[OWNER][0];v=dict(p.tags(quest))[b'VMAD'];at,n,end,entries=vmad(v);need(PROPERTY not in [row[0]for row in entries],'property exists');nv=v[:at]+struct.pack('<H',n+1)+v[at+2:end]+ENTRY+v[end:];newq=p.rebuild(quest,[(k,nv if k==b'VMAD'else b)for k,b in p.tags(quest)])
 donor=wr[0x02000B86][0];sound=p.rebuild(donor,[(k,b'TLM_SOUND_PritchardSavedDebrief450\0'if k==b'EDID'else b'data\\Sound\\FX\\MeridianRecordings\\pritchard_saved_debrief450.wav\0'if k==b'ANAM'else b)for k,b in p.tags(donor)]);sound=sound[:12]+struct.pack('<I',SOUND)+sound[16:];need([(k,b)for k,b in p.tags(sound)if k not in(b'EDID',b'ANAM')]==[(k,b)for k,b in p.tags(donor)if k not in(b'EDID',b'ANAM')],'sound field drift')
 parts=[];found=0
 for kind,chunk in groups(parent):
  if is_sound_group(kind,chunk):chunk=chunk[:4]+struct.pack('<I',len(chunk)+len(sound))+chunk[8:]+sound;found+=1
  parts.append(chunk)
 need(found<=1,'duplicate sound groups')
 if not found:parts.append(b'GRUP'+struct.pack('<I',24+len(sound))+b'SNDR'+struct.pack('<i',0)+bytes(8)+sound)
 header=rows[0][0];newh=p.rebuild(header,[(k,b[:4]+struct.pack('<II',struct.unpack_from('<I',b,4)[0]+1,0x8BE)if k==b'HEDR'else b)for k,b in p.tags(header)]);out=p.rewrite(b''.join(parts),{0:newh,OWNER:newq});now,_=p.scan(out);need(set(now)==set(rows)|{SOUND},'record inventory drift');need(all(now[f]==row for f,row in rows.items()if f not in(0,OWNER)),'unrelated record/path drift');need(now[OWNER][1]==rows[OWNER][1],'owner path drift');need(sha(out)==CANDIDATE,'forward mismatch');need(inverse(out,p)==parent,'full inverse mismatch');return out
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=('forward','inverse'));a.add_argument('--parser',type=Path,required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--world',type=Path);a.add_argument('--wav',type=Path);x=a.parse_args()
 try:
  need(not x.output.exists()and not x.output.is_symlink(),'output occupied');p=parser(x.parser);data=x.input.read_bytes()
  if x.mode=='forward':need(x.world is not None and x.wav is not None,'forward requires --world and --wav');out=forward(data,x.world.read_bytes(),x.wav.read_bytes(),p)
  else:out=inverse(data,p)
  with x.output.open('xb')as f:f.write(out)
  print(json.dumps({'mode':x.mode,'outputSHA256':sha(out),'bytes':len(out)}));return 0
 except (ValueError,OSError,struct.error,KeyError,IndexError)as e:print('Refused: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
