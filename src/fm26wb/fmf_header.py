"""Structural (non-decoding) facts about FMF files: header bytes, length fields, marker positions, tail bytes.

Does NOT decrypt/decompress anything and makes no claim about the inner content.
"""
import struct
import sys
from pathlib import Path


def info(p):
    d = Path(p).read_bytes()
    n = len(d)
    length24 = int.from_bytes(d[9:12], "little")
    return {
        "file": Path(p).name, "size": n,
        "magic": d[2:6].decode("latin1"), "b0_1": d[0:2].hex(),
        "b6_8": d[6:9].hex(), "len24_at9": length24, "size_minus_len24": n - length24,
        "u32_at12": struct.unpack_from("<I", d, 12)[0],
        "byte16_20": d[16:21].hex(), "byte24_27": d[24:28].hex(),
        "tail_marker_fmf_pos": [i for i in range(max(0, n - 96), n - 3) if d[i:i + 4] == b"fmf."],
        "tail16": d[-16:].hex(),
        "zstd_magic_positions": [i for i in range(n - 3) if d[i:i + 4] == b"\x28\xb5\x2f\xfd"][:5],
    }


if __name__ == "__main__":
    for p in sys.argv[1:]:
        i = info(p)
        print(" | ".join(f"{k}={v}" for k, v in i.items()))
