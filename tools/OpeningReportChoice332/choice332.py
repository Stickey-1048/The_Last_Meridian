"""Fixed-parent owned Pritchard evidence-report choice label. No install or licensed assets."""
from pathlib import Path
import argparse,hashlib,importlib.util,struct,sys
sys.dont_write_bytecode = True
PARENT='AD8738F1E39A656FEA9B3C4ED9754DBD8C05BA6A4BD81F49E8E87FD879C8A154'
MAIN='C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
WORLD='A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD'
TARGET='8C3620915F0C718090D1A73EC43337BA5DEA1B1A65B14B10F420D53BA3B3DB48'
PARSERS=('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094', '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
WINNER='A2C0B8DD297221780A5B4E67CE21628E224DA52AD20E519E542410B68732BEAA'
FID=0x01000869
OLD=b"There's something else from that train.\0"
NEW=b'[Optional] Report the maintenance ledger.\0'
sha=lambda data:hashlib.sha256(data).hexdigest().upper()

def require(condition,reason):
    if not condition:raise ValueError(reason)

def masters(rows,parser):
    return [v.rstrip(b'\0').decode('ascii') for k,v in parser.tags(rows[0][0]) if k==b'MAST']

def transform(data,main,world,parser,inverse=False):
    rows,_=parser.scan(data)
    if not inverse:require(FID not in rows,'Occupied Pritchard message override')
    require(sha(data)==(TARGET if inverse else PARENT),'Wrong input hash')
    require(masters(rows,parser)==['Fallout4.esm','TheLastMeridian.esp','TLMWorldSlice.esp'],'Addon master prefix differs')
    head=rows[0][0]
    version,count,next_id=struct.unpack('<fII',dict(parser.tags(head))[b'HEDR'])
    require((version,count,next_id)==(1,182 if inverse else 181,0x8B1),'Header contract differs')
    header=parser.rebuild(head,[(k,struct.pack('<fII',version,count-1 if inverse else count+1,next_id) if k==b'HEDR' else v) for k,v in parser.tags(head)])
    if not inverse:
        require(main is not None and sha(main)==MAIN,'Wrong project main')
        require(world is not None and sha(world)==WORLD,'Wrong project world')
        mr,_=parser.scan(main);wr,_=parser.scan(world)
        require(masters(mr,parser)==['Fallout4.esm'] and masters(wr,parser)==['Fallout4.esm','TheLastMeridian.esp'],'Source master prefix differs')
        require(FID in mr and FID not in wr,'Effective winner differs')
        base=mr[FID][0]
        require(base[:4]==b'MESG' and sha(base)==WINNER,'Winning message differs')
        tags=parser.tags(base);indices=[i for i,(k,v) in enumerate(tags) if k==b'ITXT']
        require(indices==[5,6] and tags[5][1]==b'Continue\0' and tags[6][1]==OLD,'Two-button order differs')
        fields=tags.copy();fields[6]=(b'ITXT',NEW)
        message=parser.rebuild(base,fields)
        body=parser.rewrite(data,{0:header});chunks=[];at=0;hits=0
        while at<len(body):
            kind,size=struct.unpack_from('<4sI',body,at);length=size if kind==b'GRUP' else size+24
            chunk=body[at:at+length]
            if kind==b'GRUP' and chunk[8:12]==b'MESG' and struct.unpack_from('<i',chunk,12)[0]==0:
                chunk=chunk[:4]+struct.pack('<I',size+len(message))+chunk[8:]+message;hits+=1
            chunks.append(chunk);at+=length
        require(hits==1 and at==len(body),'Expected one existing MESG group')
        result=b''.join(chunks)
        rr,_=parser.scan(result)
        require(set(rr)==set(rows)|{FID} and all(rr[f]==record for f,record in rows.items() if f!=0),'Other records or paths changed')
        require(parser.tags(rr[FID][0])==fields,'Message fields differ')
    else:
        require(FID in rows and rows[FID][0][:4]==b'MESG','Missing message override')
        def walk(at,end):
            chunks=[]
            while at<end:
                kind,size=struct.unpack_from('<4sI',data,at)
                if kind==b'GRUP':
                    content=walk(at+24,at+size)
                    chunks.append(kind+struct.pack('<I',24+len(content))+data[at+8:at+24]+content);at+=size
                else:
                    fid=struct.unpack_from('<I',data,at+12)[0]
                    if fid!=FID:chunks.append(header if fid==0 else data[at:at+24+size])
                    at+=24+size
            require(at==end,'Inverse boundaries differ')
            return b''.join(chunks)
        result=walk(0,len(data))
    require(sha(result)==(PARENT if inverse else TARGET),'Exact output hash differs')
    return result

def main():
    cli=argparse.ArgumentParser();cli.add_argument('mode',choices=['forward','inverse'])
    for n in ['input','parser','output']:cli.add_argument('--'+n,type=Path,required=True)
    for n in ['main','world']:cli.add_argument('--'+n,type=Path)
    args=cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(),'Occupied output')
        require(all(args.output.resolve()!=p.resolve() for p in [args.input,args.parser,args.main,args.world] if p is not None),'Input overwrite')
        require(sha(args.parser.read_bytes()) in PARSERS,'Wrong public parser')
        spec=importlib.util.spec_from_file_location('bounded_choice_parser',args.parser)
        parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
        original=args.input.read_bytes()
        result=transform(original,args.main.read_bytes() if args.main else None,args.world.read_bytes() if args.world else None,parser,args.mode=='inverse')
        if args.mode=='forward':require(transform(result,None,None,parser,True)==original,'Whole inverse differs')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('xb') as target:target.write(result)
        print(sha(result))
    except(ValueError,OSError,KeyError,struct.error) as error:cli.error(str(error))

if __name__=='__main__':main()
