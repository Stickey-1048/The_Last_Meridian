"""Fixed-parent three-boulder outcrop recipe. Writes one new addon file; does not install."""
from pathlib import Path
import argparse,hashlib,importlib.util,struct,sys
sys.dont_write_bytecode=True
PARENT='5D4F403EDB227495BC872568C30C7A9D097E48476736613C295314A9A6823C25'
CANDIDATE='48D948672C0F4A354F162095898EC95FC20B9B2BF1387A2E583D435C29A6C937'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
ROCKS=(('B', 50333891, (-88630.0, 72290.0, 7688.6298828125, 0.0, 0.0, 2.299999952316284), 0.8999999761581421), ('C', 50333892, (-88530.0, 72275.0, 7705.1396484375, 0.0, 0.0, 0.4000000059604645), 0.800000011920929), ('D', 50333893, (-88490.0, 72305.0, 7699.50537109375, 0.0, 0.0, 1.399999976158142), 0.6499999761581421))
IDS=tuple(row[1] for row in ROCKS)

def need(ok,message):
 if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest().upper()
def parser(path):
 need(sha(path.read_bytes())in PARSERS,'unapproved parser bytes')
 spec=importlib.util.spec_from_file_location('mountain495_plugin_bytes',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p
def inverse(data,p):
 need(sha(data)==CANDIDATE,'wrong candidate generation');rows,_=p.scan(data)
 header=p.rebuild(rows[0][0],[(k,struct.pack('<fII',struct.unpack('<fII',v)[0],209,0x8C3)if k==b'HEDR'else v)for k,v in p.tags(rows[0][0])])
 out=p.rewrite(data,{0:header,**{fid:b''for fid in IDS}});need(sha(out)==PARENT,'whole-parent inverse mismatch');return out
def forward(data,p):
 need(sha(data)==PARENT,'wrong parent generation');rows,groups=p.scan(data)
 version,count,nxt=struct.unpack('<fII',dict(p.tags(rows[0][0]))[b'HEDR']);need((count,nxt)==(209,0x8C3)and all(fid not in rows for fid in IDS),'header/free ID differs')
 template,path=rows[0x03000890];need(struct.unpack_from('<I',template,8)[0]==0 and struct.unpack_from('<Ii',path[-1])==(0xDDE6,9),'temporary reference path differs')
 records={}
 for label,fid,pose,scale in ROCKS:
  head=bytearray(template[:24]);struct.pack_into('<I',head,12,fid)
  records[fid]=p.rebuild(bytes(head),[(b'EDID',('TLM_MountainShoulder495_'+label+'\0').encode()),(b'NAME',struct.pack('<I',0x2F79B)),(b'XSCL',struct.pack('<f',scale)),(b'DATA',struct.pack('<6f',*pose))])
 header=p.rebuild(rows[0][0],[(k,struct.pack('<fII',version,212,0x8C6)if k==b'HEDR'else v)for k,v in p.tags(rows[0][0])]);body=p.rewrite(data,{0:header});hits=[]
 def insert(a,end,parents):
  parts=[]
  while a<end:
   kind,n=struct.unpack_from('<4sI',body,a)
   if kind==b'GRUP':
    here=parents+[body[a+8:a+24]];sub=insert(a+24,a+n,here)
    if here==path:sub+=b''.join(records.values());hits.append(1)
    parts.append(kind+struct.pack('<I',24+len(sub))+body[a+8:a+24]+sub);a+=n
   else:parts.append(body[a:a+24+n]);a+=24+n
  need(a==end,'group boundary differs');return b''.join(parts)
 out=insert(0,len(body),[]);now,newgroups=p.scan(out)
 need(len(hits)==1 and set(now)==set(rows)|set(IDS),'three-record inventory differs')
 need(all(now[f]==v for f,v in rows.items()if f!=0),'old record/path drift')
 need([g[8:]for g in groups]==[g[8:]for g in newgroups],'group metadata drift')
 need(all(now[fid]==(record,path)for fid,record in records.items())and sha(out)==CANDIDATE,'candidate differs');need(inverse(out,p)==data,'whole inverse differs');return out
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=('forward','inverse'));a.add_argument('--parser',type=Path,required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);x=a.parse_args()
 try:
  need(not x.output.exists()and not x.output.is_symlink(),'output occupied');p=parser(x.parser);data=x.input.read_bytes();out=forward(data,p)if x.mode=='forward'else inverse(data,p)
  with x.output.open('xb')as f:f.write(out)
  print(sha(out));return 0
 except (ValueError,OSError,KeyError,IndexError,struct.error)as e:print('Refused: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
