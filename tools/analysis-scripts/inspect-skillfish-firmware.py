#!/usr/bin/env python3
"""Read-only inventory of Linux firmware headers in Fedora's Cyan Skillfish2 blobs.

The common header layout is interpreted as defined by Linux AMDGPU's
common_firmware_header in sources/amdgpu_ucode.h (upstream v6.18). This script
checks declared bounds; it prints the stored CRC field but does not validate it.
It does not execute firmware.
"""
import argparse
import hashlib
import lzma
import pathlib
import struct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("directory", nargs="?", default="originals/fedora-linux-firmware-20261019-1.fc45/amdgpu")
    args = ap.parse_args()
    for path in sorted(pathlib.Path(args.directory).glob("cyan_skillfish2_*.bin.xz")):
        packed = path.read_bytes()
        data = lzma.decompress(packed)
        if len(data) < 36:
            raise SystemExit(f"short firmware header: {path}")
        # size, header size, header major/minor, IP major/minor,
        # ucode version, ucode size, array offset, crc32
        size, hsize, hmaj, hmin, ipmaj, ipmin, ver, usize, offset, crc = struct.unpack_from("<IIHHHHIIII", data)
        valid = size == len(data) and hsize <= offset <= len(data) and offset + usize <= len(data)
        print(
            f"{path.name}\tcompressed={len(packed)}\tuncompressed={len(data)}"
            f"\tsha256_xz={hashlib.sha256(packed).hexdigest()}"
            f"\theader={hmaj}.{hmin}\tip={ipmaj}.{ipmin}\tucode_version={ver}"
            f"\tucode_bytes={usize}\tarray_offset={offset}\tcrc32=0x{crc:08x}"
            f"\tcommon_header_bounds={'ok' if valid else 'INVALID'}"
        )
        if not valid:
            raise SystemExit(f"common-header bounds check failed: {path}")


if __name__ == "__main__":
    main()
