"""Stage or reverse the two exterior dispatch hints in a NEW, offline file.

The private parent is fingerprinted. Nothing here chooses a profile or installs.
"""
import argparse
import hashlib
from pathlib import Path
import struct

PARENT = "679CB9656AC716E84C240DEEFA31BDB867411096CC506CE115E34F1F122EE803"
CHILD = "7BA1D636140408F9044B449D8622B2824C215B217E600BF826F5E4AC5AB65037"
OBJECTIVE = (
    "At the wreck, find the Sealed Rail Dispatch beside Marshal Gantt.",
    "Take the Sealed Rail Dispatch on the barrel beside Marshal Gantt.",
)
BANNER = (
    "Search beside Marshal Gantt at the wreck. Take his sealed dispatch case to Sheriff Pritchard's cabin in Mercy Crossing. The maintenance ledger is separate evidence.",
    "Take the orange case on the barrel. The ledger is a separate clue.",
)

def digest(data):
    return hashlib.sha256(data).hexdigest().upper()

def require(value, message):
    if not value:
        raise ValueError(message)

def field(tag, data):
    return tag + struct.pack("<H", len(data)) + data

def z(text):
    return text.encode("ascii") + b"\0"

def assemble(data, reverse):
    # Both fields are in top-level, uncompressed records in this exact parent.
    # The 65-byte objective is fixed-width. Only the MESG at the end shrinks.
    src, dst = (1, 0) if reverse else (0, 1)
    result = bytearray(data)
    def locate(group, record, tag, form_id, editor_id, before, after, size):
        gtag, length, label, kind = struct.unpack_from("<4sI4sI", data, group)
        require((gtag, label, kind) == (b"GRUP", tag, 0), "wrong group")
        sig, n, flags, key = struct.unpack_from("<4sIII", data, record)
        require((sig, key, flags, n) == (tag, form_id, 0, size), "unexpected record")
        start = record + 24
        end = start + n
        require(group + 24 <= record and end <= group + length <= len(data), "bad bounds")
        require(data.startswith(field(b"EDID", z(editor_id)), start), "wrong editor ID")
        require(data.count(before, start, end) == 1, "missing or duplicate target")
        pos = data.index(before, start, end)
        delta = len(after) - len(before)
        if delta:
            struct.pack_into("<I", result, group + 4, length + delta)
            struct.pack_into("<I", result, record + 4, n + delta)
        result[pos:pos + len(before)] = after
    def obj(index):
        return (field(b"QOBJ", struct.pack("<H", 10)) + field(b"FNAM", bytes(4))
                + field(b"NNAM", z(OBJECTIVE[index])) + field(b"QSTA", struct.pack("<III", 2, 0, 0)))
    require(len(obj(src)) == len(obj(dst)), "objective must be fixed-width")
    locate(675605, 697101, b"QUST", 0x0100081A, "TLM_MQ01", obj(src), obj(dst), 4020)
    require(data.count(b"SayBegin\x01\x01\0\0\xff\xff\x1b\x09\0\x02") == 1, "wrong message binding")
    def msg(index):
        return (field(b"DESC", z(BANNER[index])) + field(b"INAM", bytes(4))
                + field(b"DNAM", bytes(4)) + field(b"TNAM", struct.pack("<I", 8)))
    locate(704656, 704680, b"MESG", 0x0200091B, "TLM_WS_Opening",
           msg(src), msg(dst), 222 + len(BANNER[src]) - len(BANNER[0]))
    return bytes(result)

def transform(data, reverse=False):
    before, after = (CHILD, PARENT) if reverse else (PARENT, CHILD)
    require(digest(data) == before, "wrong input or already applied")
    result = assemble(data, reverse)
    require(digest(result) == after, "unexpected output")
    require(assemble(result, not reverse) == data, "round trip mismatch")
    return result

def stage(source, destination, reverse=False):
    payload = transform(source.read_bytes(), reverse)
    with destination.open("xb") as out:
        out.write(payload)
    require(destination.read_bytes() == payload, "readback failed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("forward", "inverse"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    stage(args.source, args.destination, args.action == "inverse")
