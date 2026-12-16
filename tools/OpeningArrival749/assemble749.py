"""Build an offline opening candidate from the exact 738 add-on. No profile access."""
import argparse
from pathlib import Path
import struct

from dispatch import CHILD, PARENT, digest, require, transform

BASE = "75002CD23F73D17B3ED87558175E3B9FC4101441EC14B3B392062854854B982D"
HEADING = "843896ECF76B326FA069C6732072374DCF50B23DF74CAA0278FAF2A7CC22EE52"
PORCH = "771C1AF93D72BB769E90312D1B535F920643E65C8F979205821F290E95B1110A"

# Coordinates in the add-on's world space. Euler angles in radians.
def update(buf, form, offset, size, flags, field, values, *, scale=None, disable=False):
    sig = b"ACHR" if form == 0x020008FE else b"REFR"
    require(struct.unpack_from("<4sIII", buf, offset) == (sig, size, flags, form),
            f"unexpected reference {form:08X}")
    end = offset + 24 + size
    require(offset + 30 <= field <= end - 24 and end <= len(buf), "bad placement bounds")
    require(buf[field-6:field] == b"DATA\x18\x00", "missing transform")
    for component, number in values.items():
        require(0 <= component < 6, "invalid placement axis")
        struct.pack_into("<f", buf, field + component * 4, number)
    if disable:
        require(flags == 0 and form == 0x03000890, "only the bench may be disabled")
        struct.pack_into("<I", buf, offset + 8, 0x800)
    if scale is not None:
        old = b"XSCL\x04\x00" + struct.pack("<f", 0.35)
        require(buf.count(old, offset + 24, end) == 1, "unexpected sign scale")
        struct.pack_into("<f", buf, buf.index(old, offset + 24, end) + 6, scale)


def place(data):
    require(digest(data) == BASE, "expected an unmodified build 738 add-on")
    buf = bytearray(data)
    # Face 322 degrees so the case and the entire sheriff arrow fit together.
    update(buf, 0x02000804, 653391, 61, 0, 653452, {5: -0.6632251143455505})
    require(digest(buf) == HEADING, "heading differs from the tested placement")

    # Keep the dresser and supply control. Clear the stair landing and remount the sign.
    dresser = (-88074.1640625, 71581.125, 7704.00732421875, -0.085, -0.009, 4.797393321990967)
    clipboard = (-87842.578125, 71743.046875, 7785.00927734375, 0, 0, 1.655800700187683)
    bottle = (-87832.46875, 71779.3203125, 7785.00927734375, 0, 0, 1.655800700187683)
    update(buf, 0x000482AD, 670143, 40, 0, 670183, dict(enumerate(dresser)))
    update(buf, 0x0200096E, 651738, 72, 0xC00, 651810, dict(enumerate(clipboard)))
    update(buf, 0x03000890, 668465, 74, 0, 668539, {}, disable=True)
    update(buf, 0x03000893, 668779, 83, 0, 668852, dict(enumerate(bottle)))
    update(buf, 0x03000897, 669514, 89, 0, 669593,
           {0: -87979.625, 1: 71745.6875, 2: 7870.88720703125}, scale=0.24)
    require(digest(buf) == PORCH, "porch differs from the tested placement")

    # Gantt and his prologue destination must move as a pair.
    xy = {0: -89512, 1: 71412}
    update(buf, 0x020008FE, 647635, 64, 0xC00, 647699, xy)
    update(buf, 0x02000B57, 650844, 78, 0x400, 650922, xy)
    require(digest(buf) == PARENT, "wreck differs from the tested placement")
    return bytes(buf)


def build(data):
    return transform(place(data))


def stage(source, destination):
    require(destination.suffix.lower() == ".candidate", "use a .candidate output in a scratch folder")
    result = build(source.read_bytes())
    with destination.open("xb") as out:
        out.write(result)
    require(digest(destination.read_bytes()) == CHILD, "candidate readback failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    stage(args.source, args.destination)
    print(CHILD)
