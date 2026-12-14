"""Fixed-parent nine-reference wooded road recipe. Writes one new addon file; does not install."""
from pathlib import Path
import argparse,hashlib,importlib.util,struct,sys
sys.dont_write_bytecode=True
PARENT='48D948672C0F4A354F162095898EC95FC20B9B2BF1387A2E583D435C29A6C937'
CANDIDATE='5741815E55E329AA0A8464C18E4289F864E93AA7489F45C738A89830F9495D4A'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
PLACEMENTS=(('W_Tall', 50333894, 303218, (-89000.0, 73100.0, 7678.6220703125, 0.0, 0.0, 0.20000000298023224), 0.6499999761581421), ('W_Stump', 50333895, 992577, (-88840.0, 72990.0, 7703.892578125, 0.0, 0.0, 1.100000023841858), 0.44999998807907104), ('W_Rock', 50333896, 194459, (-89060.0, 72935.0, 7737.70361328125, 0.0, 0.0, 0.699999988079071), 1.100000023841858), ('M_Young', 50333897, 303218, (-88510.0, 72880.0, 7742.240234375, 0.0, 0.0, 1.7000000476837158), 0.3499999940395355), ('M_Small', 50333898, 444112, (-88425.0, 72850.0, 7742.6650390625, 0.0, 0.0, 2.5), 0.6000000238418579), ('M_Stump', 50333899, 992577, (-88360.0, 72750.0, 7736.8232421875, 0.0, 0.0, 0.6000000238418579), 0.44999998807907104), ('M_Rock', 50333900, 194459, (-88480.0, 72770.0, 7779.162109375, 0.0, 0.0, 2.0), 0.8999999761581421), ('E_Tall', 50333901, 303218, (-88080.0, 72555.0, 7721.11767578125, 0.0, 0.0, 3.200000047683716), 0.699999988079071), ('E_Rock', 50333902, 194459, (-87945.0, 72520.0, 7781.77685546875, 0.0, 0.0, 2.9000000953674316), 1.100000023841858))
IDS=tuple(row[1] for row in PLACEMENTS)

def need(ok,message):
 if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest().upper()
def parser(path):
 need(sha(path.read_bytes())in PARSERS,'unapproved parser bytes')
 spec=importlib.util.spec_from_file_location('wooded502_plugin_bytes',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p
def inverse(data,p):
 need(sha(data)==CANDIDATE,'wrong candidate generation');rows,_=p.scan(data)
 header=p.rebuild(rows[0][0],[(k,struct.pack('<fII',struct.unpack('<fII',v)[0],212,0x8C6)if k==b'HEDR'else v)for k,v in p.tags(rows[0][0])])
 out=p.rewrite(data,{0:header,**{fid:b''for fid in IDS}});need(sha(out)==PARENT,'whole-parent inverse mismatch');return out
def forward(data,p):
 need(sha(data)==PARENT,'wrong parent generation');rows,groups=p.scan(data)
 version,count,nxt=struct.unpack('<fII',dict(p.tags(rows[0][0]))[b'HEDR']);need((count,nxt)==(212,0x8C6)and all(fid not in rows for fid in IDS),'header/free ID differs')
 template,path=rows[0x03000890];need(struct.unpack_from('<I',template,8)[0]==0 and struct.unpack_from('<Ii',path[-1])==(0xDDE6,9),'temporary reference path differs')
 records={}
 for label,fid,base,pose,scale in PLACEMENTS:
  head=bytearray(template[:24]);struct.pack_into('<I',head,12,fid)
  records[fid]=p.rebuild(bytes(head),[(b'EDID',('TLM_WoodedApproach502_'+label+'\0').encode()),(b'NAME',struct.pack('<I',base)),(b'XSCL',struct.pack('<f',scale)),(b'DATA',struct.pack('<6f',*pose))])
 header=p.rebuild(rows[0][0],[(k,struct.pack('<fII',version,221,0x8CF)if k==b'HEDR'else v)for k,v in p.tags(rows[0][0])]);body=p.rewrite(data,{0:header});hits=[]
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
 need(len(hits)==1 and set(now)==set(rows)|set(IDS),'nine-record inventory differs')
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
