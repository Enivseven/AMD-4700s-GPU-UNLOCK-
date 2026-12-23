#!/usr/bin/env python3
"""Find likely direct x64 PCD setter calls for one literal token.

This is an assembly-text triage tool, not data-flow analysis. It searches for
indirect calls through selected protocol byte offsets and looks backward for
an immediate token argument. Dynamic tokens, wrappers, register propagation,
and writes through non-PCD paths are outside its scope.
"""
import argparse
import hashlib
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory containing objdump .asm listings")
    parser.add_argument("--token", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--slots", default="0x90,0xc0",
                        help="comma-separated indirect-call byte offsets (default: x64 Set64/Set64Ex)")
    parser.add_argument("--lookback", type=int, default=20)
    parser.add_argument("--output", type=Path, required=True, help="candidate TSV output")
    args = parser.parse_args()

    slots = {int(value, 0) for value in args.slots.split(",")}
    call_re = re.compile(r"\bcall\s+QWORD PTR\s+\[[^]]+\+(0x[0-9a-f]+)\]", re.I)
    imm_re = re.compile(
        rf"\bpush\s+(?:0x)?{args.token:x}\b|"
        rf"\bmov\w*\s+[^,]+,\s*(?:0x)?{args.token:x}\b", re.I)

    rows = []
    files = sorted(args.directory.rglob("*.asm"))
    for path in files:
        raw = path.read_bytes()
        lines = raw.decode("utf-8", errors="replace").splitlines()
        for index, line in enumerate(lines):
            match = call_re.search(line)
            if not match or int(match.group(1), 16) not in slots:
                continue
            start = max(0, index - args.lookback)
            for token_index in range(start, index):
                token_line = lines[token_index]
                if imm_re.search(token_line):
                    rows.append((str(path), hashlib.sha256(raw).hexdigest(),
                                 f"{int(match.group(1), 16):#x}", token_index + 1,
                                 token_line.strip(), index + 1, line.strip()))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output:
        output.write("listing\tlisting_sha256\tcall_slot\ttoken_line\ttoken_instruction\tcall_line\tcall_instruction\n")
        for row in rows:
            output.write("\t".join(map(str, row)) + "\n")
    print(f"listings scanned: {len(files)}; candidates: {len(rows)}; output: {args.output}")


if __name__ == "__main__":
    main()
