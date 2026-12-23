#!/usr/bin/env python3
"""Hash-check and disassemble the DEBUG_UNLOCK paired-SMN page gates."""
from pathlib import Path
import hashlib
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "4700S-C03": {
        "path": "extracted/psp-analysis/debug-unlock-4700s-all/DEBUG_UNLOCK~0x13_29.20.0.6.body.bin",
        "sha256": "18bbf7f92a0403774d7ed7db372bfb89b3b58196e7b65906c793e000e8d9b6c1",
        "caller": (0x13AC, 0x1408),
        "gate": (0x1AD0, 0x1AF6),
    },
    "4700S-C06-C09": {
        "path": "extracted/psp-analysis/debug-unlock-4700s-all/DEBUG_UNLOCK~0x13_29.20.0.A.body.bin",
        "sha256": "4d42804c2cc5bf8a06b34533d3af9d5c90aac3abfdc4fd033a77d25571be1927",
        "caller": (0x13D4, 0x1430),
        "gate": (0x1AF8, 0x1B1E),
    },
    "4700S-C0A": {
        "path": "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.20.0.B.body.bin",
        "sha256": "a24e516f03329776a1b8300738e7b76e1897d25eb38533a6c11bcd0efe25668b",
        "caller": (0x1460, 0x14BE),
        "gate": (0x1C2C, 0x1C52),
    },
    "BC250-P5": {
        "path": "extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.1C.0.3.body.bin",
        "sha256": "7c266d0ac315521e3c62139c95cf476ea3d495c3cdc7e2627081dd228dabeabc",
        "caller": (0x1460, 0x14BE),
        "gate": (0x1C2C, 0x1C52),
    },
    "4800S-comparator": {
        "path": "extracted/psp-analysis/debug-unlock-4800s/DEBUG_UNLOCK~0x13_29.2C.0.6.body.bin",
        "sha256": "1645612e24478d8d78faf9db952f565d2f6fee69c0f7c9fc81e19bc3cfd39ed0",
        "caller": (0x13D4, 0x1430),
        "gate": (0x1AF8, 0x1B30),
        "page_whitelist": (0x1B30, 0x1B8C),
        "allows_page_b": True,
    },
}
OUT = ROOT / "disassembly/debug-unlock/page-gate-audit.txt"


def disassemble(md: Cs, body: bytes, start: int, end: int):
    return list(md.disasm(body[start:end], start))


def main() -> None:
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
    lines = [
        "# DEBUG_UNLOCK paired-SMN page-gate audit",
        "# Static Thumb disassembly of saved signed payload bodies; no execution.",
        "",
    ]
    for label, case in CASES.items():
        path = ROOT / case["path"]
        body = path.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        if digest != case["sha256"]:
            raise SystemExit(f"{label}: body hash mismatch: {digest}")
        lines += [
            f"## {label}",
            f"- body: `{path.relative_to(ROOT)}`",
            f"- bytes: `{len(body)}`",
            f"- SHA-256: `{digest}`",
        ]
        for title, (start, end) in (("paired-write caller", case["caller"]), ("second page/permission gate", case["gate"])):
            instructions = disassemble(md, body, start, end)
            if not instructions:
                raise SystemExit(f"{label}: no instructions decoded at {start:#x}")
            if end > len(body):
                raise SystemExit(f"{label}: range {start:#x}..{end:#x} exceeds body")
            if title == "second page/permission gate":
                # The 4700S and BC gates default false without a page-0x0b case.
                # The 4800S comparator has an explicit page-0x0b case.
                has_page_b_case = any(i.mnemonic == "cmp" and "#0xb" in i.op_str for i in instructions)
                expect_page_b = case.get("allows_page_b", False)
                if has_page_b_case != expect_page_b:
                    raise SystemExit(f"{label}: unexpected page-0x0b gate shape")
                rendered = [(i.mnemonic, i.op_str) for i in instructions]
                if not expect_page_b and (("movs", "r0, #0") not in rendered or ("bx", "lr") not in rendered):
                    raise SystemExit(f"{label}: expected default-false return not found")
                if expect_page_b and ("and", "r0, r0, #1") not in rendered:
                    raise SystemExit(f"{label}: page-0x0b bit-0 gate not found")
            lines += [f"### {title} `{start:#06x}..{end:#06x}`", "```asm"]
            for i in instructions:
                lines.append(f"{i.address:04x}: {i.bytes.hex():<8} {i.mnemonic:<9} {i.op_str}")
            lines += ["```", ""]
        if "page_whitelist" in case:
            start, end = case["page_whitelist"]
            lines += [f"### page whitelist `{start:#06x}..{end:#06x}`", "```asm"]
            for i in disassemble(md, body, start, end):
                lines.append(f"{i.address:04x}: {i.bytes.hex():<8} {i.mnemonic:<9} {i.op_str}")
            lines += ["```", ""]
    lines += [
        "## Scope note",
        "The 4700S/BC callsites pass each mapped-page value through a second gate before SVC4 and the paired store at body address `0x20`; its default-false path has no `0x0b` case. The related 4800S body has a `0x0b` case gated by bit 0 and its first whitelist includes page `0x0b`. This is a comparator only: the 4800S payload is not interchangeable with 4700S firmware. The audit does not claim that every possible SVC4 caller or PSP service rejects page `0x0b`.",
        "",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines))
    print(OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
