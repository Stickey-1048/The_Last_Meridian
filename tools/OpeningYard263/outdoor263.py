"""Exact addon-only sign263 recipe. No installation, assets, SDK or PEX build."""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import sys
sys.dont_write_bytecode = True
import plugin_bytes as pb
SCENE_SHA = 'B92F676D50F37C31C4BC0DC9C738C26EBB53893A5D48F290BC6EB7E9FA925A27'
digest = lambda b: hashlib.sha256(b).hexdigest().upper()

def require(condition, message='Invariant refused'):
    if not condition:
        raise ValueError(message)

def native_cell(path):
    found, location = (None, None)
    with path.open('rb') as f:

        def walk(end, parents):
            nonlocal found, location
            while f.tell() < end:
                at = f.tell()
                h = f.read(24)
                require(len(h) == 24, 'Truncated licensed input')
                kind, n, flags, fid = struct.unpack_from('<4sIII', h)
                if kind == b'GRUP':
                    require(n >= 24 and at + n <= end, 'Invalid licensed group')
                    walk(at + n, parents + [h[8:24]])
                else:
                    require(at + 24 + n <= end, 'Invalid licensed record')
                    if fid == 56758:
                        require(found is None, 'Duplicate target CELL')
                        found = h + f.read(n)
                        location = parents
                    else:
                        f.seek(n, 1)
        walk(path.stat().st_size, [])
    require(found is not None, 'Licensed Fallout4.esm target CELL missing')
    return (found, location)

def pair_from_inputs(parent, mr, wr, meta):
    old, _ = pb.scan(parent)
    base = mr[16779620][0]
    renamed = pb.rebuild(base, [(k, b'Road to Iron Junction\x00' if k == b'FULL' else b) for k, b in pb.tags(base)])
    refs = []
    for fid, key in [(33556798, 'MercyTravelPose'), (33556799, 'MercyReturnPose')]:
        orig = wr[fid][0]
        refs.append(pb.rebuild(orig, [(k, struct.pack('<6f', *meta[key]) if k == b'DATA' else b) for k, b in pb.tags(orig)]))
    hp = pb.tags(old[0][0])
    version, count, nxt = struct.unpack('<fII', dict(hp)[b'HEDR'])
    head = pb.rebuild(old[0][0], [(k, struct.pack('<fII', version, count + 3, nxt) if k == b'HEDR' else b) for k, b in hp])
    d = pb.rewrite(parent, {0: head})
    hits = []

    def walk(a, end):
        result = []
        while a < end:
            kind, n = struct.unpack_from('<4sI', d, a)
            if kind == b'GRUP':
                b = walk(a + 24, a + n)
                if d[a + 8:a + 16] == struct.pack('<Ii', 56806, 9):
                    b += b''.join(refs)
                    hits.append(a)
                result.append(b'GRUP' + struct.pack('<I', 24 + len(b)) + d[a + 8:a + 24] + b)
                a += n
            else:
                result.append(d[a:a + 24 + n])
                a += 24 + n
        return b''.join(result)
    body = walk(0, len(d))
    require(len(hits) == 1, 'Invariant refused')
    first = 24 + struct.unpack_from('<I', body, 4)[0]
    group = b'GRUP' + struct.pack('<I', 24 + len(renamed)) + b'ACTI' + struct.pack('<i', 0) + b'\x00' * 8 + renamed
    result = body[:first] + group + body[first:]
    require(digest(result) == meta['pins']['pair'], 'Paired source derivation differs')
    return result

def forward(parent, master, world, esm, meta):
    for key, data in [('parent', parent), ('master', master), ('world', world)]:
        require(digest(data) == meta['pins'][key], 'Wrong ' + key + ' input')
    old, oldgroups = pb.scan(parent)
    mr, _ = pb.scan(master)
    wr, _ = pb.scan(world)
    pair = pair_from_inputs(parent, mr, wr, meta)
    pr, pg = pb.scan(pair)
    plan = meta
    new = {}
    newByTop = {}

    def add(rec):
        fid = struct.unpack_from('<I', rec, 12)[0]
        require(fid not in new and fid not in pr, 'Invariant refused')
        new[fid] = rec
        newByTop.setdefault(rec[:4], []).append(rec)

    def idrec(rec, fid):
        return rec[:12] + struct.pack('<I', fid) + rec[16:]

    def s16(x):
        b = x.encode()
        return struct.pack('<H', len(b)) + b
    quest = wr[33556797][0]
    qt = dict(pb.tags(quest))
    v = qt[b'VMAD']
    require(struct.unpack_from('<HHH', v) == (6, 2, 1), 'Invariant refused')
    p = 6

    def string():
        nonlocal p
        n = struct.unpack_from('<H', v, p)[0]
        p += 2
        b = v[p:p + n]
        p += n
        return b
    require(string() == b'TLM:NightMailWalk', 'Invariant refused')
    p += 1
    countAt = p
    count = struct.unpack_from('<H', v, p)[0]
    p += 2
    names = []

    def skip(typ):
        nonlocal p
        if typ == 1:
            p += 8
        elif typ == 2:
            string()
        elif typ in [3, 4]:
            p += 4
        elif typ == 5:
            p += 1
        elif typ in [11, 12, 13, 14, 15]:
            n = struct.unpack_from('<I', v, p)[0]
            p += 4
            if typ == 12:
                for _ in range(n):
                    string()
            else:
                p += n * {11: 8, 13: 4, 14: 4, 15: 1}[typ]
        else:
            raise AssertionError(('Unknown original VMAD type', typ))
    for _ in range(count):
        names.append(string().decode())
        typ, status = struct.unpack_from('<BB', v, p)
        p += 2
        skip(typ)
    end = p
    extra = s16('InitialYardOnly') + bytes([5, 1, 1])
    extra += s16('InitialYardOn') + bytes([11, 1]) + struct.pack('<I', 5) + b''.join((struct.pack('<HHI', 0, a, 33556797) for a in range(2, 7)))
    for name, fid in [('InitialYardBoundary', 50333856), ('InitialYardGreeting', 50333857), ('InitialYardTravel', 50333872)]:
        extra += s16(name) + bytes([1, 1]) + struct.pack('<HHI', 0, 65535, fid)
    require(not set(names) & {'InitialYardOnly', 'InitialYardOn', 'InitialYardBoundary', 'InitialYardGreeting', 'InitialYardTravel'}, 'Invariant refused')
    nv = v[:countAt] + struct.pack('<H', count + 5) + v[countAt + 2:end] + extra + v[end:]
    require(nv[:countAt] + struct.pack('<H', count) + nv[countAt + 2:end] + nv[end + len(extra):] == v, 'Invariant refused')
    add(pb.rebuild(quest, [(k, nv if k == b'VMAD' else b) for k, b in pb.tags(quest)]))
    for row in meta['messages']:
        rec = bytes.fromhex(row['ownedRecordHex'])
        require(digest(rec) == row['sha256'] and struct.unpack_from('<I', rec, 12)[0] == int(row['formID'], 16), 'Invariant refused')
        add(rec)
    fd = meta['footer']
    fr = mr[16779425][0]
    require(digest(fr) == fd['recordSHA256'], 'Invariant refused')
    ft = dict(pb.tags(fr))
    require(ft[b'DESC'] == fd['oldDESC'].encode() + b'\x00' and [b.rstrip(b'\x00').decode() for k, b in pb.tags(fr) if k == b'ITXT'] == fd['buttons'], 'Invariant refused')
    add(pb.rebuild(fr, [(k, fd['newDESC'].encode() + b'\x00' if k == b'DESC' else b) for k, b in pb.tags(fr)]))
    uses = [f for f, (rec, path) in mr.items() if rec[:4] == b'REFR' and dict(pb.tags(rec)).get(b'NAME') == struct.pack('<I', 16779622)]
    require(uses == [16779789], 'Invariant refused')
    label = mr[16779622][0]
    if dict(pb.tags(label))[b'FULL'] != b'Iron Junction\x00':
        add(pb.rebuild(label, [(k, b'Iron Junction\x00' if k == b'FULL' else b) for k, b in pb.tags(label)]))
    sb = pr[50333846][0]
    add(idrec(pb.rebuild(sb, [(k, b'TLM_InitialYard_IronJunctionPlacard249\x00' if k == b'EDID' else b'TLM\\Signs\\IronJunction249.nif\x00' if k == b'MODL' else b) for k, b in pb.tags(sb)]), 50333858))
    tb = pr[50333851][0]
    add(idrec(pb.rebuild(tb, [(k, b'TLM_InitialYard_PassiveRestChair249\x00' if k == b'EDID' else struct.pack('<6h', -17, -23, 0, 18, 23, 67) if k == b'OBND' else b'SetDressing\\HighTech\\HightechOfficeChair.nif\x00' if k == b'MODL' else b) for k, b in pb.tags(tb)]), 50333863))
    placed = []
    persistent = []
    template = pr[50333776][0]
    for q in plan['newPlacements']:
        parts = [(b'EDID', ('TLM_InitialYard249_' + q['role']).encode() + b'\x00'), (b'NAME', struct.pack('<I', int(q['base'], 16))), (b'DATA', struct.pack('<6f', *q['pose']))]
        if q['scale'] != 1:
            parts.append((b'XSCL', struct.pack('<f', q['scale'])))
        rec = idrec(pb.rebuild(template, parts), int(q['id'], 16))
        placed.append(rec)
    for q in plan['fiveOriginalRoleOverrides']:
        fid = int(q['id'], 16)
        orig = mr[fid][0]
        persistent.append(pb.rebuild(orig, [(k, struct.pack('<6f', *q['pose']) if k == b'DATA' else b) for k, b in pb.tags(orig)]))
    for rec in placed + persistent:
        fid = struct.unpack_from('<I', rec, 12)[0]
        require(fid not in new and fid not in pr, 'Invariant refused')
        new[fid] = rec
    cell, cellParents = native_cell(esm)
    require(digest(cell) == meta['pins']['nativeCELL'], 'Licensed CELL pin differs')
    require(cell and cell[:4] == b'CELL' and (cellParents[-1][:8] == struct.pack('<Ii', 4294901762, 5)), 'Invariant refused')
    require(not any((g[8:16] == cellParents[-1][:8] for g in oldgroups)), 'Invariant refused')
    new[56758] = cell

    def group(label, kind, body, tail=b'\x00' * 8):
        return b'GRUP' + struct.pack('<I', len(body) + 24) + struct.pack('<Ii', label, kind) + tail + body
    subBody = cell + group(56758, 6, group(56758, 9, b''.join(placed)))
    subblock = b'GRUP' + struct.pack('<I', 24 + len(subBody)) + cellParents[-1] + subBody
    introduced = set(new) | {f for f in pr if f not in old}
    version, count, nxt = struct.unpack('<fII', dict(pb.tags(old[0][0]))[b'HEDR'])
    require(count == 152 and nxt == 2208, 'Invariant refused')
    header = pb.rebuild(old[0][0], [(k, struct.pack('<fII', version, count + len(introduced), 2225) if k == b'HEDR' else b) for k, b in pb.tags(old[0][0])])
    base = pb.rewrite(pair, {0: header})
    topDone = set()
    subHits = []
    persistentHits = []

    def walk(d, a, z):
        out = []
        while a < z:
            k, n = struct.unpack_from('<4sI', d, a)
            if k == b'GRUP':
                b = walk(d, a + 24, a + n)
                label, kind = struct.unpack_from('<Ii', d, a + 8)
                if kind == 0 and d[a + 8:a + 12] in newByTop:
                    typ = d[a + 8:a + 12]
                    b += b''.join(newByTop[typ])
                    topDone.add(typ)
                if d[a + 8:a + 16] == cellParents[-2][:8]:
                    b += subblock
                    subHits.append(a)
                if d[a + 8:a + 16] == struct.pack('<Ii', 101026, 8):
                    b += b''.join(persistent)
                    persistentHits.append(a)
                out.append(b'GRUP' + struct.pack('<I', 24 + len(b)) + d[a + 8:a + 24] + b)
                a += n
            else:
                out.append(d[a:a + 24 + n])
                a += 24 + n
        return b''.join(out)
    out = walk(base, 0, len(base))
    require(subHits and len(subHits) == 1 and (len(persistentHits) == 1) and (topDone == set(newByTop)), 'Invariant refused')
    now, ng = pb.scan(out)
    require(set(now) == set(old) | introduced, 'Invariant refused')
    require(all((now[f] == row for f, row in old.items() if f != 0)), 'Invariant refused')
    require(now[56758][0] == cell, 'Invariant refused')
    require(all((now[f][0] == rec for f, rec in new.items())), 'Invariant refused')
    oldLabels = {g[8:24] for g in oldgroups}

    def inverse(d, a, z):
        out = []
        while a < z:
            k, n = struct.unpack_from('<4sI', d, a)
            if k == b'GRUP':
                body = inverse(d, a + 24, a + n)
                if body or d[a + 8:a + 24] in oldLabels:
                    out.append(b'GRUP' + struct.pack('<I', 24 + len(body)) + d[a + 8:a + 24] + body)
                a += n
            else:
                fid = struct.unpack_from('<I', d, a + 12)[0]
                if fid not in introduced:
                    out.append(old[0][0] if fid == 0 else d[a:a + 24 + n])
                a += n + 24
        return b''.join(out)
    require(inverse(out, 0, len(out)) == parent, 'Invariant refused')
    require(digest(out) == meta['pins']['candidate'], 'Exact candidate output differs')
    return out

def inverse(candidate, original, meta):
    require(digest(candidate) == meta['pins']['candidate'], 'Wrong candidate input')
    require(digest(original) == meta['pins']['parent'], 'Wrong original input')
    old, groups = pb.scan(original)
    now, _ = pb.scan(candidate)
    introduced = set(now) - set(old)
    require(len(introduced) == 25, 'Invariant refused')
    oldLabels = {g[8:24] for g in groups}

    def walk(a, end):
        result = []
        while a < end:
            kind, n = struct.unpack_from('<4sI', candidate, a)
            if kind == b'GRUP':
                b = walk(a + 24, a + n)
                if b or candidate[a + 8:a + 24] in oldLabels:
                    result.append(b'GRUP' + struct.pack('<I', 24 + len(b)) + candidate[a + 8:a + 24] + b)
                a += n
            else:
                fid = struct.unpack_from('<I', candidate, a + 12)[0]
                if fid not in introduced:
                    result.append(old[0][0] if fid == 0 else candidate[a:a + 24 + n])
                a += 24 + n
        return b''.join(result)
    result = walk(0, len(candidate))
    require(result == original, 'Whole inverse differs')
    return result

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=['forward', 'inverse'])
    ap.add_argument('--input', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--master', type=Path)
    ap.add_argument('--world', type=Path)
    ap.add_argument('--fallout4', type=Path)
    ap.add_argument('--original', type=Path)
    a = ap.parse_args()
    try:
        require(not a.output.exists() and (not a.output.is_symlink()), 'Output already exists')
        mp = Path(__file__).with_name('scene263.json')
        mb = mp.read_bytes()
        require(digest(mb) == SCENE_SHA, 'Recipe metadata differs')
        meta = json.loads(mb.decode('utf-8'))
        require(meta['schema'] == 1, 'Invariant refused')
        if a.mode == 'forward':
            require(a.master and a.world and a.fallout4, 'Forward needs --master --world --fallout4')
            require(not a.output.resolve().is_relative_to(a.fallout4.parent.resolve()), 'Forward output inside licensed game Data refused')
            result = forward(a.input.read_bytes(), a.master.read_bytes(), a.world.read_bytes(), a.fallout4, meta)
        else:
            require(a.original, 'Inverse needs --original')
            result = inverse(a.input.read_bytes(), a.original.read_bytes(), meta)
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with a.output.open('xb') as f:
            f.write(result)
        print(digest(result))
    except (AssertionError, ValueError, OSError, struct.error, KeyError) as e:
        ap.error(str(e))
if __name__ == '__main__':
    main()
