#!/usr/bin/env python3
"""Find PI EFI_PEI_PPI_DESCRIPTOR records for a GUID in an extracted TE image."""
import argparse
import struct
import uuid
from pathlib import Path


def read_te(path: Path):
    data = path.read_bytes()
    if len(data) < 40 or data[:2] != b"VZ":
        raise ValueError("input is not an extracted TE image body")
    _, machine, count, _, stripped, _, _, image_base = struct.unpack_from(
        "<HHBBHIIQ", data
    )
    sections = []
    for i in range(count):
        at = 40 + i * 40
        if at + 40 > len(data):
            raise ValueError("truncated TE section table")
        name, virtual_size, rva, raw_size, raw_pointer = struct.unpack_from(
            "<8sIIII", data, at
        )
        file_offset = raw_pointer - stripped + 40
        mapped_size = min(virtual_size or raw_size, raw_size)
        if file_offset < 0 or file_offset + mapped_size > len(data):
            continue
        sections.append((image_base + rva, mapped_size, file_offset,
                         name.rstrip(b"\0").decode(errors="replace")))
    return data, machine, sections


def va_to_offset(va: int, length: int, sections):
    for section_va, size, file_offset, _ in sections:
        delta = va - section_va
        if 0 <= delta and delta + length <= size:
            return file_offset + delta
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="extracted TE image section body")
    parser.add_argument("guid", help="PPI GUID in canonical form")
    args = parser.parse_args()
    target = uuid.UUID(args.guid).bytes_le
    data, machine, sections = read_te(args.image)
    found = 0
    # EFI_PEI_PPI_DESCRIPTOR: Flags, Guid*, Ppi*. PPI type is bit 0x10;
    # this scan only accepts descriptors with no other flag bits except
    # EFI_PEI_PPI_DESCRIPTOR_TERMINATE_LIST (0x80000000).
    for offset in range(0, len(data) - 12, 4):
        flags, guid_va, interface_va = struct.unpack_from("<III", data, offset)
        if (flags & 0x10) == 0 or flags & ~(0x10 | 0x80000000):
            continue
        guid_offset = va_to_offset(guid_va, 16, sections)
        if guid_offset is None or data[guid_offset:guid_offset + 16] != target:
            continue
        section = next((s for s in sections
                        if s[2] <= offset < s[2] + s[1]), None)
        if section is None:
            continue
        descriptor_va = section[0] + offset - section[2]
        method_offsets = []
        if interface_va:
            interface_offset = va_to_offset(interface_va, 12, sections)
            if interface_offset is not None:
                method_offsets = list(struct.unpack_from("<III", data,
                                                         interface_offset))
        print(f"descriptor_va=0x{descriptor_va:x} flags=0x{flags:08x} "
              f"guid_va=0x{guid_va:x} interface_va=0x{interface_va:x} "
              f"section={section[3]}")
        if method_offsets:
            print("interface_words=" + ",".join(f"0x{x:08x}" for x in method_offsets))
        found += 1
    print(f"machine=0x{machine:04x} matches={found}")
    if not found:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
