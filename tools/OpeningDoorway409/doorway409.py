"""Fixed-parent complete two-member doorway shrub release; licensed native record stays local."""
from pathlib import Path
import argparse, hashlib, importlib.util, struct, sys
sys.dont_write_bytecode = True
PARENT = 'D94F47F14080F4627C56BF279E8A6FDB0427A5CE295AB90EB9AE577BA0F98D55'
TARGET = '3890850C94DF82A8CFFA47A692BDB2BFADC9D2424BBFAFAC77B0BCE1628E1341'
PARSERS = ('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094', '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
NATIVES = {0x56BD0: ('84B31931393587513E443E61B0E110C2101FCFA160A3CD4737CC480ECDB21DC7','F5C1B3C2CFC84CB64468EF87162B3AD350DAD058AEBB41C98CEEC5D0977BED7F',0x133855),0x56BD2: ('C443E7BA68BE529125D123CCDCC21818B0E698FBA29C49171AEDC7C2D2016D20','C443E7BA68BE529125D123CCDCC21818B0E698FBA29C49171AEDC7C2D2016D20',0x133853)}
IDS, CELL, MESH = set(NATIVES), 0xDDE6, 2884260722
NATIVE_PATH = [(1145852503,0),(60,1),(4294901760,4),(4294770690,5),(56806,6),(56806,9)]
sha = lambda data: hashlib.sha256(data).hexdigest().upper()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def native_records(master, parser):
    require(master is not None and master.name.lower() == 'fallout4.esm', 'Explicit local Fallout4.esm required')
    found = {}
    with master.open('rb') as stream:
        stream.seek(0,2); end = stream.tell(); stream.seek(0)
        def walk(limit,path):
            require(len(path)<=32, 'Unexpected master nesting')
            while stream.tell()<limit:
                at=stream.tell(); head=stream.read(24)
                require(len(head)==24,'Truncated master header')
                kind,size=struct.unpack_from('<4sI',head)
                if kind==b'GRUP':
                    require(size>=24 and at+size<=limit,'Master group boundary')
                    walk(at+size,path+[struct.unpack_from('<Ii',head,8)])
                else:
                    require(at+24+size<=limit,'Master record boundary')
                    fid=struct.unpack_from('<I',head,12)[0]
                    if fid in IDS:
                        require(fid not in found and size<=4096,'Duplicate/oversized target')
                        found[fid]=(head+stream.read(size),path)
                    else: stream.seek(size,1)
            require(stream.tell()==limit,'Master traversal boundary')
        walk(end,[])
    require(set(found)==IDS,'Native targets absent')
    result={}
    for fid,(raw,path) in found.items():
        native_hash,output_hash,base=NATIVES[fid]
        require(sha(raw)==native_hash and path==NATIVE_PATH,'Native provenance differs')
        require(raw[:4]==b'REFR' and struct.unpack_from('<I',raw,8)[0]==0,'Native type/flags')
        tags=parser.tags(raw)
        require(len(tags)==len(dict(tags)) and set(dict(tags))=={b'NAME',b'XSCL',b'DATA'},'Native semantics differ')
        require(dict(tags)[b'NAME']==struct.pack('<I',base),'Native base differs')
        changed=raw[:8]+struct.pack('<I',0x800)+raw[12:] if fid==0x56BD0 else raw
        require(sha(changed)==output_hash,'Native override hash differs')
        result[fid]=changed
    return result

def transform(data, parser, master=None, inverse=False):
    require(sha(data) == (TARGET if inverse else PARENT), 'Wrong input hash')
    rows, _ = parser.scan(data)
    require(IDS.intersection(rows) == (IDS if inverse else set()), 'Unexpected target override presence')
    header, cell = rows[0][0], rows[CELL][0]
    require([v.rstrip(b'\0').decode('ascii') for k,v in parser.tags(header) if k == b'MAST'] == ['Fallout4.esm','TheLastMeridian.esp','TLMWorldSlice.esp'], 'Master prefix differs')
    version, count, next_id = struct.unpack('<fII', dict(parser.tags(header))[b'HEDR'])
    require((version,count,next_id) == (1,190 if inverse else 188,0x8B1), 'Header contract differs')
    require(struct.unpack_from('<I', cell, 8)[0] == 0x40080, 'NoPreVis flags differ')
    tags = parser.tags(cell)
    require(len(tags) == len(dict(tags)), 'Duplicate cell fields')
    x = dict(tags)[b'XCRI']
    nm, nw = struct.unpack_from('<II', x)
    require((nm,nw) == ((33,182) if inverse else (34,186)), 'XCRI inventory differs')
    meshes = list(struct.unpack_from('<' + 'I'*nm, x, 8))
    pairs = list(struct.iter_unpack('<II', x[8+4*nm:]))
    require(len(pairs)*2 == nw, 'XCRI pair boundaries differ')
    xpri = dict(tags)[b'XPRI']
    require(len(xpri) == 20 and not IDS.intersection(struct.unpack('<5I', xpri)), 'XPRI membership differs')
    if inverse:
        require(all(sha(rows[f][0])==NATIVES[f][1] for f in IDS) and MESH not in meshes and all(f not in IDS and m!=MESH for f,m in pairs),'Unexpected inverse targets')
        meshes.insert(27,MESH)
        pairs.insert(39,(0x56BD0,MESH)); pairs.insert(59,(0x56BD2,MESH))
        overrides={}
    else:
        require(meshes.count(MESH)==1 and meshes[27]==MESH and [(f,m) for f,m in pairs if m==MESH]==[(0x56BD0,MESH),(0x56BD2,MESH)] and pairs[39]==(0x56BD0,MESH) and pairs[59]==(0x56BD2,MESH),'Not exact complete two-member group')
        meshes=[m for m in meshes if m!=MESH];pairs=[q for q in pairs if q[1]!=MESH]
        overrides=native_records(master,parser)
    new_x = struct.pack('<II',len(meshes),2*len(pairs)) + struct.pack('<'+'I'*len(meshes),*meshes) + b''.join(struct.pack('<II',*q) for q in pairs)
    new_cell = parser.rebuild(cell, [(k,new_x if k == b'XCRI' else v) for k,v in tags])
    new_header = parser.rebuild(header, [(k,struct.pack('<fII',version,count-2 if inverse else count+2,next_id) if k == b'HEDR' else v) for k,v in parser.tags(header)])
    hits = []
    def walk(at, end):
        chunks = []
        while at < end:
            kind, size = struct.unpack_from('<4sI', data, at)
            if kind == b'GRUP':
                content = walk(at+24, at+size)
                if struct.unpack_from('<Ii', data, at+8) == (CELL,9):
                    hits.append(1)
                    if not inverse:
                        content += b''.join(overrides[f] for f in sorted(IDS))
                chunks.append(kind + struct.pack('<I',24+len(content)) + data[at+8:at+24] + content)
                at += size
            else:
                fid = struct.unpack_from('<I', data, at+12)[0]
                if not (inverse and fid in IDS):
                    chunks.append(new_header if fid == 0 else new_cell if fid == CELL else data[at:at+24+size])
                at += 24+size
        require(at == end, 'Record/group traversal boundary differs')
        return b''.join(chunks)
    result = walk(0,len(data))
    require(hits == [1], 'Expected one existing cell temporary group')
    require(sha(result) == (PARENT if inverse else TARGET), 'Exact output hash differs')
    rr, _ = parser.scan(result)
    require(all(rr[f] == value for f,value in rows.items() if f not in {0,CELL}|IDS), 'Other records or paths changed')
    return result

def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['forward','inverse'])
    for name in ['input','parser','output']:
        cli.add_argument('--'+name, type=Path, required=True)
    cli.add_argument('--master', type=Path)
    args = cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), 'Occupied output')
        require(all(args.output.resolve() != p.resolve() for p in [args.input,args.parser,args.master] if p is not None), 'Input overwrite')
        require(sha(args.parser.read_bytes()) in PARSERS, 'Wrong public parser')
        spec = importlib.util.spec_from_file_location('bounded_doorway_parser',args.parser)
        parser = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parser)
        original = args.input.read_bytes()
        result = transform(original,parser,args.master,args.mode == 'inverse')
        if args.mode == 'forward':
            require(transform(result,parser,inverse=True) == original, 'Whole inverse differs')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('xb') as target:
            target.write(result)
        print(sha(result))
    except (ValueError,OSError,KeyError,struct.error) as error:
        cli.error(str(error))

if __name__ == '__main__':
    main()
