"""Fixed-parent owned porch workbay delta; no bundled assets or installation."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import struct
import sys
sys.dont_write_bytecode = True

PARENT = '3890850C94DF82A8CFFA47A692BDB2BFADC9D2424BBFAFAC77B0BCE1628E1341'
TARGET = '405DA7217ABA18DBA5031E597966A6D00D4874FBEE8DE4EEF4F5DA846D93D5A5'
PARSERS = ('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094', '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
BENCH, LAMP = 0x03000890, 0x03000892
BEFORE_LAMP = 'D151B914448B092DDC275CF5CDDB3A927B7980A6FCE13E533E0F199DB953E65C'
AFTER_LAMP = 'D5365C99FFD27596454672E0B09E1C9BB624029BA791C94548E15FF28EC8A3E2'
BEFORE_POSE = (-87929.0390625, 71731.359375, 7791.08984375,
               -0.0013880414189770818, 0.12922024726867676, 3.2265970706939697)
AFTER_POSE = (-87840.7890625, 71764.03125, 7785.0087890625,
              0., 0., 1.655800700187683)
PLANS = [
    (0x030008B3, 0x0006F9DA, 'SideTable', .75,
     (-87839.7734375, 71775.984375, 7742.513671875, 0., 0., 1.655800700187683),
     '49190CE077E8ABF0FCD119020C7CDE6077F5583A41463A3E62259270AC1A0AED'),
    (0x030008B4, 0x000211F7, 'UnderTableClosedStorage', .4,
     (-87839.7734375, 71775.984375, 7742.93701171875, 0., 0., 1.655800700187683),
     '3BC9D358176F66C20A9329C0535C257BD642196F5CB538A48A1D1DBCF0249AAE'),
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
    require((version, count, next_id) == (1., 192 if inverse else 190,
                                         0x8B5 if inverse else 0x8B1), 'Header contract differs')
    ids = {q[0] for q in PLANS}
    require(not {0x030008B1, 0x030008B2}.intersection(rows), 'Reserved bench/hat identity occupied')
    require(ids.issubset(rows) if inverse else not ids.intersection(rows), 'Workbay identity occupied or absent')
    require(max(f & 0xFFFFFF for f in rows if f >> 24 == 3) ==
            (0x8B4 if inverse else 0x8B0), 'Actual own allocation differs')
    template, target_path = rows[BENCH]
    require(template[:4] == b'REFR' and struct.unpack_from('<I', template, 8)[0] == 0,
            'Existing owned porch template differs')
    require(struct.unpack_from('<Ii', target_path[-1]) == (0xDDE6, 9) and
            any(struct.unpack_from('<Ii', q) == (0x3C, 1) for q in target_path), 'Porch ancestry differs')
    lamp = rows[LAMP][0]
    fields = parser.tags(lamp)
    lt = dict(fields)
    require(sha(lamp) == (AFTER_LAMP if inverse else BEFORE_LAMP), 'Original lantern record differs')
    require(lt[b'NAME'] == struct.pack('<I', 0x0001D2C7) and
            lt[b'XSCL'] == struct.pack('<f', 1.), 'Lantern base/scale differs')
    require(lt[b'DATA'] == struct.pack('<6f', *(AFTER_POSE if inverse else BEFORE_POSE)),
            'Lantern pose differs')
    changed_lamp = parser.rebuild(lamp, [(k, struct.pack('<6f', *(BEFORE_POSE if inverse else AFTER_POSE))
                                        if k == b'DATA' else value) for k, value in fields])
    require(sha(changed_lamp) == (BEFORE_LAMP if inverse else AFTER_LAMP), 'Lantern DATA-only delta differs')
    header = parser.rebuild(rows[0][0], [
        (k, struct.pack('<fII', version, 190 if inverse else 192,
                        0x8B1 if inverse else 0x8B5) if k == b'HEDR' else value)
        for k, value in parser.tags(rows[0][0])])
    records = {}
    for fid, base, role, scale, pose, pin in PLANS:
        if inverse:
            record = rows[fid][0]
            require(rows[fid][1] == target_path, 'Workbay reference path differs')
            require([k for k, v in parser.tags(record)] == [b'EDID', b'NAME', b'XSCL', b'DATA'],
                    'Canonical new reference tag order differs')
        else:
            h = bytearray(template[:24])
            struct.pack_into('<I', h, 12, fid)
            # XSCL precedes DATA, matching the accepted ordered source candidate.
            record = parser.rebuild(bytes(h), [
                (b'EDID', ('TLM_MercyPorch413_' + role).encode('ascii') + b'\0'),
                (b'NAME', struct.pack('<I', base)),
                (b'XSCL', struct.pack('<f', scale)),
                (b'DATA', struct.pack('<6f', *pose)),
            ])
        require(sha(record) == pin, 'Exact passive reference differs')
        records[fid] = record
    if inverse:
        result = parser.rewrite(data, {0: header, LAMP: changed_lamp,
                                      **{fid: b'' for fid in ids}})
    else:
        body = parser.rewrite(data, {0: header, LAMP: changed_lamp})
        matches = 0

        def insert(at, end, path):
            nonlocal matches
            chunks = []
            while at < end:
                kind, size = struct.unpack_from('<4sI', body, at)
                if kind == b'GRUP':
                    here = path + [body[at + 8:at + 24]]
                    child = insert(at + 24, at + size, here)
                    if here == target_path:
                        child += b''.join(records[fid] for fid in sorted(ids))
                        matches += 1
                    chunks.append(kind + struct.pack('<I', 24 + len(child)) + body[at + 8:at + 24] + child)
                    at += size
                else:
                    chunks.append(body[at:at + 24 + size])
                    at += 24 + size
            require(at == end, 'Group boundaries differ')
            return b''.join(chunks)
        result = insert(0, len(body), [])
        rr, gg = parser.scan(result)
        require(matches == 1 and set(rr) == set(rows) | ids, 'Output membership differs')
        require(all(rr[fid] == value for fid, value in rows.items() if fid not in (0, LAMP)),
                'Existing record/path changed')
        require(rr[LAMP][1] == rows[LAMP][1] and
                all(rr[fid] == (records[fid], target_path) for fid in ids), 'Reference path differs')
        require(len(groups) == len(gg) and all(a[8:] == b[8:] for a, b in zip(groups, gg)),
                'Group metadata differs')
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
        spec = importlib.util.spec_from_file_location('bounded_porch_parser', args.parser)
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
