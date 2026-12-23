#!/usr/bin/env python3
"""Count statically disassembled Thumb SVC IDs from Ghidra instruction TSVs."""
from collections import Counter
from pathlib import Path
import re

INPUTS = {
    "4700S-C0A-ABL1": Path("disassembly/abl-full-relocated/thumb-seeded/4700s-c0a-abl1.instructions.tsv"),
    "BC250-P5-ABL1": Path("disassembly/abl-full-relocated/thumb-seeded/bc250-p5-abl1.instructions.tsv"),
}
pattern = re.compile(r"\bsvc\s+(0x[0-9a-fA-F]+|[0-9]+)\b")
print("build\tsvc_id_hex\tsvc_id_dec\tstatic_instruction_count\tfirst_sites")
for build, path in INPUTS.items():
    counts = Counter()
    sites = {}
    for line in path.read_text(errors="replace").splitlines():
        match = pattern.search(line)
        if not match:
            continue
        svc_id = int(match.group(1), 0)
        counts[svc_id] += 1
        sites.setdefault(svc_id, []).append(line.split("\t", 1)[0])
    for svc_id in sorted(counts):
        print(f"{build}\t0x{svc_id:02x}\t{svc_id}\t{counts[svc_id]}\t{','.join(sites[svc_id][:6])}")
