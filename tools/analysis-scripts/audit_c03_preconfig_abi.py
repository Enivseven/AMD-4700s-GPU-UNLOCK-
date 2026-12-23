#!/usr/bin/env python3
"""Reproduce the C03 native-preconfig RPC ABI audit."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "logs/xtensa/c03-preconfig-abi-audit-2026-12-14.md"
LISTING = ROOT / "logs/xtensa/c03-smu046d-body.instructions.tsv"
FUNCTIONS = ROOT / "logs/xtensa/c03-smu046d-body.functions.tsv"
RPC_LISTING = ROOT / "logs/xtensa/c03-rpc-assembly-candidate.tsv"

HELPERS = {
    "first": 0x23A44,
    "second": 0x23D28,
    "third": 0x22F14,
}
EXPECTED_PARENT_SITES = (0x27EFF, 0x27F02)
EXPECTED_P5_THIRD_SITE = 0x2A265


def instruction_at(address: int) -> str:
    wanted = f"{address:08x}"
    for line in LISTING.read_text().splitlines():
        fields = line.split("\t")
        if fields and fields[0] == wanted:
            return fields[2]
    raise AssertionError(f"missing instruction at {address:#x}")


def p5_instruction_at(address: int) -> str:
    wanted = f"{address:08x}"
    for line in (ROOT / "logs/xtensa/bc250-smu0587-body.instructions.tsv").read_text().splitlines():
        fields = line.split("\t")
        if fields and fields[0] == wanted:
            return fields[2]
    raise AssertionError(f"missing P5 instruction at {address:#x}")


def function_range(address: int) -> tuple[int, int]:
    rows: list[tuple[int, int]] = []
    for line in FUNCTIONS.read_text().splitlines():
        fields = line.split("\t")
        if len(fields) < 3:
            continue
        try:
            rows.append((int(fields[0], 16), int(fields[2])))
        except ValueError:
            continue
    rows.sort()
    for start, length in rows:
        if start == address:
            return start, start + length
    raise AssertionError(f"missing function at {address:#x}")


def rpc_listing_text() -> str:
    return RPC_LISTING.read_text()


lines = [
    "# C03 native-preconfig RPC ABI audit",
    "",
    "Date: 2026-12-14. Reproduce with `python3 scripts/audit_c03_preconfig_abi.py`.",
    "Static analysis only; no mailbox, register, hardware or firmware operation.",
    "",
    "| Role | Entry | Range | Incoming argument use |",
    "|---|---:|---:|---|",
]

abi_rows: list[tuple[str, int, int, str]] = []
first_start, first_end = function_range(HELPERS["first"])
assert instruction_at(first_start) == "entry a1, 0x40"
assert instruction_at(first_start + 3).startswith("l32r a2, ")
assert instruction_at(first_start + 6).startswith("l32r a10, ")
abi_rows.append(("first", first_start, first_end, "callee `a2` is overwritten by `l32r` before use"))

second_start, second_end = function_range(HELPERS["second"])
assert instruction_at(second_start) == "entry a1, 0x20"
assert instruction_at(second_start + 3).startswith("l32r a9, ")
abi_rows.append(("second", second_start, second_end, "incoming argument registers are not read before overwrite"))

third_start, third_end = function_range(HELPERS["third"])
assert instruction_at(third_start) == "entry a1, 0x20"
assert instruction_at(third_start + 3).startswith("l32r a12, ")
assert instruction_at(third_start + 6) == "subx8 a10, a2, a2"
assert instruction_at(third_start + 26) == "mov.n a11, a3"
abi_rows.append(("third", third_start, third_end, "requires callee `a2`=selector and `a3`=value"))
for role, start, end, use in abi_rows:
    lines.append(f"| {role} | `{start:#x}` | `{start:#x}–{end - 1:#x}` | {use} |")

assert instruction_at(EXPECTED_PARENT_SITES[0]) == "call8 0x00023a44"
assert instruction_at(EXPECTED_PARENT_SITES[1]) == "call8 0x00023d28"
assert p5_instruction_at(EXPECTED_P5_THIRD_SITE) == "call8 0x00023a64"
assert p5_instruction_at(EXPECTED_P5_THIRD_SITE - 5) == "movi.n a10, 0x19"
assert p5_instruction_at(EXPECTED_P5_THIRD_SITE - 3).startswith("l32i a11, ")

rpc = rpc_listing_text()
assert "callx8 a9" in rpc
assert "l32i  a10, a5, 4" in rpc
assert "s32i  a10, a5, 0x18" in rpc

lines.extend([
    "",
    "## Call-site evidence",
    "",
    f"- C03 stock parent calls first/second at `{EXPECTED_PARENT_SITES[0]:#x}` and `{EXPECTED_PARENT_SITES[1]:#x}` immediately after `0x231c`.",
    f"- P5's corresponding third-helper site `{EXPECTED_P5_THIRD_SITE:#x}` sets callee `a2=0x19` and loads callee `a3` before the call.",
    "- The installed C03 RPC stub loads five arguments from scratch and uses `callx8`; callee `a2`–`a6` map to scratch `+4`–`+0x14`.",
    "- Therefore first and second are valid zero-argument RPC calls, while third must be passed exactly two values.",
    "",
    "## Operational consequence",
    "",
    "`preconfig` may call `0x23a44` and `0x23d28` with no custom payload installed.",
    "Calls to `0x22f14` must follow both stock helpers and supply selector 25 plus an explicit dword value.",
    "This proves ABI compatibility only; it does not prove C03 runtime exploit acceptance or a safe value.",
    "",
])
OUTPUT.write_text("\n".join(lines))
print(OUTPUT.relative_to(ROOT))
