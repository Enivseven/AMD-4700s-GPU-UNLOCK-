#!/usr/bin/env python3
"""Compare statically resolved MMIO reads in BC, 4700S and 4800S firmware.

Tracks only simple Xtensa register constants (L32R, MOV, ADDI/ADDMI) within a
function. It intentionally does not resolve indexed addresses, arbitrary
arithmetic, aliases, indirect calls, or path-dependent values.
"""
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
BC = (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin",
        ROOT / "logs/xtensa/bc250-smu0587-body.instructions.tsv",
        (0x2A68C, 0x2A938),
)
CANDIDATES = {
    "4700S-C03-0.46.D.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin",
        ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv"),
    "4700S-C06-0.46.10.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin",
        ROOT / "logs/xtensa/c06-smu04610-body.instructions.tsv"),
    "4700S-C07/C08/C09-0.46.11.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin",
        ROOT / "logs/xtensa/c07-smu04611-body.instructions.tsv"),
    "4700S-C0A-0.46.12.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin",
        ROOT / "logs/xtensa/c0a-smu04612-body.instructions.tsv"),
    "4700S-board-0.46.E.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin",
        ROOT / "logs/xtensa/board-smu046e-body.instructions.tsv"),
    "4800S-0.4D.D.0": (
        ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.4D.D.0.body.bin",
        ROOT / "logs/xtensa/4800s-smu04d0-body.instructions.tsv"),
}
OUTPUT = ROOT / "logs/xtensa/bc-snapshot-effective-addresses-platform-matrix.tsv"
LOCAL_OUTPUT = ROOT / "logs/xtensa/local-b-gfx-effective-addresses-platform-matrix.tsv"
SNAPSHOT_WINDOWS = (0x01109A00, 0x0110A200, 0x0110A600, 0x0110AA00,
                    0x01130600, 0x01132E00)
WAKE_SEQUENCE_TARGETS = (0x0100B00C, 0x0100B034, 0x0100B204, 0x0100B208,
                          0x0100B2E0, 0x0115AC1C, 0x0115AC20,
                          0x0113EDE4, 0x0113EDE8)


def scan(body_path: Path, listing_path: Path, code_range=None):
    body = body_path.read_bytes()
    regs = {}
    refs = []
    for line in listing_path.read_text().splitlines()[1:]:
        address_s, _length, insn = line.split("\t", 2)
        pc = int(address_s, 16)
        if code_range and not code_range[0] <= pc < code_range[1]:
            continue
        if insn.startswith("entry "):
            regs.clear()
            continue
        m = re.match(r"l32r\s+(a\d+),\s*0x([0-9a-fA-F]+)", insn)
        if m:
            literal = int(m.group(2), 16)
            regs[m.group(1)] = struct.unpack_from("<I", body, literal)[0] if literal + 4 <= len(body) else None
            continue
        m = re.match(r"mov(?:\.n)?\s+(a\d+),\s*(a\d+)", insn)
        if m:
            regs[m.group(1)] = regs.get(m.group(2))
            continue
        m = re.match(r"(?:addi(?:\.n)?|addmi)\s+(a\d+),\s*(a\d+),\s*(-?0x[0-9a-fA-F]+|-?\d+)", insn)
        if m:
            dst, src, immediate = m.groups()
            val = regs.get(src)
            regs[dst] = val + int(immediate, 0) if val is not None else None
            continue
        m = re.match(r"(l32i|l16ui|l8ui|s32i|s16i|s8i)\s+(a\d+),\s*(a\d+),\s*(0x[0-9a-fA-F]+)", insn)
        if m:
            op, dst, base, offset = m.groups()
            base_value = regs.get(base)
            if base_value is not None:
                refs.append((pc, op, base_value + int(offset, 16), insn))
            if op.startswith("l"):
                regs[dst] = None
            continue
        # Forget values overwritten by common arithmetic / immediate ops.
        m = re.match(r"(?:movi(?:\.n)?|add|sub|and|or|xor|extui|slli|srli|srai|sll|srl|mul)(?:\.n)?\s+(a\d+),", insn)
        if m:
            regs[m.group(1)] = None
    return refs


def main():
    bc = scan(*BC)
    # Keep BC snapshot reads from the six known local windows as the comparison set.
    bc_reads = {ea for _pc, op, ea, _insn in bc
                if op.startswith("l") and any(base <= ea < base + 0x1000 for base in SNAPSHOT_WINDOWS)}
    lines = ["platform\tpc\top\teffective_address\tinstruction\tmatches_bc_snapshot_read"]
    local_lines = ["platform\tpc\top\teffective_address\tinstruction"]
    summary = []
    for platform, (body, listing) in CANDIDATES.items():
        accesses = scan(body, listing)
        local_gfx = [(pc, op, ea, insn) for pc, op, ea, insn in accesses
                     if 0x0100B000 <= ea < 0x0100B400]
        wake_refs = [(pc, op, ea, insn) for pc, op, ea, insn in accesses
                     if ea in WAKE_SEQUENCE_TARGETS]
        window = [(pc, op, ea, insn) for pc, op, ea, insn in accesses
                  if any(base <= ea < base + 0x1000 for base in SNAPSHOT_WINDOWS)]
        overlap = [(pc, op, ea, insn) for pc, op, ea, insn in window
                   if op.startswith("l") and ea in bc_reads]
        lines.extend(f"{platform}\t0x{pc:05x}\t{op}\t0x{ea:08x}\t{insn}\t{int(ea in bc_reads and op.startswith('l'))}"
                     for pc, op, ea, insn in window)
        local_lines.extend(f"{platform}\t0x{pc:05x}\t{op}\t0x{ea:08x}\t{insn}"
                           for pc, op, ea, insn in local_gfx)
        summary.append((platform, len(window), len(overlap), wake_refs, local_gfx))
    OUTPUT.write_text("\n".join(lines) + "\n")
    LOCAL_OUTPUT.write_text("\n".join(local_lines) + "\n")
    print(f"BC snapshot known constant-address reads in the six windows: {len(bc_reads)} unique")
    for platform, count, hits, wake_refs, local_gfx in summary:
        print(f"{platform}: {count} resolved window accesses, {hits} loads at exact BC snapshot-read addresses; {len(local_gfx)} resolved local 0x0100b000-0x0100b3ff accesses")
        for pc, op, ea, insn in local_gfx:
            print(f"  {pc:#07x} {op} {ea:#010x}: {insn}")
        for pc, op, ea, insn in wake_refs:
            print(f"  {pc:#07x} {op} {ea:#010x}: {insn}")
    print(f"TSV: {OUTPUT.relative_to(ROOT)}")
    print(f"Local-window TSV: {LOCAL_OUTPUT.relative_to(ROOT)}")
    print("Limit: simple per-function literal/offset tracking only; no indexed or alias resolution.")


if __name__ == "__main__":
    main()
