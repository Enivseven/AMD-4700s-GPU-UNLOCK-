#!/usr/bin/env python3
"""Heuristically scan PE32+ images for direct PCD protocol setters of a token."""
import argparse
import hashlib
import re
import subprocess
from pathlib import Path

PCD_PROTOCOL_SET_SLOTS = {
    0x78, 0x80, 0x88, 0x90, 0x98, 0xA0,
    0xA8, 0xB0, 0xB8, 0xC0, 0xC8, 0xD0,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("uefi_dump", type=Path)
    parser.add_argument("--token", type=lambda s: int(s, 0), default=0x4C)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    token_re = re.compile(
        rf"\bmov\s+(ecx|rcx|edx|rdx),\s*{args.token:#x}\b",
        re.IGNORECASE,
    )
    call_re = re.compile(r"\bcall\s+QWORD PTR \[[^]]+\+0x([0-9a-f]+)\]", re.IGNORECASE)
    load_re = re.compile(
        r"\bmov\s+([a-z0-9]+),\s*QWORD PTR \[[^]]+\+0x([0-9a-f]+)\]",
        re.IGNORECASE,
    )
    indirect_call_re = re.compile(r"\bcall\s+([a-z0-9]+)\s*$", re.IGNORECASE)
    bodies = sorted(p for p in args.uefi_dump.rglob("body.bin")
                    if "PE32 image section" in p.parent.name)
    failures = []
    rows = []
    pe32plus_count = 0
    for body in bodies:
        proc = subprocess.run(["objdump", "-D", "-Mintel", str(body)],
                              capture_output=True, text=True)
        if proc.returncode:
            failures.append((str(body), proc.stderr.strip().replace("\n", " ")))
            continue
        if "file format pei-x86-64" not in proc.stdout[:300]:
            continue
        pe32plus_count += 1
        lines = proc.stdout.splitlines()
        digest = hashlib.sha256(body.read_bytes()).hexdigest()
        for n, line in enumerate(lines):
            direct = call_re.search(line)
            call_slot = int(direct.group(1), 16) if direct else None
            call_reg = None
            if call_slot is None:
                indirect = indirect_call_re.search(line)
                if indirect:
                    call_reg = indirect.group(1).lower()
                    for j in range(max(0, n - 8), n):
                        loaded = load_re.search(lines[j])
                        if loaded and loaded.group(1).lower() == call_reg:
                            slot = int(loaded.group(2), 16)
                            if slot in PCD_PROTOCOL_SET_SLOTS:
                                call_slot = slot
                                break
            if call_slot not in PCD_PROTOCOL_SET_SLOTS:
                continue
            # In the x64 UEFI ABI, non-Ex setters receive TokenNumber in RCX;
            # Ex setters receive GUID in RCX and TokenNumber in RDX.
            token_regs = {"edx", "rdx"} if call_slot >= 0xA8 else {"ecx", "rcx"}
            for j in range(max(0, n - 20), n):
                token_match = token_re.search(lines[j])
                if token_match and token_match.group(1).lower() in token_regs:
                    rows.append((str(body), digest, f"{call_slot:#x}", j + 1,
                                 lines[j].strip(), n + 1, line.strip()))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as out:
        out.write("body\tsha256\tsetter_slot\ttoken_line\ttoken_instruction\tcall_line\tcall_instruction\n")
        for row in rows:
            out.write("\t".join(map(str, row)) + "\n")
    print(f"PE32 image bodies checked: {len(bodies)}; PE32+ disassemblies: {pe32plus_count}; objdump failures: {len(failures)}; candidates: {len(rows)}")
    for path, message in failures:
        print(f"ERROR\t{path}\t{message}")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
