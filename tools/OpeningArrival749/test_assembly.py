"""Standard-library checks using synthetic references only."""
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from assemble749 import build, stage, update
from dispatch import transform


def sample(key=0x03000890):
    body = b"XSCL\x04\0" + struct.pack("<f", 0.35) + b"DATA\x18\0" + bytes(24)
    return bytearray(struct.pack("<4sIII8x", b"REFR", len(body), 0, key) + body)


class Opening749(unittest.TestCase):
    def test_bench_changes_only_one_bit(self):
        data = sample()
        old = data[:]
        update(data, 0x03000890, 0, 40, 0, 40, {}, disable=True)
        old[9] = 8
        self.assertEqual(data, old)

    def test_keep_sign_orientation(self):
        data = sample(0x03000897)
        data[-12:] = struct.pack("<3f", 1, 2, 3)
        update(data, 0x03000897, 0, 40, 0, 40, {1: 5}, scale=0.24)
        self.assertEqual(struct.unpack_from("<6f", data, 40), (0, 5, 0, 1, 2, 3))
        self.assertAlmostEqual(struct.unpack_from("<f", data, 30)[0], 0.24)

    def test_reject_changed_header_or_transform(self):
        for i in (0, 4, 8, 12, 34, 38):
            data = sample()
            data[i] ^= 1
            with self.subTest(i=i), self.assertRaises(ValueError):
                update(data, 0x03000890, 0, 40, 0, 40, {}, disable=True)

    def test_refuse_wrong_subject(self):
        with self.assertRaises(ValueError):
            update(sample(5), 5, 0, 40, 0, 40, {}, disable=True)

    def test_refuse_unrecognized_addon(self):
        for fn in (build, transform):
            with self.assertRaises(ValueError):
                fn(sample())

    def test_invalid_source_cannot_create_output(self):
        with TemporaryDirectory() as d:
            original, dest = Path(d)/"input", Path(d)/"scratch.candidate"
            original.write_bytes(sample())
            with self.assertRaises(ValueError):
                stage(original, dest)
            self.assertFalse(dest.exists())
            self.assertEqual(original.read_bytes(), sample())


if __name__ == "__main__":
    unittest.main()
