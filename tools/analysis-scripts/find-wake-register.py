"""Find short literal-derived register accesses in archived SMU listings."""
import argparse
import struct
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("addresses", nargs="*", type=lambda value: int(value, 0))
addresses = set(parser.parse_args().addresses or [0x0100B034, 0x0100B00C])
for prefix, version in (("bc250", "58.7"), ("c03", "46.D"), ("board", "46.E"), ("c06", "46.10"),
                        ("c07", "46.11"), ("c0a", "46.12")):
    body = next((root / "extracted/smu/body").glob(f"*~0x8*{version}.*")).read_bytes()
    listing = next((root / "logs/xtensa").glob(f"{prefix}-smu*-body.instructions.tsv"))
    constants = {}
    print(prefix, version)
    for line in listing.read_text().splitlines()[1:]:
        pc, size, asm = line.split("\t")
        op, _, args = asm.partition(" ")
        fields = args.split(", ")
        reg = fields[0]
        if op == "entry" or op in ("j", "jx") or op.startswith("ret"):
            constants.clear()
        if op == "l32r":
            constants[reg] = struct.unpack_from("<I", body, int(fields[1], 16))[0]
        elif op.startswith(("s32i", "l32i")):
            address = constants.get(fields[1], -0x10000) + int(fields[2], 0)
            if address in addresses:
                print(pc, asm, hex(address))
            if op.startswith("l32i"):
                constants.pop(reg, None)
        elif op.startswith("call"):
            constants.clear()
        elif op == "mov.n" and fields[1] in constants:
            constants[reg] = constants[fields[1]]
        elif op.startswith("addi") and fields[1] in constants:
            constants[reg] = constants[fields[1]] + int(fields[2], 0)
        elif not op.startswith(("s32i", "s16i", "s8i", "b", "loop")):
            constants.pop(reg, None)
