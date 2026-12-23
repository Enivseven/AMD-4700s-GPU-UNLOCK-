#!/usr/bin/env python3
"""Heuristically scan extracted x64 PE32 images for direct PCD setters.

Runs GNU objdump on PE32 image bodies, then searches selected indirect-call
slots and a preceding instruction window for a literal token argument. This
does not resolve data flow, wrappers, dynamic tokens, HOB writes, or non-PCD
mutation. It is triage only, not proof of absence.
"""
import argparse
import hashlib
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("uefi_dump", type=Path, help="UEFIExtract output root")
    parser.add_argument("--token", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--slots", default="0x90,0xc0", help="x64 PCD Set64/Set64Ex offsets")
    parser.add_argument("--lookback", type=int, default=20)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    slots = {int(x, 0) for x in args.slots.split(",")}
    call_re = re.compile(r"\bcall\s+QWORD PTR\s+\[[^]]+\+(0x[0-9a-f]+)\]", re.I)
    imm_re = re.compile(
        rf"\bpush\s+(?:0x)?{args.token:x}\b|"
        rf"\bmov\w*\s+[^,]+,\s*(?:0x)?{args.token:x}\b", re.I)
    candidates = []
    images = []
    failures = []
    for path in sorted(args.uefi_dump.rglob("body.bin")):
        # UEFIExtract preserves the section type in the parent directory name.
        if "PE32 image section" not in str(path.parent):
            continue
        data = path.read_bytes()
        if len(data) < 0x40 or data[:2] != b"MZ":
            continue
        peoff = int.from_bytes(data[0x3c:0x40], "little")
        if peoff + 6 > len(data) or data[peoff:peoff + 4] != b"PE\0\0":
            continue
        machine = int.from_bytes(data[peoff + 4:peoff + 6], "little")
        if machine != 0x8664:
            continue
        images.append(path)
        proc = subprocess.run(["objdump", "-d", "-Mintel", str(path)],
                              capture_output=True, text=True)
        if proc.returncode:
            failures.append((str(path), proc.stderr.strip().replace("\n", " ")))
            continue
        lines = proc.stdout.splitlines()
        digest = hashlib.sha256(data).hexdigest()
        for index, line in enumerate(lines):
            match = call_re.search(line)
            if not match or int(match.group(1), 16) not in slots:
                continue
            for token_index in range(max(0, index - args.lookback), index):
                token_line = lines[token_index]
                if imm_re.search(token_line):
                    candidates.append((str(path), digest,
                                       f"{int(match.group(1), 16):#x}", token_index + 1,
                                       token_line.strip(), index + 1, line.strip()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as out:
        out.write("body\tbody_sha256\tcall_slot\ttoken_line\ttoken_instruction\tcall_line\tcall_instruction\n")
        for row in candidates:
            out.write("\t".join(row) + "\n")
    print(f"x64 PE32 images scanned: {len(images)}; objdump failures: {len(failures)}; candidates: {len(candidates)}")
    print(f"wrote {args.output}")
    for path, error in failures:
        print(f"ERROR\t{path}\t{error}")


if __name__ == "__main__":
    main()
