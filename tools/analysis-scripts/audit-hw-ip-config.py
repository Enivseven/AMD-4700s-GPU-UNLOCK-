#!/usr/bin/env python3
"""Summarize PSPTool's extracted type-0x20 object presence and hashes."""
import csv
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rows = defaultdict(list)
with (root / "logs/psp-inventory.tsv").open(newline="") as f:
    for r in csv.reader(f, delimiter="\t"):
        if len(r) >= 4 and r[0] != "image":
            rows[r[0]].append(r)

for image, entries in sorted(rows.items()):
    configs = [r for r in entries if "HARDWARE_IP_CONFIG~0x20" in r[1]]
    if configs:
        for r in configs:
            print(f"PRESENT\t{image}\t{r[1]}\t{r[2]}\t{r[3]}")
    else:
        print(f"ABSENT\t{image}")
