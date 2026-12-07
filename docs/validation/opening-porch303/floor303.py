"""Fixed-parent singleton floor-vine release; licensed native record stays local."""
from pathlib import Path
import argparse, hashlib, importlib.util, struct, sys
sys.dont_write_bytecode = True
PARENT = '09C1DA11679D2589AE905E507788A47CF3088C312EA01C569053D15CCB3F79F8'
TARGET = '5E41EA49C5597B27E8307C5658BAB38A68C143ED8FAD0AC67C423641DD405F44'
PARSER = '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C'
NATIVE = 'AA95972B4D757C59CC3B3ACAD6EDA88999F43480116515A1BB9F47731F07A7C7'
OVERRIDE = 'F2A267A4DBA907BD526F3792B0081C7465D444D9E3584F836355373DE1C813C3'
FID, CELL, MESH = 0x001C93FE, 0x0000DDE6, 883756055
NATIVE_PATH = [(1145852503,0),(60,1),(4294901760,4),(4294770690,5),(56806,6),(56806,9)]
sha = lambda data: hashlib.sha256(data).hexdigest().upper()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def native_record(master, parser):
    require(master is not None and master.name.lower() == 'fallout4.esm', 'Explicit local Fallout4.esm required')
    found = []
    with master.open('rb') as stream:
        stream.seek(0, 2)
        end = stream.tell()
        stream.seek(0)
        def walk(limit, path):
            require(len(path) <= 32, 'Unexpected master nesting')
            while stream.tell() < limit:
                at = stream.tell()
                head = stream.read(24)
                require(len(head) == 24, 'Truncated master header')
                kind, size = struct.unpack_from('<4sI', head)
                if kind == b'GRUP':
                    require(size >= 24 and at + size <= limit, 'Master group boundary')
                    walk(at + size, path + [struct.unpack_from('<Ii', head, 8)])
                else:
                    require(at + 24 + size <= limit, 'Master record boundary')
                    if struct.unpack_from('<I', head, 12)[0] == FID:
                        require(not found and size <= 4096, 'Duplicate or oversized native target')
                        found.append((head + stream.read(size), path))
                    else:
                        stream.seek(size, 1)
            require(stream.tell() == limit, 'Master traversal boundary')
        walk(end, [])
    require(len(found) == 1, 'Native target absent')
    record, path = found[0]
    require(sha(record) == NATIVE and path == NATIVE_PATH, 'Native target provenance differs')
    require(record[:4] == b'REFR' and struct.unpack_from('<I', record, 8)[0] == 0, 'Native target kind/flags differ')
    tags = parser.tags(record)
    require(len(tags) == len(dict(tags)) and set(dict(tags)) <= {b'NAME',b'XSCL',b'DATA'}, 'Unexpected native target fields')
    require(dict(tags)[b'NAME'] == struct.pack('<I', 0x4C901), 'Native target base differs')
    result = record[:8] + struct.pack('<I', 0x800) + record[12:]
    require(sha(result) == OVERRIDE, 'Native flag-only override differs')
    return result

def transform(data, parser, master=None, inverse=False):
    require(sha(data) == (TARGET if inverse else PARENT), 'Wrong input hash')
    rows, _ = parser.scan(data)
    require((FID in rows) == inverse, 'Unexpected target override presence')
    header, cell = rows[0][0], rows[CELL][0]
    require([v.rstrip(b'\0').decode('ascii') for k,v in parser.tags(header) if k == b'MAST'] == ['Fallout4.esm','TheLastMeridian.esp','TLMWorldSlice.esp'], 'Master prefix differs')
    version, count, next_id = struct.unpack('<fII', dict(parser.tags(header))[b'HEDR'])
    require((version,count,next_id) == (1,180 if inverse else 179,0x8B1), 'Header contract differs')
    require(struct.unpack_from('<I', cell, 8)[0] == 0x40080, 'NoPreVis flags differ')
    tags = parser.tags(cell)
    require(len(tags) == len(dict(tags)), 'Duplicate cell fields')
    x = dict(tags)[b'XCRI']
    nm, nw = struct.unpack_from('<II', x)
    require((nm,nw) == ((34,186) if inverse else (35,188)), 'XCRI inventory differs')
    meshes = list(struct.unpack_from('<' + 'I'*nm, x, 8))
    pairs = list(struct.iter_unpack('<II', x[8+4*nm:]))
    require(len(pairs)*2 == nw, 'XCRI pair boundaries differ')
    xpri = dict(tags)[b'XPRI']
    require(len(xpri) == 20 and FID not in struct.unpack('<5I', xpri), 'XPRI membership differs')
    if inverse:
        require(sha(rows[FID][0]) == OVERRIDE and MESH not in meshes and all(f != FID and m != MESH for f,m in pairs), 'Unexpected inverse target')
        meshes.insert(10, MESH)
        pairs.insert(12, (FID,MESH))
        override = None
    else:
        require(meshes.count(MESH) == 1 and meshes[10] == MESH and [(f,m) for f,m in pairs if m == MESH] == [(FID,MESH)] and pairs[12] == (FID,MESH), 'Release is not exact complete singleton')
        meshes = [m for m in meshes if m != MESH]
        pairs = [q for q in pairs if q[1] != MESH]
        override = native_record(master, parser)
    new_x = struct.pack('<II',len(meshes),2*len(pairs)) + struct.pack('<'+'I'*len(meshes),*meshes) + b''.join(struct.pack('<II',*q) for q in pairs)
    new_cell = parser.rebuild(cell, [(k,new_x if k == b'XCRI' else v) for k,v in tags])
    new_header = parser.rebuild(header, [(k,struct.pack('<fII',version,count-1 if inverse else count+1,next_id) if k == b'HEDR' else v) for k,v in parser.tags(header)])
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
                        content += override
                chunks.append(kind + struct.pack('<I',24+len(content)) + data[at+8:at+24] + content)
                at += size
            else:
                fid = struct.unpack_from('<I', data, at+12)[0]
                if not (inverse and fid == FID):
                    chunks.append(new_header if fid == 0 else new_cell if fid == CELL else data[at:at+24+size])
                at += 24+size
        require(at == end, 'Record/group traversal boundary differs')
        return b''.join(chunks)
    result = walk(0,len(data))
    require(hits == [1], 'Expected one existing cell temporary group')
    require(sha(result) == (PARENT if inverse else TARGET), 'Exact output hash differs')
    rr, _ = parser.scan(result)
    require(all(rr[f] == value for f,value in rows.items() if f not in [0,CELL,FID]), 'Other records or paths changed')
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
        require(sha(args.parser.read_bytes()) == PARSER, 'Wrong public parser')
        spec = importlib.util.spec_from_file_location('bounded_floor_parser',args.parser)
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
