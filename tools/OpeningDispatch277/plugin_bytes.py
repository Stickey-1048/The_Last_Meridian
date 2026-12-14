"""Project-owned bounded plugin byte helpers. No game data or third-party packages."""
import struct
import zlib

def require(condition, message='Invariant refused'):
    if not condition:
        raise ValueError(message)

def scan(data):
    rows, groups = ({}, [])

    def walk(a, end, parents):
        while a < end:
            require(a + 24 <= end, 'Truncated record')
            kind, n = struct.unpack_from('<4sI', data, a)
            if kind == b'GRUP':
                require(n >= 24 and a + n <= end, 'Invalid group')
                groups.append(data[a:a + 24])
                walk(a + 24, a + n, parents + [data[a + 8:a + 24]])
                a += n
            else:
                require(a + 24 + n <= end, 'Invalid record size')
                fid = struct.unpack_from('<I', data, a + 12)[0]
                require(fid not in rows, 'Duplicate record')
                rows[fid] = (data[a:a + 24 + n], parents)
                a += 24 + n
        require(a == end, 'Invariant refused')
    walk(0, len(data), [])
    return (rows, groups)

def tags(record):
    body = record[24:]
    if struct.unpack_from('<I', record, 8)[0] & 262144:
        body = zlib.decompress(body[4:])
    a, over, result = (0, None, [])
    while a < len(body):
        kind, n = struct.unpack_from('<4sH', body, a)
        a += 6
        if kind == b'XXXX':
            require(n == 4, 'Invariant refused')
            over = struct.unpack_from('<I', body, a)[0]
            a += 4
            continue
        if over is not None:
            n, over = (over, None)
        require(a + n <= len(body), 'Invalid subrecord')
        result.append((kind, body[a:a + n]))
        a += n
    require(a == len(body) and over is None, 'Invariant refused')
    return result

def sub(kind, value):
    head = b'XXXX' + struct.pack('<HI', 4, len(value)) + kind + b'\x00\x00' if len(value) > 65535 else kind + struct.pack('<H', len(value))
    return head + value

def rebuild(record, fields):
    body = b''.join((sub(k, v) for k, v in fields))
    if struct.unpack_from('<I', record, 8)[0] & 262144:
        body = struct.pack('<I', len(body)) + zlib.compress(body)
    return record[:4] + struct.pack('<I', len(body)) + record[8:24] + body

def rewrite(data, replacements):
    rows, _ = scan(data)
    require(set(replacements) <= set(rows), 'Invariant refused')

    def walk(a, end):
        out = []
        while a < end:
            kind, n = struct.unpack_from('<4sI', data, a)
            if kind == b'GRUP':
                body = walk(a + 24, a + n)
                out.append(b'GRUP' + struct.pack('<I', len(body) + 24) + data[a + 8:a + 24] + body)
                a += n
            else:
                fid = struct.unpack_from('<I', data, a + 12)[0]
                out.append(replacements.get(fid, data[a:a + 24 + n]))
                a += 24 + n
        require(a == end, 'Invariant refused')
        return b''.join(out)
    return walk(0, len(data))
