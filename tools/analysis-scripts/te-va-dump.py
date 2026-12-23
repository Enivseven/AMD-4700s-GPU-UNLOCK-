#!/usr/bin/env python3
"""Map a preferred virtual address to bytes in a PE/TE image section."""
import argparse
import struct
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="extracted PE or TE image body")
    parser.add_argument("va", type=lambda value: int(value, 0), help="preferred virtual address")
    parser.add_argument("--length", type=lambda value: int(value, 0), default=64)
    args = parser.parse_args()
    data = args.image.read_bytes()

    if data.startswith(b"VZ"):
        _, machine, count, _, stripped, _, _, image_base = struct.unpack_from("<HHBBHIIQ", data)
        header_size = 40
        te = True
    elif data.startswith(b"MZ"):
        raise SystemExit("PE images are not supported yet; provide a TE body")
    else:
        raise SystemExit("unrecognized image signature (expected TE VZ)")

    del machine, te
    for index in range(count):
        section = header_size + index * 40
        name, virtual_size, rva, raw_size, raw_pointer = struct.unpack_from("<8sIIII", data, section)
        section_va = image_base + rva
        mapped_size = min(virtual_size or raw_size, raw_size)
        if section_va <= args.va < section_va + mapped_size:
            offset = raw_pointer - stripped + 40 + args.va - section_va
            length = min(args.length, raw_size - (args.va - section_va))
            if offset < 0 or offset + length > len(data):
                raise SystemExit("section mapping falls outside image")
            chunk = data[offset:offset + length]
            print(f"section={name.rstrip(bytes([0])).decode(errors='replace')} va={args.va:#x} file_offset={offset:#x} length={len(chunk):#x}")
            print("hex=" + chunk.hex(" "))
            print("ascii=" + "".join(chr(b) if 32 <= b < 127 else "." for b in chunk))
            try:
                decoded = chunk.decode("utf-16le").split("\x00", 1)[0]
            except UnicodeDecodeError:
                decoded = ""
            if decoded and all(ch.isprintable() for ch in decoded):
                print(f"utf16le={decoded}")
            return
    raise SystemExit(f"VA {args.va:#x} is not backed by section raw data")


if __name__ == "__main__":
    main()
