"""Fixed-parent three-panel passive Mercy road edge; no bundled assets or installation."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import struct
import sys
sys.dont_write_bytecode = True
PARENT = '442F704D8128B4062BF2ADFE5D74F40BF8C47306EF2F19600B1DAD937BE5C4AA'
TARGET = 'DBAA09F302325441ACEAE91A0FCE7F6CB5AF5696D4F05215D78CDA57B4A0686A'
PARSERS = {
    '7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094',  # public Git LF
    '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C',  # same code, CRLF
}
PLANS = [
    (0x030008B9, 'MercyApproachGuardrail1', 0.8999999761581421,
     (-88904.0, 71420.0, 7496.17431640625, -0.1897919625043869, 0.25269538164138794, 0.15000000596046448),
     '29215BD8411AD928FBB149DFAD1880A3C3B32FB55FF1ECCBE8344F8D576A03AA'),
    (0x030008BA, 'MercyApproachGuardrail2', 1.0,
     (-88780.0, 71460.0, 7546.37548828125, -0.17019766569137573, 0.39845263957977295, 0.15000000596046448),
     '45B148DADDEFE7328F7028DE52C536DB7E895D00151D5891197ED05115360214'),
    (0x030008BB, 'MercyApproachGuardrail3', 1.0,
     (-88640.0, 71400.0, 7598.01220703125, -0.19327832758426666, 0.3567280173301697, 0.15000000596046448),
     '8B2B1217344BC95AA5F691593DCFFB501A12AFCAB54444316FE2CC402876D4ED'),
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
    require((version, count, next_id) == (1., 202 if inverse else 199,
                                         0x8BC if inverse else 0x8B9), 'Header differs')
    require(len(rows) - 1 == (186 if inverse else 183), 'Nonheader major-record count differs')
    ids = {q[0] for q in PLANS}
    require(ids.issubset(rows) if inverse else not ids.intersection(rows), 'New identity occupied or absent')
    require(0x030008B1 not in rows and set(range(0x030008B2, 0x030008B9)).issubset(rows),
            'Bench reservation, retained hat or workbay differs')
    require(max(f & 0xFFFFFF for f in rows if f >> 24 == 3) ==
            (0x8BB if inverse else 0x8B8), 'Owned allocation differs')
    template, path = rows[0x03000890]
    require(template[:4] == b'REFR' and struct.unpack_from('<I', template, 8)[0] == 0,
            'Owned reference template differs')
    require(struct.unpack_from('<Ii', path[-1]) == (0xDDE6, 9) and
            any(struct.unpack_from('<Ii', q) == (0x3C, 1) for q in path), 'Porch/road ancestry differs')
    records = {}
    for fid, role, scale, pose, pin in PLANS:
        header = bytearray(template[:24])
        struct.pack_into('<I', header, 12, fid)
        record = parser.rebuild(bytes(header), [
            (b'EDID', ('TLM_MercyRoadEdge438_' + role + '\0').encode('ascii')),
            (b'NAME', struct.pack('<I', 0x00118F79)),
            (b'XSCL', struct.pack('<f', scale)),
            (b'DATA', struct.pack('<6f', *pose))])
        require(sha(record) == pin, 'Exact authored reference differs')
        records[fid] = record
        if inverse:
            require(rows[fid] == (record, path), 'Inserted record/path differs')
    header = parser.rebuild(rows[0][0], [
        (k, struct.pack('<fII', version, 199 if inverse else 202,
                        0x8B9 if inverse else 0x8BC) if k == b'HEDR' else value)
        for k, value in parser.tags(rows[0][0])])
    if inverse:
        result = parser.rewrite(data, {0: header, **{fid: b'' for fid in ids}})
    else:
        body = parser.rewrite(data, {0: header})
        hits = 0

        def insert(at, end, parents):
            nonlocal hits
            chunks = []
            while at < end:
                kind, size = struct.unpack_from('<4sI', body, at)
                if kind == b'GRUP':
                    here = parents + [body[at + 8:at + 24]]
                    child = insert(at + 24, at + size, here)
                    if here == path:
                        child += b''.join(records[fid] for fid in sorted(ids))
                        hits += 1
                    chunks.append(kind + struct.pack('<I', 24 + len(child)) + body[at + 8:at + 24] + child)
                    at += size
                else:
                    chunks.append(body[at:at + 24 + size])
                    at += 24 + size
            require(at == end, 'Group boundaries differ')
            return b''.join(chunks)
        result = insert(0, len(body), [])
        rr, gg = parser.scan(result)
        require(hits == 1 and set(rr) == set(rows) | ids, 'Output membership differs')
        require(all(rr[fid] == value for fid, value in rows.items() if fid != 0), 'Old record/path changed')
        require(all(rr[fid] == (value, path) for fid, value in records.items()), 'New record/path differs')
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
        spec = importlib.util.spec_from_file_location('bounded_road_edge_parser', args.parser)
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
