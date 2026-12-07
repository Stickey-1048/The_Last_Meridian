"""Exact original dispatch277 DATA-only delta; never installs or launches."""
from pathlib import Path
import json,struct,hashlib,argparse,sys
sys.dont_write_bytecode=True
import plugin_bytes as pb
META_SHA='36DF91DF52535F49B4A2C3332358414777B0E83D0577F86BB74338DD698C761B'
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
def require(c,m):
 if not c:raise ValueError(m)
def transform(data,meta,inverse=False):
 require(sha(data)==meta['candidate'if inverse else'parent'],'Wrong input');rows,groups=pb.scan(data);fid=int(meta['formID'],16);rec=rows[fid][0];t=dict(pb.tags(rec));require(rec[:4]==b'REFR'and t[b'NAME']==struct.pack('<I',int(meta['base'],16))and t[b'XSCL']==struct.pack('<f',meta['originalScale']),'Originalidentity/scale');old=meta['newPose'if inverse else'oldPose'];new=meta['oldPose'if inverse else'newPose'];require(t[b'DATA']==struct.pack('<6f',*old),'Originalpose');out=pb.rewrite(data,{fid:pb.rebuild(rec,[(k,struct.pack('<6f',*new)if k==b'DATA'else v)for k,v in pb.tags(rec)])});rr,gg=pb.scan(out);require(groups==gg and set(rows)==set(rr)and all(rr[f]==v for f,v in rows.items()if f!=fid),'Allotherrecords/pathsliteral');require(sha(out)==meta['parent'if inverse else'candidate']if meta['candidate']else not inverse,'Expectedresult');return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['forward','inverse']);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 try:
  require(not a.output.exists()and not a.output.is_symlink(),'Occupiedoutput');require(a.output.resolve()!=a.input.resolve(),'Inputoverwrite');mb=Path(__file__).with_name('delta277.json').read_bytes();require(sha(mb)==META_SHA,'Metadata differs');m=json.loads(mb.decode('utf8'));require(m['candidate']is not None,'Unfrozencandidate');out=transform(a.input.read_bytes(),m,a.mode=='inverse');a.output.parent.mkdir(parents=True,exist_ok=True)
  with a.output.open('xb')as f:f.write(out)
  print(sha(out))
 except(ValueError,OSError,KeyError,struct.error)as e:ap.error(str(e))
if __name__=='__main__':main()
