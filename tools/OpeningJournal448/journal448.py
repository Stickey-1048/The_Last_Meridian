"""Fixed-parent BOOK818 character paragraph; local owned inputs, no install."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094','85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
PARENT='DBAA09F302325441ACEAE91A0FCE7F6CB5AF5696D4F05215D78CDA57B4A0686A'
NEXT='59A5ABF8C941BE91C2E66F6A6563A02944B3104557EE64550F255E18F157DBD0'
BEFORE='2381A77348A25644ACEAC7D11ED5E049A6B04BEFC78ED17636F0AB853A2371FE'
AFTER='C0EAB6C3E3F31DFA0F697D68DF1DCA147F57CFA7FF3BF71824BEE650D5070310'
FID=0x01000818
BEAT="The dates look better lined up. That is the trouble with careful notes: sooner or later the neatness starts pretending to be an answer. Owen, leave room for what we have not found."
MARKER=b'Pritchard will want to see this in person.\n\n'
sha=lambda data:hashlib.sha256(data).hexdigest().upper()
def need(ok,why):
 if not ok:raise ValueError(why)
def transform(data,p,inverse):
 need(sha(data)==(NEXT if inverse else PARENT),'Wrong fixed-parent input')
 rows,groups=p.scan(data);old,path=rows[FID];fields=p.tags(old);descs=[v for k,v in fields if k==b'DESC'];need(old[:4]==b'BOOK'and len(descs)==1 and descs[0].endswith(b'\0'),'Expected one readable BOOK body')
 body=descs[0][:-1];need(sha(body)==(AFTER if inverse else BEFORE),'Wrong existing journal body');addition=BEAT.encode('ascii')+b'\n\n';need(len(BEAT.split())==33 and len(BEAT.split())<=90,'Word budget changed')
 if inverse:
  need(body.count(MARKER+addition)==1,'Exact added paragraph missing');updated=body.replace(MARKER+addition,MARKER,1)
 else:
  need(body.count(MARKER)==1 and addition not in body,'Insertion boundary changed');updated=body.replace(MARKER,MARKER+addition,1)
  need(updated.replace(addition,b'',1)==body,'Old paragraphs changed')
 need(sha(updated)==(BEFORE if inverse else AFTER),'Decoded target body changed')
 new=p.rebuild(old,[(k,updated+b'\0'if k==b'DESC'else v)for k,v in fields]);out=p.rewrite(data,{FID:new});now,newgroups=p.scan(out)
 need(set(now)==set(rows),'Record inventory changed');need([fid for fid in rows if rows[fid]!=now[fid]]==[FID],'Unexpected record/path delta');need(now[FID][1]==path,'Book ancestry changed');need([(k,v)for k,v in p.tags(new)if k!=b'DESC']==[(k,v)for k,v in fields if k!=b'DESC'],'Other book fields changed');need(rows[0][0]==now[0][0],'Header metadata changed');need(len(groups)==len(newgroups)and all(a[:4]+a[8:]==b[:4]+b[8:]for a,b in zip(groups,newgroups)),'Group metadata changed');need(sha(out)==(PARENT if inverse else NEXT),'Exact output mismatch');return out
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=['forward','inverse']);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--parser',type=Path,required=True);args=a.parse_args()
 try:
  need(args.input.is_file()and not args.input.is_symlink(),'Input must be a regular local file');need(args.parser.is_file()and not args.parser.is_symlink(),'Parser must be a regular local file');need(args.output.resolve()not in [args.input.resolve(),args.parser.resolve()],'Input/parser overwrite refused');need(not args.output.exists()and not args.output.is_symlink(),'Occupied output refused');need(sha(args.parser.read_bytes())in PARSERS,'Wrong public parser')
  spec=importlib.util.spec_from_file_location('journal448_parser',args.parser);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);data=args.input.read_bytes();out=transform(data,p,args.mode=='inverse');need(transform(out,p,args.mode!='inverse')==data,'Whole binary inverse differs')
  with args.output.open('xb')as f:f.write(out)
  print(json.dumps({'mode':args.mode,'SHA256':sha(out),'BOOK':'01000818','onlyDESC':True,'wholeInverseExact':True}));return 0
 except (ValueError,OSError,KeyError)as e:print('REFUSED: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
