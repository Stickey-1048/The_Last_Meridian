"""Fixed-parent owned ledger model/pose delta. No install or bundled assets."""
from pathlib import Path
import argparse, hashlib, importlib.util, struct
import sys
sys.dont_write_bytecode = True

PARENT = '8C3620915F0C718090D1A73EC43337BA5DEA1B1A65B14B10F420D53BA3B3DB48'
TARGET = 'CB3940F707EF52477A3F71AC3D1928632C27C3BEF98EE668D12EC7E18B72D435'
MAIN = 'C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
WORLD = 'A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD'
PARSERS = ('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094', '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
BOOK, REF = 0x01000817, 0x02000902
BOOK_BEFORE = 'AA277B5DCDC13D65BF39F4FA6BCA18C016679077CB179FC2875EF600FE85140F'
BOOK_AFTER = '1106D8EA3379DED42F477491869215C3A5246D2DCF073F2E7406B7E423343442'
REF_BEFORE = '348944AF958F6CF3CC2D07BDB5F75E9CADDFAAA7F4CF37EA2FF6E2DB5F933218'
REF_AFTER = '135C595BE27F0CA4F18653DEC144DB5404C9E8D40DF92D0B37F5AD0E660429BA'
OLD = (-89204.8359375, 71360.0, 7473.416015625,
       -0.11809251457452774, 0.11222288757562637, 5.426329524604867e-12)
NEW = (-89209.515625, 71411.6171875, 7479.193359375) + OLD[3:]
sha = lambda data: hashlib.sha256(data).hexdigest().upper()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def masters(rows, parser):
    return [v.rstrip(b'\0').decode('ascii')
            for k, v in parser.tags(rows[0][0]) if k == b'MAST']


def transform(data, main, world, parser, inverse=False):
    require(sha(data) == (TARGET if inverse else PARENT), 'Wrong input hash')
    rows, groups = parser.scan(data)
    require(masters(rows, parser) == ['Fallout4.esm', 'TheLastMeridian.esp',
                                     'TLMWorldSlice.esp'], 'Addon master prefix')
    require((BOOK in rows) == inverse, 'Occupied or missing BOOK override')
    ref = rows[REF][0]
    require(sha(ref) == (REF_AFTER if inverse else REF_BEFORE), 'Ledger reference')
    rt = parser.tags(ref)
    require(dict(rt)[b'NAME'] == struct.pack('<I', BOOK), 'Ledger base identity')
    require(dict(rt)[b'DATA'] == struct.pack('<6f', *(NEW if inverse else OLD)),
            'Ledger pose differs')
    restored = parser.rebuild(ref, [(k, struct.pack('<6f', *(OLD if inverse else NEW))
                                    if k == b'DATA' else v) for k, v in rt])
    require(sha(restored) == (REF_BEFORE if inverse else REF_AFTER), 'Pose delta')
    head = rows[0][0]
    version, count, next_id = struct.unpack('<fII', dict(parser.tags(head))[b'HEDR'])
    require((version, count, next_id) == (1., 183 if inverse else 182, 0x8B1),
            'Header contract')
    header = parser.rebuild(head, [
        (k, struct.pack('<fII', version, count - 1 if inverse else count + 1, next_id)
         if k == b'HEDR' else v) for k, v in parser.tags(head)])
    if not inverse:
        require(main is not None and sha(main) == MAIN, 'Wrong project main')
        require(world is not None and sha(world) == WORLD, 'Wrong project world')
        mr, _ = parser.scan(main)
        wr, _ = parser.scan(world)
        require(masters(mr, parser) == ['Fallout4.esm'] and
                masters(wr, parser) == ['Fallout4.esm', 'TheLastMeridian.esp'],
                'Source master prefix')
        require(BOOK in mr and BOOK not in wr, 'Effective BOOK winner')
        base = mr[BOOK][0]
        require(base[:4] == b'BOOK' and sha(base) == BOOK_BEFORE, 'Winning BOOK')
        fields = parser.tags(base)
        require(dict(fields)[b'EDID'] == b'TLM_BOOK_RailMaintLedger\0' and
                dict(fields)[b'MODL'] == b'Props\\Note_LowPoly.nif\0', 'Original model')
        book = parser.rebuild(base, [
            (k, b'Props\\Clipboard.nif\0' if k == b'MODL' else
             struct.pack('<6h', -9, -11, 0, 9, 13, 2) if k == b'OBND' else v)
            for k, v in fields])
        require(sha(book) == BOOK_AFTER, 'Exact owned BOOK override')
        uses = {}
        for source in [mr, wr, rows]:
            for fid, (raw, path) in source.items():
                if raw[:4] == b'REFR' and dict(parser.tags(raw)).get(b'NAME') == struct.pack('<I', BOOK):
                    uses[fid] = raw
        require(set(uses) == {0x0100087B, REF}, 'Shared ledger uses differ')
        body = parser.rewrite(data, {0: header, REF: restored})
        chunks, at, hits = [], 0, 0
        while at < len(body):
            kind, size = struct.unpack_from('<4sI', body, at)
            end = at + (size if kind == b'GRUP' else size + 24)
            chunk = body[at:end]
            if kind == b'GRUP' and chunk[8:12] == b'BOOK' and struct.unpack_from('<i', chunk, 12)[0] == 0:
                chunk = chunk[:4] + struct.pack('<I', size + len(book)) + chunk[8:] + book
                hits += 1
            chunks.append(chunk)
            at = end
        require(hits == 1 and at == len(body), 'Expected one existing BOOK group')
        result = b''.join(chunks)
        rr, gg = parser.scan(result)
        require(set(rr) == set(rows) | {BOOK} and rr[BOOK][0] == book, 'Record membership')
        require(all(rr[f] == r for f, r in rows.items() if f not in (0, REF)),
                'Other records/paths, including Pritchard caption, changed')
        require(rr[REF][1] == rows[REF][1], 'Ledger parent path')
        require(len(gg) == len(groups) and all(a[:4] + a[8:] == b[:4] + b[8:]
                for a, b in zip(groups, gg)), 'Group metadata')
    else:
        require(sha(rows[BOOK][0]) == BOOK_AFTER, 'Candidate BOOK identity')

        def walk(at, end):
            chunks = []
            while at < end:
                kind, size = struct.unpack_from('<4sI', data, at)
                if kind == b'GRUP':
                    child = walk(at + 24, at + size)
                    chunks.append(kind + struct.pack('<I', 24 + len(child)) + data[at + 8:at + 24] + child)
                    at += size
                else:
                    fid = struct.unpack_from('<I', data, at + 12)[0]
                    if fid != BOOK:
                        chunks.append(header if fid == 0 else restored if fid == REF
                                      else data[at:at + 24 + size])
                    at += 24 + size
            require(at == end, 'Inverse boundaries')
            return b''.join(chunks)
        result = walk(0, len(data))
    require(sha(result) == (PARENT if inverse else TARGET), 'Exact output hash')
    return result


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['forward', 'inverse'])
    for n in ['input', 'parser', 'output']:
        cli.add_argument('--' + n, type=Path, required=True)
    for n in ['main', 'world']:
        cli.add_argument('--' + n, type=Path)
    args = cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), 'Occupied output')
        require(all(args.output.resolve() != p.resolve() for p in
                    [args.input, args.parser, args.main, args.world] if p is not None), 'Input overwrite')
        require(sha(args.parser.read_bytes()) in PARSERS, 'Wrong public parser')
        spec = importlib.util.spec_from_file_location('bounded_ledger_parser', args.parser)
        parser = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parser)
        original = args.input.read_bytes()
        result = transform(original, args.main.read_bytes() if args.main else None,
                           args.world.read_bytes() if args.world else None, parser,
                           args.mode == 'inverse')
        if args.mode == 'forward':
            require(transform(result, None, None, parser, True) == original, 'Whole inverse differs')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('xb') as target:
            target.write(result)
        print(sha(result))
    except (ValueError, OSError, KeyError, struct.error) as error:
        cli.error(str(error))


if __name__ == '__main__':
    main()
