"""Exact-input owned journal override. Standard library; no install or game assets."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import struct
import sys

sys.dont_write_bytecode = True
PARENT = 'A60A66C6833F33256C0A446CC3A6B91DA29404D5B9C99A336877B79F13549A31'
MAIN = 'C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2'
WORLD = 'A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD'
TARGET = '09C1DA11679D2589AE905E507788A47CF3088C312EA01C569053D15CCB3F79F8'
PARSERS = ('7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094', '85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C')
WINNER = '480829E58CCD5B102E5E97FA155056D6D3F59A7329F8E75687AC0512205F3C50'
FID = 0x0100081A
OLD = "The train is a ruin and you're alive. Whoever carried the line's mail didn't make it."
NEW = "The wreck has stopped Gantt's journey, but his sealed dispatch still belongs with Sheriff Pritchard. Find the case beside Gantt and take it to Pritchard's cabin in Mercy Crossing. The maintenance ledger is separate, optional evidence."


def sha(data):
    return hashlib.sha256(data).hexdigest().upper()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def masters(rows, parser):
    return [v.rstrip(b'\0').decode('ascii') for k, v in parser.tags(rows[0][0]) if k == b'MAST']


def transform(data, main, world, parser, inverse=False):
    rows, _ = parser.scan(data)
    if not inverse:
        require(FID not in rows, 'Occupied MQ01 override')
    require(sha(data) == (TARGET if inverse else PARENT), 'Wrong input hash')
    require(masters(rows, parser) == ['Fallout4.esm', 'TheLastMeridian.esp', 'TLMWorldSlice.esp'], 'Addon master prefix differs')
    head = rows[0][0]
    version, count, next_id = struct.unpack('<fII', dict(parser.tags(head))[b'HEDR'])
    require((version, count, next_id) == (1, 179 if inverse else 178, 0x8B1), 'Header contract differs')
    header = parser.rebuild(head, [(k, struct.pack('<fII', version, count - 1 if inverse else count + 1, next_id) if k == b'HEDR' else v) for k, v in parser.tags(head)])
    if not inverse:
        require(main is not None and sha(main) == MAIN, 'Wrong project main')
        require(world is not None and sha(world) == WORLD, 'Wrong project world')
        mr, _ = parser.scan(main)
        wr, _ = parser.scan(world)
        require(masters(mr, parser) == ['Fallout4.esm'], 'Main master prefix differs')
        require(masters(wr, parser) == ['Fallout4.esm', 'TheLastMeridian.esp'], 'World master prefix differs')
        require(FID in mr and FID not in wr, 'Current quest winner differs')
        base = mr[FID][0]
        require(base[:4] == b'QUST' and sha(base) == WINNER, 'Winning MQ01 record differs')
        tags = parser.tags(base)
        updated, hits, stage = [], [], None
        for index, (key, value) in enumerate(tags):
            if key == b'INDX':
                require(len(value) >= 2, 'Truncated stage')
                stage = struct.unpack('<H', value[:2])[0]
            if key == b'CNAM' and stage == 10:
                require(value == OLD.encode('ascii') + b'\0', 'Stage10 donor differs')
                hits.append(index)
                value = NEW.encode('ascii') + b'\0'
            updated.append((key, value))
        require(hits == [7] and len(NEW) == 234 and NEW.isascii(), 'Single journal field required')
        quest = parser.rebuild(base, updated)
        body = parser.rewrite(data, {0: header})
        chunks, at, found = [], 0, False
        while at < len(body):
            kind, size = struct.unpack_from('<4sI', body, at)
            length = size if kind == b'GRUP' else size + 24
            chunk = body[at:at + length]
            if kind == b'GRUP' and chunk[8:12] == b'QUST' and struct.unpack_from('<i', chunk, 12)[0] == 0:
                require(not found, 'Duplicate QUST group')
                chunk = chunk[:4] + struct.pack('<I', size + len(quest)) + chunk[8:] + quest
                found = True
            chunks.append(chunk)
            at += length
        require(found and at == len(body), 'Expected existing QUST group')
        result = b''.join(chunks)
        rr, _ = parser.scan(result)
        require(set(rr) == set(rows) | {FID} and all(rr[f] == record for f, record in rows.items() if f != 0), 'Old records or paths changed')
        require(parser.tags(rr[FID][0]) == updated, 'Journal record differs')
    else:
        require(FID in rows and rows[FID][0][:4] == b'QUST', 'Missing journal override')

        def walk(at, end):
            chunks = []
            while at < end:
                kind, size = struct.unpack_from('<4sI', data, at)
                if kind == b'GRUP':
                    content = walk(at + 24, at + size)
                    chunks.append(kind + struct.pack('<I', 24 + len(content)) + data[at + 8:at + 24] + content)
                    at += size
                else:
                    fid = struct.unpack_from('<I', data, at + 12)[0]
                    if fid != FID:
                        chunks.append(header if fid == 0 else data[at:at + 24 + size])
                    at += 24 + size
            require(at == end, 'Inverse record bounds differ')
            return b''.join(chunks)

        result = walk(0, len(data))
    require(sha(result) == (PARENT if inverse else TARGET), 'Exact output hash differs')
    return result


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['forward', 'inverse'])
    for name in ['input', 'parser', 'output']:
        cli.add_argument('--' + name, type=Path, required=True)
    for name in ['main', 'world']:
        cli.add_argument('--' + name, type=Path)
    args = cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), 'Occupied output')
        require(all(args.output.resolve() != p.resolve() for p in [args.input, args.parser, args.main, args.world] if p is not None), 'Input overwrite')
        require(sha(args.parser.read_bytes()) in PARSERS, 'Wrong public parser')
        spec = importlib.util.spec_from_file_location('bounded_journal_parser', args.parser)
        parser = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parser)
        original = args.input.read_bytes()
        result = transform(original, args.main.read_bytes() if args.main else None, args.world.read_bytes() if args.world else None, parser, args.mode == 'inverse')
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
