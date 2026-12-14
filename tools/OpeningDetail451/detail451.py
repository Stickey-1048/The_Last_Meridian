"""Fixed-parent project addon: saved debrief text and one passive roadside outcrop."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
PARENT='59A5ABF8C941BE91C2E66F6A6563A02944B3104557EE64550F255E18F157DBD0'
RESULT='71283DA0F71921A977C173A330AEC5A362DD6C22C5AF178CC7C816402A7403CF'
MAIN='C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
WORLD='E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
OLD='Owen Pritchard: "Word is Nell Fenwick\'s wagon got through. Obliged."'
NEW='Owen Pritchard: "The dispatch is here, and Nell Fenwick\'s wagon got through. A letter shouldn\'t ask a stranger to settle the whole road. I\'m obliged."'
MESSAGE=0x01000860;REF=0x030008BC
POSE=(-88531.4453125,72400.0,7751.86474609375,0.0,0.0,0.15000000596046448)
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def need(x,m):
 if not x:raise ValueError(m)
def parser(path):
 need(sha(path.read_bytes())in PARSERS,'unapproved parser representation')
 spec=importlib.util.spec_from_file_location('detail_plugin_bytes',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p
def inverse(data,p):
 need(sha(data)==RESULT,'wrong candidate generation');rows,_=p.scan(data);header=rows[0][0];v,count,nxt=struct.unpack('<fII',dict(p.tags(header))[b'HEDR']);need((count,nxt)==(204,0x8BD),'candidate header');oldh=p.rebuild(header,[(k,struct.pack('<fII',v,count-2,0x8BC)if k==b'HEDR'else b)for k,b in p.tags(header)]);out=p.rewrite(data,{0:oldh,MESSAGE:b'',REF:b''});need(sha(out)==PARENT,'whole inverse mismatch');return out
def forward(parent,main,world,p):
 need(sha(parent)==PARENT,'wrong parent generation');need(sha(main)==MAIN,'wrong main generation');need(sha(world)==WORLD,'wrong world generation');rows,groups=p.scan(parent);mr,_=p.scan(main);wr,_=p.scan(world);need(MESSAGE not in rows and MESSAGE not in wr,'message already overridden');need(REF not in rows and REF not in mr and REF not in wr,'occupied outcrop ID');need(0x030008B1 not in rows and 0x030008B1 not in mr and 0x030008B1 not in wr,'reserved bench occupied')
 record,_=mr[MESSAGE];fields=p.tags(record);need(record[:4]==b'MESG'and dict(fields)[b'DESC']==OLD.encode()+b'\0','actual old debrief differs');need([v for k,v in fields if k==b'ITXT']==[b'Continue\0'],'debrief button differs');need(NEW.isascii()and len(NEW)==150,'caption budget');message=p.rebuild(record,[(k,NEW.encode()+b'\0'if k==b'DESC'else v)for k,v in fields]);need([(k,v)for k,v in p.tags(message)if k!=b'DESC']==[(k,v)for k,v in fields if k!=b'DESC'],'debrief nontext drift')
 template,path=rows[0x03000890];need(struct.unpack_from('<I',template,8)[0]==0 and struct.unpack_from('<Ii',path[-1])==(0xDDE6,9),'reference template/path');head=bytearray(template[:24]);struct.pack_into('<I',head,12,REF);reference=p.rebuild(bytes(head),[(b'EDID',b'TLM_MercyNorthShoulderOutcrop450\0'),(b'NAME',struct.pack('<I',0x2F79B)),(b'XSCL',struct.pack('<f',1.5)),(b'DATA',struct.pack('<6f',*POSE))])
 header=rows[0][0];v,count,nxt=struct.unpack('<fII',dict(p.tags(header))[b'HEDR']);need((count,nxt)==(202,0x8BC),'parent header');newh=p.rebuild(header,[(k,struct.pack('<fII',v,count+2,0x8BD)if k==b'HEDR'else b)for k,b in p.tags(header)]);body=p.rewrite(parent,{0:newh});hits=[0,0]
 def insert(a,z,parents):
  out=[]
  while a<z:
   typ,n=struct.unpack_from('<4sI',body,a)
   if typ==b'GRUP':
    here=parents+[body[a+8:a+24]];sub=insert(a+24,a+n,here)
    if here==path:sub+=reference;hits[0]+=1
    if not parents and body[a+8:a+12]==b'MESG'and struct.unpack_from('<i',body,a+12)[0]==0:sub+=message;hits[1]+=1
    out.append(typ+struct.pack('<I',24+len(sub))+body[a+8:a+24]+sub);a+=n
   else:out.append(body[a:a+24+n]);a+=24+n
  need(a==z,'group boundary');return b''.join(out)
 candidate=insert(0,len(body),[]);now,newgroups=p.scan(candidate);need(hits==[1,1]and set(now)==set(rows)|{MESSAGE,REF},'two records only');need(all(now[f]==row for f,row in rows.items()if f),'old records/paths changed');need(now[REF]==(reference,path),'outcrop readback');need([g[8:]for g in groups]==[g[8:]for g in newgroups],'group metadata changed');need(sha(candidate)==RESULT,'forward mismatch');need(inverse(candidate,p)==parent,'full inverse mismatch');return candidate
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=('forward','inverse'));a.add_argument('--parser',type=Path,required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--main',type=Path);a.add_argument('--world',type=Path);x=a.parse_args()
 try:
  need(not x.output.exists()and not x.output.is_symlink(),'output occupied');p=parser(x.parser);data=x.input.read_bytes()
  if x.mode=='forward':need(x.main is not None and x.world is not None,'forward requires --main and --world');out=forward(data,x.main.read_bytes(),x.world.read_bytes(),p)
  else:out=inverse(data,p)
  with x.output.open('xb')as f:f.write(out)
  print(json.dumps({'mode':x.mode,'outputSHA256':sha(out),'bytes':len(out)}));return 0
 except (ValueError,OSError,struct.error,KeyError,IndexError)as e:print('Refused: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
