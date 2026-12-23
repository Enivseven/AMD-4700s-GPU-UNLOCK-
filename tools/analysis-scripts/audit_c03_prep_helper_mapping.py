#!/usr/bin/env python3
"""Reproduce the C03/P5 pre-handshake helper correspondence audit."""

from __future__ import annotations

import struct
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "logs/xtensa/c03-prep-helper-mapping-audit-2026-12-14.md"

BODIES = {
    "bc-p5": ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin",
    "c03": ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin",
}
LISTINGS = {
    "bc-p5": ROOT / "logs/xtensa/bc250-smu0587.instructions.tsv",
    "c03": ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv",
}
FUNCTIONS = {
    "bc-p5": ROOT / "logs/xtensa/bc250-smu0587.functions.tsv",
    "c03": ROOT / "logs/xtensa/c03-smu046d-body.functions.tsv",
}

PAIRS = [
    ("bc-p5", 0x24594, "c03", 0x23A44),
    ("bc-p5", 0x24878, "c03", 0x23D28),
    ("bc-p5", 0x23A64, "c03", 0x22F14),
]
PREP_RANGES = {
    "bc-p5": (0x2A1B3, 0x2A2A0),
    "c03": (0x27E2C, 0x27F2C),
}
HELPER_TABLE_ROOT_LITERALS = {
    "bc-p5": (0x178FC, 0x1745C),
    "c03": (0x177C4, 0x17378),
}


def instruction_rows(image: str, low: int, high: int) -> list[tuple[int, str]]:
    rows = []
    for line in LISTINGS[image].read_text().splitlines():
        fields = line.split("\t")
        if len(fields) < 3:
            continue
        try:
            address = int(fields[0], 16)
        except ValueError:
            continue
        if low <= address < high:
            rows.append((address, fields[2]))
    return rows


function_lengths = {}
for image, path in FUNCTIONS.items():
    parsed = []
    for line in path.read_text().splitlines():
        fields = line.split("\t")
        if len(fields) >= 3:
            try:
                address = int(fields[0], 16)
                length = int(fields[2])
            except ValueError:
                continue
            parsed.append((address, length))
    function_lengths[image] = dict(parsed)


def call_counts(image: str, low: int, high: int) -> Counter[str]:
    return Counter(row[1].split()[1] for row in instruction_rows(image, low, high) if row[1].startswith("call8 "))


def mnemonic_shape(image: str, low: int, high: int) -> list[str]:
    return [row[1].split()[0] for row in instruction_rows(image, low, high)]


def dump_word(image: str, offset: int) -> int:
    body = BODIES[image].read_bytes()
    return struct.unpack_from("<I", body, offset)[0]


lines = [
    "# C03/P5 pre-handshake helper mapping audit",
    "",
    "Date: 2026-12-14. Reproduce with `python3 scripts/audit_c03_prep_helper_mapping.py`.",
    "Static listing/body analysis only; no hardware access.",
    "",
    "| BC P5 helper | C03 helper | Lengths | Normalized mnemonic stream | Calls in BC | Calls in C03 |",
    "|---:|---:|---|---|---|---|",
]
for bc_image, bc_helper, c03_image, c03_helper in PAIRS:
    bc_end = next(address for address in function_lengths[bc_image] if address > bc_helper)
    c03_end = next(address for address in function_lengths[c03_image] if address > c03_helper)
    bc_calls = call_counts(bc_image, bc_helper, bc_end)
    c03_calls = call_counts(c03_image, c03_helper, c03_end)
    bc_shape = mnemonic_shape(bc_image, bc_helper, bc_end)
    c03_shape = mnemonic_shape(c03_image, c03_helper, c03_end)
    same_shape = bc_shape == c03_shape
    lines.append(
        f"| `{bc_helper:#x}` | `{c03_helper:#x}` "
        f"| {bc_end - bc_helper}/{c03_end - c03_helper} "
        f"| {'exact' if same_shape else 'DIFFERENT'} "
        f"| {dict(sorted(bc_calls.items()))} | {dict(sorted(c03_calls.items()))} |"
    )

lines.extend(["", "## Parent preparation call order", ""])
for image, (low, high) in PREP_RANGES.items():
    calls = [row for row in instruction_rows(image, low, high) if row[1].startswith("call8 ")]
    pretty = ", ".join(f"`{address:#x}:{operand.split()[1]}`" for address, operand in calls)
    lines.append(f"- `{image}`: {pretty}")

c03_third_sites = [
    address
    for address, operand in instruction_rows("c03", 0, 0x40000)
    if operand == "call8 0x00022f14"
]
p5_third_sites = [
    address
    for address, operand in instruction_rows("bc-p5", 0, 0x40000)
    if operand == "call8 0x00023a64"
]
bc_root = dump_word("bc-p5", 0x17E90)
p5_row_details: dict[int, tuple[int, int, int, int, int, int]] = {}
c03_row_details: dict[int, tuple[int, int, int, int, int, int]] = {}
for image, details in (("bc-p5", p5_row_details), ("c03", c03_row_details)):
    body = BODIES[image].read_bytes()
    root_literal, table_literal = HELPER_TABLE_ROOT_LITERALS[image]
    root = struct.unpack_from("<I", body, root_literal)[0]
    table = struct.unpack_from("<I", body, table_literal)[0]
    for selector in (0, 2, 25):
        row_address = root + selector * 0x1C + 0x80
        row = body[row_address]
        word_address = table + row * 0x48 + 0x0C
        word = struct.unpack_from("<I", body, word_address)[0]
        details[selector] = (root, table, row_address, row, word_address, word)
assert p5_row_details[25][3] == 7
assert c03_row_details[25][3] == 7
lines.extend([
    "",
    "## Argument evidence",
    "",
    f"- BC P5's wake-parent third call sites are {', '.join(f'`{address:#x}`' for address in p5_third_sites)}.",
    f"- At wake parent `0x2a25d`, literal `0x17e90` contains `{bc_root:#x}`, then is loaded at `+0x3a0`.",
    f"- C03's structural third-helper direct sites are {', '.join(f'`{address:#x}`' for address in c03_third_sites)}.",
    "- Those two C03 startup callers are not the C03 preparation parent `0x27e2c`.",
    f"- C03 helper `0x22f14` uses root pool `0x177c4` (contents `{dump_word('c03', 0x177c4):#x}`).",
    "- A C03 wake-parent replacement for BC's `+0x3a0` source remains unresolved.",
    "",
    "### Third-helper selector-table cross-check",
    "",
    "| Image | Root pool | Root | Table pool | Table | Selector | Row address | Row | Word address | Word |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
])
for label, image, details in (
    ("BC P5 0.58.7.1", "bc-p5", p5_row_details),
    ("C03 0.46.D.0", "c03", c03_row_details),
):
    root_literal, table_literal = HELPER_TABLE_ROOT_LITERALS[image]
    for selector in (0, 2, 25):
        root, table, row_address, row, word_address, word = details[selector]
        lines.append(
            f"| {label} | `{root_literal:#x}` | `{root:#x}` | `{table_literal:#x}` | `{table:#x}` "
            f"| {selector} | `{row_address:#x}` | {row} | `{word_address:#x}` | `{word:#08x}` |"
        )
lines.extend([
    "",
    "The archived selector-25 row is 7 in both exact-helper images. C03's selected",
    "32-bit parameter cell is `0xf60c`; its archived value is zero. This locates the",
    "table side of the operation but does not resolve C03's caller-supplied operand.",
    "",
    "## Conclusion",
    "",
    "Use C03-native `0x23a44` and `0x23d28` for the first two preparation helpers.",
    "The structurally matching third helper is `0x22f14`, but C03's stock preparation",
    "path omits it and its C03 wake-parent argument source is not established.",
    "Do not copy the BC root/address expression into C03.",
    "",
])
OUTPUT.write_text("\n".join(lines))
print(OUTPUT.relative_to(ROOT))
