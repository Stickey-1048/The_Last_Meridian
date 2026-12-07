"""Fixed-parent passive porch tabletop recipe; no bundled game assets or installation."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import struct
import sys
sys.dont_write_bytecode = True
PARENT = '327A753097D386FDB46452938CC005B01F3431610D0DCE603FD2DFD0159D0A98'
TARGET = '442F704D8128B4062BF2ADFE5D74F40BF8C47306EF2F19600B1DAD937BE5C4AA'
PARSERS = {
    '7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094',  # public Git LF
    '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C',  # same code, CRLF
}
PLANS = [
    (0x030008B5, 0x030008B7, 'Cup', (-3, -3, 0, 3, 6, 7),
     r'SetDressing\Kitchen\CoffeeCup01.nif',
     (-87846.3828125, 71792.609375, 7785.0087890625, 0., 0., 1.655800700187683),
     'E33C277EE20D5AF4273A733C8940002CC58E8497EEB53ED837DE3261F5EB519A',
     'B49CFC141ED0B3591A3FAC9AB937DD5910CEB738ECCE378016A960844BF53CB7'),
    (0x030008B6, 0x030008B8, 'Can', (-4, -4, 0, 4, 4, 11),
     r'SetDressing\Rubble\TinCan03.nif',
     (-87829.2578125, 71805.1953125, 7785.0087890625, 0., 0., 1.655800700187683),
     'C1AC8FB218AD936597665696E702840E92B4A45EFF8F2D4EDB783047B10DBCF1',
     '5258F0AF2563A5190F0B890BA30A0E71F6B22D4B8B304CBD88861367362A9FB9'),
]
sha = lambda data: hashlib.sha256(data).hexdigest().upper()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def transform(data, parser, inverse=False):
    require(sha(data) == (TARGET if inverse else PARENT), 'Wrong addon input hash')
    rows, groups = parser.scan(data)
    require([v.rstrip(b'\0').decode('ascii') for k, v in parser.tags(rows[0][0]) if k == b'MAST'] ==
            ['Fallout4.esm', 'TheLastMeridian.esp', 'TLMWorldSlice.esp'], 'Master mapping differs')
    version, count, next_id = struct.unpack('<fII', dict(parser.tags(rows[0][0]))[b'HEDR'])
    require((version, count, next_id) == (1., 199 if inverse else 195,
                                         0x8B9 if inverse else 0x8B5), 'Header differs')
    require(len(rows) - 1 == (183 if inverse else 179), 'Nonheader major-record count differs')
    ids = {q[i] for q in PLANS for i in (0, 1)}
    require(ids.issubset(rows) if inverse else not ids.intersection(rows), 'New identity occupied or absent')
    require(0x030008B1 not in rows and {0x030008B2, 0x030008B3, 0x030008B4}.issubset(rows),
            'Bench reservation, retained hat or workbay differs')
    require(max(f & 0xFFFFFF for f in rows if f >> 24 == 3) ==
            (0x8B8 if inverse else 0x8B4), 'Owned allocation differs')
    base_template, base_path = rows[0x03000896]
    ref_template, ref_path = rows[0x03000890]
    require(base_template[:4] == b'STAT' and ref_template[:4] == b'REFR' and
            struct.unpack_from('<I', ref_template, 8)[0] == 0, 'Owned templates differ')
    require(struct.unpack_from('<Ii', ref_path[-1]) == (0xDDE6, 9) and
            any(struct.unpack_from('<Ii', q) == (0x3C, 1) for q in ref_path), 'Porch ancestry differs')
    records = {}
    for bid, rid, role, bounds, model, pose, base_pin, ref_pin in PLANS:
        header = bytearray(base_template[:24])
        struct.pack_into('<I', header, 8, 0)
        struct.pack_into('<I', header, 12, bid)
        base = parser.rebuild(bytes(header), [
            (b'EDID', ('TLM_MercyPorchPassive' + role + '432\0').encode('ascii')),
            (b'OBND', struct.pack('<6h', *bounds)), (b'MODL', model.encode('ascii') + b'\0')])
        header = bytearray(ref_template[:24])
        struct.pack_into('<I', header, 12, rid)
        ref = parser.rebuild(bytes(header), [
            (b'EDID', ('TLM_MercyPorch' + role + '432\0').encode('ascii')),
            (b'NAME', struct.pack('<I', bid)), (b'DATA', struct.pack('<6f', *pose))])
        require(sha(base) == base_pin and sha(ref) == ref_pin, 'Exact authored record differs')
        records[bid] = (base, base_path)
        records[rid] = (ref, ref_path)
        if inverse:
            require(rows[bid] == records[bid] and rows[rid] == records[rid], 'Inserted record/path differs')
    header = parser.rebuild(rows[0][0], [
        (k, struct.pack('<fII', version, 195 if inverse else 199,
                        0x8B5 if inverse else 0x8B9) if k == b'HEDR' else value)
        for k, value in parser.tags(rows[0][0])])
    if inverse:
        result = parser.rewrite(data, {0: header, **{fid: b'' for fid in ids}})
    else:
        body = parser.rewrite(data, {0: header})
        hits = {fid: 0 for fid in ids}

        def insert(at, end, path):
            chunks = []
            while at < end:
                kind, size = struct.unpack_from('<4sI', body, at)
                if kind == b'GRUP':
                    here = path + [body[at + 8:at + 24]]
                    child = insert(at + 24, at + size, here)
                    for fid in sorted(ids):
                        if records[fid][1] == here:
                            child += records[fid][0]
                            hits[fid] += 1
                    chunks.append(kind + struct.pack('<I', 24 + len(child)) + body[at + 8:at + 24] + child)
                    at += size
                else:
                    chunks.append(body[at:at + 24 + size])
                    at += 24 + size
            require(at == end, 'Group boundaries differ')
            return b''.join(chunks)
        result = insert(0, len(body), [])
        rr, gg = parser.scan(result)
        require(all(v == 1 for v in hits.values()) and set(rr) == set(rows) | ids, 'Output membership differs')
        require(all(rr[fid] == value for fid, value in rows.items() if fid != 0), 'Old record/path changed')
        require(all(rr[fid] == value for fid, value in records.items()), 'New record/path differs')
        require(len(groups) == len(gg) and all(a[8:] == b[8:] for a, b in zip(groups, gg)), 'Group metadata differs')
    require(sha(result) == (PARENT if inverse else TARGET), 'Exact output hash differs')
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['forward', 'inverse'])
    for name in ['input', 'parser', 'output']:
        cli.add_argument('--' + name, type=Path, required=True)
    args = cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), 'Occupied output')
        require(all(args.output.resolve() != p.resolve() for p in [args.input, args.parser]), 'Input overwrite')
        require(sha(args.parser.read_bytes()) in PARSERS, 'Wrong public parser')
        spec = importlib.util.spec_from_file_location('bounded_tabletop_parser', args.parser)
        parser = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parser)
        original = args.input.read_bytes()
        result = transform(original, parser, args.mode == 'inverse')
        if args.mode == 'forward':
            require(transform(result, parser, True) == original, 'Whole inverse differs')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('xb') as output:
            output.write(result)
        print(sha(result))
    except (ValueError, OSError, KeyError, struct.error) as error:
        cli.error(str(error))


if __name__ == '__main__':
    main()
