"""Fixed-parent Pritchard hat appearance recipe. No bundled game assets or installation."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import struct
import sys
sys.dont_write_bytecode = True

PARENT = 'D94F47F14080F4627C56BF279E8A6FDB0427A5CE295AB90EB9AE577BA0F98D55'
TARGET = 'B1691DEB7D47B19794DB3B5D0F17608A769A878BAD81D601ACA5C0452CA621BD'
MAIN = 'C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
WORLD = 'E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423'
PARSERS = ('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094', '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
HAT, OUTFIT, BENCH = 0x030008B2, 0x01000F87, 0x030008B1
NATIVE = {
    0x000B3F4D: '086E254C2A4260182F2B10F6D6A772B5EAC389990A6846348FE64FFD3F681ED8',
    0x000E5086: '4DE6FB91F980FEEBD58D8AE378774A89267B49587EF9DD0A168A4E20D550AAE9',
    0x000B3F4A: 'EA00C253BC317A6F331ACAB74DFAA369C14581C5F4D24F2DF581CF9083CB2F59',
    0x000E5085: '18D9A3DADED42AE0E43DFB6FD224F899D7C547880E87D9943F02ABC061865570',
}
NPCS = {
    0x0100083A: '469BEF0971B8C1C2C63C71034B8F719980F0B155C2D465170C7848F190CAB21D',
    0x0100083B: '5BDFB663D36DD15131B305530E944FC23D7871563CBD46F5A52A4107D47D5676',
}
sha = lambda data: hashlib.sha256(data).hexdigest().upper()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def masters(rows, parser):
    return [v.rstrip(b'\0').decode('ascii') for k, v in parser.tags(rows[0][0])
            if k == b'MAST']


def native_records(path):
    """Stream exact required native records; never export or load unrelated payloads."""
    found = {}
    with path.open('rb') as source:
        source.seek(0, 2)
        end = source.tell()
        source.seek(0)

        def walk(limit):
            while source.tell() < limit:
                at = source.tell()
                header = source.read(24)
                require(len(header) == 24, 'Short native header')
                kind, size, flags, fid = struct.unpack_from('<4sIII', header)
                stop = at + (size if kind == b'GRUP' else size + 24)
                require(stop <= limit and stop > at, 'Native record bounds')
                if kind == b'GRUP':
                    require(size >= 24, 'Native group size')
                    walk(stop)
                elif fid in NATIVE:
                    require(fid not in found, 'Duplicate native donor')
                    found[fid] = header + source.read(size)
                else:
                    source.seek(size, 1)
            require(source.tell() == limit, 'Native group endpoint')
        walk(end)
    require(set(found) == set(NATIVE), 'Missing native donors')
    require(all(sha(found[f]) == pin for f, pin in NATIVE.items()), 'Wrong native donor bytes')
    return found


def transform(data, parser, main=None, world=None, native=None, inverse=False):
    require(sha(data) == (TARGET if inverse else PARENT), 'Wrong addon input hash')
    rows, groups = parser.scan(data)
    require(masters(rows, parser) == ['Fallout4.esm', 'TheLastMeridian.esp',
                                     'TLMWorldSlice.esp'], 'Addon master mapping')
    version, count, next_id = struct.unpack('<fII', dict(parser.tags(rows[0][0]))[b'HEDR'])
    require((version, count, next_id) == (1., 190 if inverse else 188,
                                         0x8B3 if inverse else 0x8B1), 'Header contract')
    require(BENCH not in rows, 'Reserved bench identity occupied')
    header = parser.rebuild(rows[0][0], [
        (k, struct.pack('<fII', version, 188 if inverse else 190,
                        0x8B1 if inverse else 0x8B3) if k == b'HEDR' else v)
        for k, v in parser.tags(rows[0][0])])
    if inverse:
        require(HAT in rows and OUTFIT in rows, 'Candidate components absent')
        pieces, at, removed = [], 0, []
        while at < len(data):
            kind, size = struct.unpack_from('<4sI', data, at)
            stop = at + (size if kind == b'GRUP' else size + 24)
            chunk = data[at:stop]
            if kind == b'GRUP' and struct.unpack_from('<i', chunk, 12)[0] == 0 and chunk[8:12] in (b'ARMO', b'OTFT'):
                expected = HAT if chunk[8:12] == b'ARMO' else OUTFIT
                require(chunk[24:] == rows[expected][0], 'Candidate group is not sole component')
                removed.append(expected)
            else:
                pieces.append(header if kind != b'GRUP' and struct.unpack_from('<I', chunk, 12)[0] == 0 else chunk)
            at = stop
        require(at == len(data) and sorted(removed) == sorted([HAT, OUTFIT]), 'Inverse group scope')
        result = b''.join(pieces)
    else:
        require(main is not None and sha(main) == MAIN, 'Wrong project main')
        require(world is not None and sha(world) == WORLD, 'Wrong project world')
        mr, _ = parser.scan(main)
        wr, _ = parser.scan(world)
        require(masters(mr, parser) == ['Fallout4.esm'] and masters(wr, parser) ==
                ['Fallout4.esm', 'TheLastMeridian.esp'], 'Project master mapping')
        wins = dict(mr)
        wins.update(wr)
        wins.update(rows)
        require(HAT not in wins and BENCH not in wins and OUTFIT not in rows,
                'Occupied hat, bench or outfit override')
        require(max(f & 0xFFFFFF for f in rows if f >> 24 == 3) == 0x8B0, 'Actual own allocation differs')
        require(OUTFIT in mr and OUTFIT not in wr, 'Winning original outfit differs')
        require(all(sha(wins[f][0]) == pin for f, pin in NPCS.items()), 'Named NPC bytes differ')
        require(dict(parser.tags(wins[0x02000910][0]))[b'NAME'] == struct.pack('<I', 0x0100083A), 'Pritchard actor identity')
        require(dict(parser.tags(wins[0x02000911][0]))[b'NAME'] == struct.pack('<I', 0x0100083B), 'Ada actor identity')
        uses = [f for f, (raw, path) in wins.items() if raw[:4] == b'NPC_' and
                dict(parser.tags(raw)).get(b'DOFT') == struct.pack('<I', OUTFIT)]
        require(uses == [0x0100083A], 'Pritchard outfit is shared')
        original = wins[OUTFIT][0]
        require(original[:4] == b'OTFT' and dict(parser.tags(original))[b'INAM'] ==
                struct.pack('<2I', 0x000B3F4C, 0x000B3F4D), 'Original coat and hat order')
        require(native is not None and set(native) == set(NATIVE), 'Native donor inputs absent')
        require(all(sha(native[f]) == pin for f, pin in NATIVE.items()), 'Wrong native donor bytes')
        old = dict(parser.tags(native[0x000B3F4D]))
        visual = native[0x000E5086]
        vt = dict(parser.tags(visual))
        old_arma = dict(parser.tags(native[0x000B3F4A]))
        new_arma = dict(parser.tags(native[0x000E5085]))
        require(vt[b'RNAM'] == old[b'RNAM'] and old_arma[b'RNAM'] == new_arma[b'RNAM'], 'Native human race compatibility')
        require(vt[b'MODL'] == struct.pack('<I', 0x000E5085) and
                old[b'EITM'] == struct.pack('<I', 0x00165555), 'Armature or preserved effect')
        require(all(b'VMAD' not in dict(parser.tags(raw)) for raw in native.values()), 'Unexpected apparel script')
        fields = []
        for k, value in parser.tags(visual):
            if k == b'EDID':
                value = b'TLM_PritchardWornBrimHat402\0'
            elif k == b'FULL':
                value = b'Worn brimmed hat\0'
            elif k == b'DESC':
                value = b'\0'
            elif k in (b'EITM', b'DATA'):
                value = old[k]
            fields.append((k, value))
        h = bytearray(visual[:24])
        struct.pack_into('<I', h, 12, HAT)
        hat = parser.rebuild(bytes(h), fields)
        outfit = parser.rebuild(original, [(k, struct.pack('<2I', 0x000B3F4C, HAT)
                                           if k == b'INAM' else value)
                                          for k, value in parser.tags(original)])
        require(not any(struct.unpack_from('<i', q, 12)[0] == 0 and q[8:12] in
                        (b'ARMO', b'OTFT') for q in groups), 'Existing apparel top group')
        top = next(q for q in groups if struct.unpack_from('<i', q, 12)[0] == 0)
        additions = []
        for kind, record in [(b'ARMO', hat), (b'OTFT', outfit)]:
            group = bytearray(top)
            group[8:12] = kind
            struct.pack_into('<I', group, 4, 24 + len(record))
            struct.pack_into('<i', group, 12, 0)
            additions.append(bytes(group) + record)
        body = parser.rewrite(data, {0: header})
        at, insertion = 0, None
        while at < len(body):
            kind, size = struct.unpack_from('<4sI', body, at)
            if kind == b'GRUP' and body[at + 8:at + 12] == b'WRLD':
                insertion = at
                break
            at += size if kind == b'GRUP' else size + 24
        require(insertion is not None, 'World group absent')
        result = body[:insertion] + b''.join(additions) + body[insertion:]
        rr, gg = parser.scan(result)
        require(set(rr) == set(rows) | {HAT, OUTFIT}, 'Output membership differs')
        require(all(rr[f] == value for f, value in rows.items() if f != 0), 'Existing record/path changed')
        require(dict(parser.tags(rr[HAT][0]))[b'EITM'] == old[b'EITM'] and
                dict(parser.tags(rr[HAT][0]))[b'DATA'] == old[b'DATA'], 'Preserved effects or stats changed')
    require(sha(result) == (PARENT if inverse else TARGET), 'Exact output hash differs')
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['forward', 'inverse'])
    for name in ['input', 'output', 'parser', 'fallout4']:
        cli.add_argument('--' + name, type=Path, required=True)
    for name in ['main', 'world']:
        cli.add_argument('--' + name, type=Path)
    args = cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), 'Occupied output')
        require(args.fallout4.name.casefold() == 'fallout4.esm' and args.fallout4.is_file(), 'Local licensed Fallout4.esm required')
        require(not args.output.resolve().is_relative_to(args.fallout4.resolve().parent), 'Output inside licensed Data refused')
        require(all(args.output.resolve() != q.resolve() for q in
                    [args.input, args.parser, args.fallout4, args.main, args.world] if q is not None), 'Input overwrite')
        require(sha(args.parser.read_bytes()) in PARSERS, 'Wrong public parser')
        spec = importlib.util.spec_from_file_location('bounded_wardrobe_parser', args.parser)
        parser = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parser)
        original = args.input.read_bytes()
        result = transform(original, parser,
                           args.main.read_bytes() if args.main else None,
                           args.world.read_bytes() if args.world else None,
                           native_records(args.fallout4) if args.mode == 'forward' else None,
                           args.mode == 'inverse')
        if args.mode == 'forward':
            require(transform(result, parser, inverse=True) == original, 'Whole inverse differs')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('xb') as target:
            target.write(result)
        print(sha(result))
    except (ValueError, OSError, KeyError, struct.error, StopIteration) as error:
        cli.error(str(error))


if __name__ == '__main__':
    main()
