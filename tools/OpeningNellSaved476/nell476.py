"""Versioned addon-only binding recipe; requires exact caller-owned local inputs."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
PARENT='9072D07BDFF385D81272C0D47C3A8A70C7544391C4E0D89288ABC0BD8D9B72EB'
CANDIDATE='9112253F12BEE6C2A625609341ABF1E748BF9D4CC5548DED4CA5150B062F28F8'
WORLD='E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423'
WAV='F44982AA9AFF625646AEECBABF88DA3F7AFA0804805A8DF4D941779BAFB08731'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
MAIN='C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
PEX='253779F63017AA1FD8EF393724C7C87C3231EA0EB75AF5E58A6F75DF8F09AADA'
OWNER=0x020008FD;SOUND=0x030008C0;VOICE=0x030008C1
PROPERTIES=((b'NellSavedSound',SOUND),(b'OpeningOriginalNell',0x02000908),(b'NellRecordedVoice',VOICE))
ENTRIES=[struct.pack('<H',len(name))+name+bytes([1,1])+struct.pack('<HHI',0,65535,target)for name,target in PROPERTIES]
ENTRY=b''.join(ENTRIES)
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def need(x,m):
 if not x:raise ValueError(m)
def parser(path):
 need(sha(path.read_bytes())in PARSERS,'unapproved parser representation')
 spec=importlib.util.spec_from_file_location('nell476_plugin_bytes',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p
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
def is_voice_group(kind,chunk):return kind==b'GRUP'and chunk[8:12]==b'VTYP'and struct.unpack_from('<i',chunk,12)[0]==0

def inverse(data,p):
 need(sha(data)==CANDIDATE,'wrong candidate generation');rows,_=p.scan(data);quest=rows[OWNER][0];v=dict(p.tags(quest))[b'VMAD'];at,n,end,entries=vmad(v);need(len(entries)>=3,'missing appended properties');start=entries[-3][1];need([row[0]for row in entries[-3:]]==[row[0]for row in PROPERTIES]and v[start:end]==ENTRY,'appended properties mismatch');nv=v[:at]+struct.pack('<H',n-3)+v[at+2:start]+v[end:];oldq=p.rebuild(quest,[(k,nv if k==b'VMAD'else b)for k,b in p.tags(quest)])
 sound=rows[SOUND][0];voice=rows[VOICE][0];parts=[];found=0;vfound=0
 for kind,chunk in groups(data):
  if is_sound_group(kind,chunk):
   need(chunk.endswith(sound),'descriptor is not last');found+=1;chunk=chunk[:4]+struct.pack('<I',len(chunk)-len(sound))+chunk[8:-len(sound)]
   if len(chunk)==24:chunk=b''
  if is_voice_group(kind,chunk):
   need(chunk.endswith(voice),'voice is not last');vfound+=1;chunk=chunk[:4]+struct.pack('<I',len(chunk)-len(voice))+chunk[8:-len(voice)]
   if len(chunk)==24:chunk=b''
  parts.append(chunk)
 need(found==1 and vfound==1,'one sound and voice group required');header=rows[0][0];oldh=p.rebuild(header,[(k,b[:4]+struct.pack('<II',struct.unpack_from('<I',b,4)[0]-2,0x8C0)if k==b'HEDR'else b)for k,b in p.tags(header)]);out=p.rewrite(b''.join(parts),{0:oldh,OWNER:oldq});need(sha(out)==PARENT,'whole inverse mismatch');return out
def forward(parent,main,world,pex,wav,p):
 need(sha(main)==MAIN,'wrong main generation');need(sha(pex)==PEX,'wrong compiled controller');need(sha(parent)==PARENT,'wrong parent generation');need(sha(world)==WORLD,'wrong world generation');need(sha(wav)==WAV,'wrong approved recording');rows,_=p.scan(parent);wr,_=p.scan(world);need(SOUND not in rows and VOICE not in rows and 0x030008BF not in rows,'occupied owned ID');quest=rows[OWNER][0];v=dict(p.tags(quest))[b'VMAD'];at,n,end,entries=vmad(v);need(not any(name in [row[0]for row in entries]for name,_ in PROPERTIES),'property exists');nv=v[:at]+struct.pack('<H',n+3)+v[at+2:end]+ENTRY+v[end:];newq=p.rebuild(quest,[(k,nv if k==b'VMAD'else b)for k,b in p.tags(quest)])
 active=False;alias=[]
 for k,b in p.tags(quest):
  if k==b'ALST':active=struct.unpack('<I',b)[0]==10
  if active:alias.append((k,b))
 need((b'ALID',b'Nell\0')in alias and (b'ALFR',struct.pack('<I',0x02000908))in alias,'original Nell alias mismatch')
 need(dict(p.tags(rows[0x02000908][0]))[b'NAME']==struct.pack('<I',0x01000841),'original Nell base mismatch')
 donor=rows[0x030008BD][0];sound=p.rebuild(donor,[(k,b'TLM_SOUND_NellSaved476\0'if k==b'EDID'else b'data\\Sound\\FX\\MeridianRecordings\\nell_saved472.wav\0'if k==b'ANAM'else b)for k,b in p.tags(donor)]);sound=sound[:12]+struct.pack('<I',SOUND)+sound[16:];need([(k,b)for k,b in p.tags(sound)if k not in(b'EDID',b'ANAM')]==[(k,b)for k,b in p.tags(donor)if k not in(b'EDID',b'ANAM')],'sound field drift')
 vdonor=rows[0x03000894][0];need(vdonor[:4]==b'VTYP'and dict(p.tags(vdonor))[b'DNAM']==b'\x02','private female no-default voice donor mismatch')
 voice=p.rebuild(vdonor,[(k,b'TLM_PRIVATE_VT_NellNoDefaultDialogue\0'if k==b'EDID'else b)for k,b in p.tags(vdonor)]);voice=voice[:12]+struct.pack('<I',VOICE)+voice[16:]
 need([(k,b)for k,b in p.tags(voice)if k!=b'EDID']==[(k,b)for k,b in p.tags(vdonor)if k!=b'EDID'],'voice semantics drift')
 parts=[];found=0;vfound=0
 for kind,chunk in groups(parent):
  if is_sound_group(kind,chunk):chunk=chunk[:4]+struct.pack('<I',len(chunk)+len(sound))+chunk[8:]+sound;found+=1
  if is_voice_group(kind,chunk):chunk=chunk[:4]+struct.pack('<I',len(chunk)+len(voice))+chunk[8:]+voice;vfound+=1
  parts.append(chunk)
 need(found<=1 and vfound==1,'duplicate sound or missing voice group')
 if not found:parts.append(b'GRUP'+struct.pack('<I',24+len(sound))+b'SNDR'+struct.pack('<i',0)+bytes(8)+sound)
 header=rows[0][0];newh=p.rebuild(header,[(k,b[:4]+struct.pack('<II',struct.unpack_from('<I',b,4)[0]+2,0x8C2)if k==b'HEDR'else b)for k,b in p.tags(header)]);out=p.rewrite(b''.join(parts),{0:newh,OWNER:newq});now,_=p.scan(out);need(set(now)==set(rows)|{SOUND,VOICE},'record inventory drift');need(all(now[f]==row for f,row in rows.items()if f not in(0,OWNER)),'unrelated record/path drift');need(now[OWNER][1]==rows[OWNER][1],'owner path drift');need(sha(out)==CANDIDATE,'forward mismatch');need(inverse(out,p)==parent,'full inverse mismatch');return out
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=('forward','inverse'));a.add_argument('--parser',type=Path,required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--world',type=Path);a.add_argument('--wav',type=Path);a.add_argument('--main',type=Path);a.add_argument('--pex',type=Path);x=a.parse_args()
 try:
  need(not x.output.exists()and not x.output.is_symlink(),'output occupied');p=parser(x.parser);data=x.input.read_bytes()
  if x.mode=='forward':need(all(v is not None for v in (x.main,x.world,x.pex,x.wav)),'forward requires --main --world --pex --wav');out=forward(data,x.main.read_bytes(),x.world.read_bytes(),x.pex.read_bytes(),x.wav.read_bytes(),p)
  else:out=inverse(data,p)
  with x.output.open('xb')as f:f.write(out)
  print(json.dumps({'mode':x.mode,'outputSHA256':sha(out),'bytes':len(out)}));return 0
 except (ValueError,OSError,struct.error,KeyError,IndexError)as e:print('Refused: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
