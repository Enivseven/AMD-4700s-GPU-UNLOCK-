#!/usr/bin/env python3
"""Derive and prove the C03 dead-zone scan floor from its own decoded body."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "logs/xtensa/c03-scan-floor-audit-2026-12-14.md"
LISTING = ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv"
FUNCTIONS = ROOT / "logs/xtensa/c03-smu046d-body.functions.tsv"
BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin"
SCAN_FLOOR = 0x3104
DEBUG_GATE = 0x7AF4


instructions: list[tuple[int, int, int, str]] = []
for line in LISTING.read_text().splitlines()[1:]:
    fields = line.split("\t")
    if len(fields) < 3:
        continue
    try:
        address = int(fields[0], 16)
        length = int(fields[1], 16)
    except ValueError:
        continue
    instructions.append((address, length, address + length, fields[2]))

functions: list[tuple[int, int]] = []
for line in FUNCTIONS.read_text().splitlines()[1:]:
    fields = line.split("\t")
    if len(fields) < 3:
        continue
    try:
        functions.append((int(fields[0], 16), int(fields[2])))
    except ValueError:
        continue

body = BODY.read_bytes()
low_code = [row for row in instructions if row[0] < SCAN_FLOOR]
high_code = [row for row in instructions if row[0] >= SCAN_FLOOR and row[0] < DEBUG_GATE]
overlap = [
    (address, end)
    for address, _, end, _ in low_code
    if address < SCAN_FLOOR < end
]
assert not overlap, overlap
assert high_code and min(row[0] for row in high_code) >= SCAN_FLOOR
assert max(end for _, _, end, _ in low_code) == SCAN_FLOOR

zero_run = 0
while SCAN_FLOOR + zero_run < len(body) and body[SCAN_FLOOR + zero_run] == 0:
    zero_run += 1
first_nonzero = SCAN_FLOOR + zero_run
assert first_nonzero < DEBUG_GATE
floor_functions_above = [address for address, _ in functions if address >= SCAN_FLOOR and address < first_nonzero]
floor_instructions_inside = [address for address, _, _, _ in instructions if SCAN_FLOOR <= address < first_nonzero]
assert not floor_functions_above and not floor_instructions_inside

lines = [
    "# C03 dead-zone scan-floor audit",
    "",
    "Date: 2026-12-14. Reproduce with `python3 scripts/audit_c03_scan_floor.py`.",
    "Uses the retained decoded instruction/function tables and exact PMFW body only.",
    "",
    f"- Derived scan floor: `{SCAN_FLOOR:#x}`",
    f"- Highest instruction end below the floor: `{max(end for _, _, end, _ in low_code):#x}`",
    f"- Last low-code instruction: `{low_code[-1][0]:#x} {low_code[-1][3]}`",
    f"- Static zero run at the floor: `{SCAN_FLOOR:#x}–{first_nonzero - 1:#x}` (`{zero_run:#x}` bytes)",
    f"- First nonzero body byte after the floor: `{first_nonzero:#x}`",
    f"- Decoded functions/instructions inside that zero run: 0/0",
    f"- Debug gate remains above the floor: `{DEBUG_GATE:#x}`",
    f"- Highest legal 32-byte candidate from the gate: `{DEBUG_GATE - 0x20:#x}`",
    "",
    "Consequence: the C03 runner's default dead-zone scan is now bounded by this",
    "native instruction boundary instead of the BC3-derived `0x3054` candidate.",
    "The search uses contiguous descending 72-byte reads and the upstream",
    "cumulative-buffer candidate rule, so its highest possible P is `0x7ad4`.",
    "Static occupancy still does not prove every runtime byte in the zero run is",
    "unused, but it removes known decoded-code territory from the scan and gives a",
    "defensible lower bound.",
]
OUTPUT.write_text("\n".join(lines) + "\n")
print(OUTPUT.relative_to(ROOT))
