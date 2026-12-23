#!/usr/bin/env python3
"""Heuristically scan TE executable sections for writes to one PCD token.

The scanner disassembles TE images using disassemble-te.py and reports cases
where the token appears as an immediate near indirect calls through PCD PPI
setter slots. This is a candidate finder, not a proof that unreported code
cannot update the datum (for example, wrappers, dynamic tokens, or non-TE code).
"""
import argparse
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISASSEMBLER = ROOT / "scripts" / "disassemble-te.py"
PCD_SET_SLOTS = (0x48, 0x4C, 0x60, 0x64)  # Set64, SetPtr, Set64Ex, SetPtrEx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("uefi_dump", type=Path, help="UEFIExtract image .dump directory")
    parser.add_argument("--token", type=lambda s: int(s, 0), default=0x4C)
    parser.add_argument("--output", type=Path, required=True, help="candidate TSV output")
    args = parser.parse_args()
    token = args.token
    token_re = re.compile(
        rf"\bpush[lq]?\s+\$?{token:#x}(?:\s|$)|"
        rf"\bmov[bwlq]?\s+\${token:#x}\s*,"
        , re.IGNORECASE)
    slot_re = re.compile(r"\bcall\s+\*0x([0-9a-f]+)\([^)]*\)", re.IGNORECASE)
    # A token argument can precede a few value/size pushes before the indirect call.
    lookback = 20
    bodies = sorted(p for p in args.uefi_dump.rglob("body.bin")
                    if "TE image section" in p.parent.name)
    rows = []
    errors = []
    with tempfile.TemporaryDirectory(prefix="pcd-token-scan-") as td:
        temp = Path(td)
        for index, body in enumerate(bodies):
            result_dir = temp / str(index)
            proc = subprocess.run([sys.executable, str(DISASSEMBLER), str(body), str(result_dir)],
                                  capture_output=True, text=True)
            if proc.returncode:
                errors.append((str(body), proc.stderr.strip().replace("\n", " ")))
                continue
            asm = result_dir / ".text.asm"
            if not asm.exists():
                continue
            lines = asm.read_text(errors="replace").splitlines()
            for n, line in enumerate(lines):
                match = slot_re.search(line)
                if not match or int(match.group(1), 16) not in PCD_SET_SLOTS:
                    continue
                start = max(0, n - lookback)
                token_lines = [(i + 1, lines[i].strip()) for i in range(start, n)
                               if token_re.search(lines[i])]
                if token_lines:
                    digest = hashlib.sha256(body.read_bytes()).hexdigest()
                    for tline, ttext in token_lines:
                        rows.append((str(body), digest, f"{int(match.group(1), 16):#x}",
                                     tline, ttext, n + 1, line.strip()))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as out:
        out.write("body\tsha256\tsetter_slot\ttoken_line\ttoken_instruction\tcall_line\tcall_instruction\n")
        for row in rows:
            out.write("\t".join(map(str, row)) + "\n")
    print(f"TE images scanned: {len(bodies)}; disassembly failures: {len(errors)}; candidates: {len(rows)}")
    for path, message in errors:
        print(f"ERROR\t{path}\t{message}", file=sys.stderr)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
