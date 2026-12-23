#!/usr/bin/env python3
"""Compare BC P5 credit-restore source words with the same C03 body offsets.

Offline static inventory only. The numeric offsets are not assumed to be
semantically corresponding across firmware builds.
"""
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "BC-P5-0.58.7.1": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin",
        ROOT / "logs/xtensa/bc250-smu0587-body.instructions.tsv",
    ),
    "C03-0.46.D.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin",
        ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv",
    ),
}
CONTEXT_POINTER = 0x12F2C
TABLE_START = 0x150
TABLE_END = 0x2D0  # exclusive; 96 dwords
LITERAL_ROOT = ROOT / "logs/xtensa/bc-credit-context-table-compare.tsv"


def pointer_xrefs(body: bytes, listing: Path):
    refs = []
    for line in listing.read_text().splitlines():
        if not line or line.startswith("address\t"):
            continue
        fields = line.split("\t", 2)
        if len(fields) != 3:
            continue
        address, _, instruction = fields
        match = re.match(r"l32r\s+\w+,\s*0x([0-9a-fA-F]+)", instruction)
        if not match:
            continue
        literal = int(match.group(1), 16)
        if literal + 4 <= len(body) and struct.unpack_from("<I", body, literal)[0] == CONTEXT_POINTER:
            refs.append((int(address, 16), literal))
    return refs


def main():
    bodies = {}
    xrefs = {}
    for name, (body_path, listing) in IMAGES.items():
        body = body_path.read_bytes()
        if len(body) < TABLE_END + CONTEXT_POINTER:
            raise SystemExit(f"unexpected body length: {body_path}")
        bodies[name] = body
        xrefs[name] = pointer_xrefs(body, listing)

    lines = ["body_offset\tBC_P5_value\tC03_same_offset_value\tBC_nonzero\tC03_nonzero"]
    for off in range(TABLE_START, TABLE_END, 4):
        vals = [struct.unpack_from("<I", bodies[name], CONTEXT_POINTER + off)[0]
                for name in IMAGES]
        lines.append(f"0x{off:03x}\t0x{vals[0]:08x}\t0x{vals[1]:08x}\t{int(vals[0] != 0)}\t{int(vals[1] != 0)}")
    LITERAL_ROOT.parent.mkdir(parents=True, exist_ok=True)
    LITERAL_ROOT.write_text("\n".join(lines) + "\n")

    print(f"source range: context 0x{CONTEXT_POINTER:05x} + [0x{TABLE_START:x},0x{TABLE_END:x})")
    print(f"words: {(TABLE_END - TABLE_START) // 4}")
    for name in IMAGES:
        data = bodies[name]
        count = sum(struct.unpack_from("<I", data, CONTEXT_POINTER + off)[0] != 0
                    for off in range(TABLE_START, TABLE_END, 4))
        print(f"{name}: {count} nonzero words at the same numeric offsets; {len(xrefs[name])} L32R xrefs to pointer 0x{CONTEXT_POINTER:05x}")
        print("  refs:", ", ".join(f"0x{site:05x}" for site, _ in xrefs[name]) or "none")
    print(f"word table: {LITERAL_ROOT}")
    print("Interpretation: same-offset bytes are not proof of same data structure or runtime values.")


if __name__ == "__main__":
    main()
