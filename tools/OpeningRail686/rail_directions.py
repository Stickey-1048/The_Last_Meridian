"""Reproduce the sheriff's rail directions on a copy of private build 678."""
import argparse
import hashlib
from pathlib import Path


PARENT = "8aa27b557b88cdb925cee161cb52f3e52a18ab9e3824a69f7ec7efeeadae43ce"
RESULT = "e8a4951fe70ef1a6aedfa278fcd9cf9789251455b52b3e8f607b218a33883bab"
ORIGINAL = b"[Travel; use crate clipboard by the weapons bench.]"
REVISED = b'[Crate by workbench.\nPick "Road to Iron Junction".]'
OFFSET = 706715  # MESG 010008A1, TLM_MSG_MB_Rail, last 51 bytes before DESC terminator


def render(source: bytes, reverse: bool = False) -> bytes:
    old, new, expected, target = ORIGINAL, REVISED, PARENT, RESULT
    if reverse:
        old, new, expected, target = new, old, target, expected
    if hashlib.sha256(source).hexdigest() != expected:
        raise ValueError("Expected the exact frozen input. No other version is supported.")
    if (len(old) != 51 or len(new) != 51 or source.count(old) != 1
            or source[OFFSET - 2:OFFSET + 52] != b"\n\n" + old + b"\0"):
        raise ValueError("Unexpected rail caption boundary.")
    output = source[:OFFSET] + new + source[OFFSET + 51:]
    if hashlib.sha256(output).hexdigest() != target:
        raise ValueError("Output differs from the frozen build.")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local copy of the opening addon")
    parser.add_argument("output", type=Path, help="New file in a scratch directory")
    parser.add_argument("--reverse", action="store_true", help="Reconstruct 678 from 686")
    args = parser.parse_args()
    try:
        output = render(args.input.read_bytes(), args.reverse)
        with args.output.open("xb") as f:
            f.write(output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(hashlib.sha256(output).hexdigest())


if __name__ == "__main__":
    main()
