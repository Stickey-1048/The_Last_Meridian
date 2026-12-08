"""Fixed-parent project addon: outcome-safe Nell saved-wagon caption."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
PARENT='61B6E1A223668EB4BF9C8A330054F94CEFFC14E9293D956A44AD8ED20A2F60E7'
RESULT='9072D07BDFF385D81272C0D47C3A8A70C7544391C4E0D89288ABC0BD8D9B72EB'
MAIN='C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
WORLD='E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
OLD='Nell Fenwick: "I can spare thirty caps. I\'d rather pay a debt than wonder when it\'ll be called in. You kept the Cutters off my wagon; let that be square between us."'
NEW=OLD.replace('You kept the Cutters off my wagon','The wagon got through')
MESSAGE=0x01000850

def sha(b):return hashlib.sha256(b).hexdigest().upper()

def need(x,m):
 if not x:raise ValueError(m)

def parser(path):
 need(sha(path.read_bytes())in PARSERS,'unapproved parser representation')
 spec=importlib.util.spec_from_file_location('nell_plugin_bytes',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p

def inverse(data,p):
 need(sha(data)==RESULT,'wrong candidate generation');rows,_=p.scan(data);header=rows[0][0]
 fields=p.tags(header);v,count,nxt=struct.unpack('<fII',dict(fields)[b'HEDR'])
 oldh=p.rebuild(header,[(k,struct.pack('<fII',v,count-1,nxt)if k==b'HEDR'else b)for k,b in fields])
 out=p.rewrite(data,{0:oldh,MESSAGE:b''});need(sha(out)==PARENT,'whole inverse mismatch');return out

def forward(parent,main,world,p):
 need(sha(parent)==PARENT,'wrong parent generation');need(sha(main)==MAIN,'wrong main generation');need(sha(world)==WORLD,'wrong world generation')
 rows,groups=p.scan(parent);mr,_=p.scan(main);wr,_=p.scan(world)
 need(MESSAGE not in rows and MESSAGE not in wr,'message already overridden')
 record,path=mr[MESSAGE];fields=p.tags(record)
 need(record[:4]==b'MESG'and dict(fields)[b'DESC']==OLD.encode()+b'\0','actual old caption differs')
 need([v for k,v in fields if k==b'ITXT']==[b'Take it.\0',b'Keep it.\0',b'Who hit you?\0'],'actual button order differs')
 need(NEW.isascii()and len(NEW)==153,'caption budget')
 message=p.rebuild(record,[(k,NEW.encode()+b'\0'if k==b'DESC'else v)for k,v in fields])
 need([(k,v)for k,v in p.tags(message)if k!=b'DESC']==[(k,v)for k,v in fields if k!=b'DESC'],'nontext drift')
 header=rows[0][0];v,count,nxt=struct.unpack('<fII',dict(p.tags(header))[b'HEDR'])
 newh=p.rebuild(header,[(k,struct.pack('<fII',v,count+1,nxt)if k==b'HEDR'else b)for k,b in p.tags(header)])
 body=p.rewrite(parent,{0:newh});parts=[];at=0;hits=0
 while at<len(body):
  kind,n=struct.unpack_from('<4sI',body,at);size=n if kind==b'GRUP'else 24+n;chunk=body[at:at+size]
  if kind==b'GRUP'and chunk[8:12]==b'MESG'and struct.unpack_from('<i',chunk,12)[0]==0:
   chunk=chunk[:4]+struct.pack('<I',size+len(message))+chunk[8:]+message;hits+=1
  parts.append(chunk);at+=size
 candidate=b''.join(parts);now,newgroups=p.scan(candidate)
 need(hits==1 and set(now)==set(rows)|{MESSAGE},'one existing message override only')
 need(all(now[f]==row for f,row in rows.items()if f),'old records/paths changed')
 need(now[MESSAGE][0]==message,'caption readback differs')
 need([g[8:]for g in groups]==[g[8:]for g in newgroups],'group metadata changed')
 need(sha(candidate)==RESULT,'forward mismatch');need(inverse(candidate,p)==parent,'full inverse mismatch');return candidate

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
