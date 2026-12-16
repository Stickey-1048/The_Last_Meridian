"""Build and check the two private 696 plugin copies. Never deploy or edit inputs."""

import argparse
import hashlib
from pathlib import Path
import struct

BASE = "TheLastMeridian.esp"
WORLD = "TLMWorldSlice.esp"
ADDON = "TLMCommonwealthOpening141.esp"
WALK = "Scripts/TLM/Act1Walk.pex"
BASE_SHA = "c715b7c1bd70562a31065e915708cc6b067fc90d7d803806ff4ae3ae4da008f2"
BEFORE = (
    "e2d994de1facdab92a1a64ba89296ec24831e19c1fa78be4d2f7b57f2d357423",
    "e8a4951fe70ef1a6aedfa278fcd9cf9789251455b52b3e8f607b218a33883bab",
)
AFTER = (
    "da24eabb3bd8cbbf5084b7eacaad8db14e6dadc1a17e47ae43e7a4e4f27a6d37",
    "6c86ac843b9ba189eca5a386e4f631af6735bc9f61d04f1ac700dc1c0ef4f4e5",
)
WALK_SHA = "373811fafdf81d8a653d15be688722ca1682f66718749e637f37018019e2a38f"
ROOT_OFFSET = 481702
GROUP = 704656
INSERT = 708824
LEGACY = 706823
OLD = b"What kind of share?"
NEW = b"What if I help you?"
LEGACY_HEADER = bytes.fromhex("4d455347db000000000000004a0800010000000083000000")
EDID = b"TLM_MSG_A1_DunmoreOffer693\0"
LEAVE = b"[Leave] No deal. I'm leaving.\0"
ACCEPT = b"[Help rob the wagon] Take the share.\0"


def require(value, message):
    if not value:
        raise ValueError(message)


def check_hash(data, expected, name):
    require(hashlib.sha256(data).hexdigest() == expected, "Wrong version of " + name)


def tag(name, value):
    return name + struct.pack("<H", len(value)) + value


def offer(addon):
    """Read the exact legacy box, keep its caption and metadata, reverse its buttons."""
    header = addon[LEGACY:LEGACY + 24]
    require(header == LEGACY_HEADER, "Legacy 084A header changed")
    old = tag(b"EDID", b"TLM_MSG_A1_DunmoreShare\0")
    body = addon[LEGACY + 24:LEGACY + 24 + 219]
    labels = tag(b"ITXT", ACCEPT) + tag(b"ITXT", LEAVE)
    require(body.startswith(old) and body.endswith(labels), "Unexpected original offer")
    metadata = body[len(old):-len(labels)]
    require(metadata.count(b"ITXT") == 0 and b"CTDA" not in metadata, "Conditional offer")
    body = tag(b"EDID", EDID) + metadata + tag(b"ITXT", LEAVE) + tag(b"ITXT", ACCEPT)
    result = bytearray(header + body)
    struct.pack_into("<I", result, 4, len(body))
    struct.pack_into("<I", result, 12, 0x030008DD)
    require(len(result) == 246, "Unexpected offer size")
    return bytes(result)


def render(world, addon, reverse=False):
    """Transform only the two immutable inputs, refusing mismatched or partial pairs."""
    src, dst = (AFTER, BEFORE) if reverse else (BEFORE, AFTER)
    check_hash(world, src[0], WORLD)
    check_hash(addon, src[1], ADDON)
    old, new = (NEW, OLD) if reverse else (OLD, NEW)
    require(world[ROOT_OFFSET - 6:ROOT_OFFSET + 20] == tag(b"ITXT", old + b"\0"),
            "Hold-up button 2 changed")
    world = world[:ROOT_OFFSET] + new + world[ROOT_OFFSET + len(old):]
    extra = offer(addon)
    require(addon[GROUP:GROUP + 4] == b"GRUP" and addon[GROUP + 8:GROUP + 12] == b"MESG",
            "Missing MESG group")
    require(addon.count(EDID) == int(reverse), "Editor ID count changed")
    if reverse:
        require(addon[INSERT:INSERT + len(extra)] == extra, "Wrong winning offer")
        result = bytearray(addon[:INSERT] + addon[INSERT + len(extra):])
    else:
        result = bytearray(addon[:INSERT] + extra + addon[INSERT:])
    added = int(not reverse)
    struct.pack_into("<II", result, 34, 238 + added, 0x8DD + added)
    struct.pack_into("<I", result, GROUP + 4, INSERT - GROUP + added * len(extra))
    check_hash(world, dst[0], WORLD)
    check_hash(result, dst[1], ADDON)
    return world, bytes(result)


def verify_package(directory):
    """Check the exact known private package. A load order with later overrides is out of scope."""
    check_hash((directory / BASE).read_bytes(), BASE_SHA, BASE)
    check_hash((directory / WALK).read_bytes(), WALK_SHA, WALK)
    world, addon = ((directory / name).read_bytes() for name in (WORLD, ADDON))
    original = render(world, addon, True)
    require(render(*original) == (world, addon), "Pair did not round trip")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Offline copies only")
    parser.add_argument("--out", type=Path, help="New scratch directory for two plugin previews")
    parser.add_argument("--reverse", action="store_true", help="Reconstruct both 686 inputs")
    args = parser.parse_args()
    try:
        if args.out is None:
            if args.reverse:
                parser.error("--reverse requires a new --out directory")
            verify_package(args.directory)
            print("Exact 696 package verified. Check load order and override conflicts separately.")
            return
        pair = render(*((args.directory / k).read_bytes() for k in (WORLD, ADDON)),
                      reverse=args.reverse)
        args.out.mkdir(exist_ok=False)
        for name, data in zip((WORLD, ADDON), pair):
            with (args.out / name).open("xb") as stream:
                stream.write(data)
            require((args.out / name).read_bytes() == data, "Output did not verify")
        print("Two offline previews only. These require the corresponding compiled script.")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
