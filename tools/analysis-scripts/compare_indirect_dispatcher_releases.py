#!/usr/bin/env python3
"""Compare the C03 feature callback dispatcher and static context across PMFW releases."""
from __future__ import annotations

import csv
import hashlib
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "4700S C03 0.46.D.0": "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin",
    "4700S stock 0.46.E.0": "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin",
    "4700S C06 0.46.10.0": "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin",
    "4700S C07 0.46.11.0": "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin",
    "4700S C0A 0.46.12.0": "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin",
    "BC-250 P5 0.58.7.1": "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin",
}
INSTRUCTIONS = {
    "4700S C03 0.46.D.0": "logs/xtensa/c03-smu046d-body.instructions.tsv",
    "4700S stock 0.46.E.0": "logs/xtensa/board-smu046e-body.instructions.tsv",
    "4700S C06 0.46.10.0": "logs/xtensa/c06-smu04610-body.instructions.tsv",
    "4700S C07 0.46.11.0": "logs/xtensa/c07-smu04611-body.instructions.tsv",
    "4700S C0A 0.46.12.0": "logs/xtensa/c0a-smu04612-body.instructions.tsv",
    "BC-250 P5 0.58.7.1": "logs/xtensa/bc250-smu0587-body.instructions.tsv",
}
LITERAL_OFFSET = 0x0C94
FUNCTIONS = ((0x1B78, 0x1BAB), (0x1BBC, 0x1BEA), (0x1BEC, 0x1BFC), (0x1BFC, 0x1C01), (0x1C6C, 0x1C77))
CONTEXT_SIZE = 0x5C


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> None:
    output = ROOT / "logs/xtensa/indirect-dispatch-release-compare.tsv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as f:
        fields = ("platform_release", "body_sha256", "context_literal", "context_l32r_sites", "context_plus14", "context_plus18", "context_5c_sha256") + tuple(f"function_{a:05x}_{b:05x}_sha256" for a, b in FUNCTIONS)
        writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for label, relpath in IMAGES.items():
            data = (ROOT / relpath).read_bytes()
            ptr = struct.unpack_from("<I", data, LITERAL_OFFSET)[0]
            row = {"platform_release": label, "body_sha256": sha(data), "context_literal": f"{ptr:#x}"}
            sites = []
            for ins in rows(ROOT / INSTRUCTIONS[label]):
                m = re.fullmatch(r"l32r\s+\w+,\s*0x([0-9a-fA-F]+)", ins["mnemonic_and_operands"].strip())
                if m:
                    lit = int(m.group(1), 16)
                    if lit + 4 <= len(data) and struct.unpack_from("<I", data, lit)[0] == ptr:
                        sites.append(f"0x{int(ins['address'], 16):x}")
            row["context_l32r_sites"] = ",".join(sites)
            if ptr + CONTEXT_SIZE <= len(data):
                row["context_plus14"] = f"{struct.unpack_from('<I', data, ptr + 0x14)[0]:#010x}"
                row["context_plus18"] = f"{struct.unpack_from('<I', data, ptr + 0x18)[0]:#010x}"
                row["context_5c_sha256"] = sha(data[ptr:ptr + CONTEXT_SIZE])
            else:
                row.update(context_plus14="OUT_OF_RANGE", context_plus18="OUT_OF_RANGE", context_5c_sha256="OUT_OF_RANGE")
            for start, end in FUNCTIONS:
                row[f"function_{start:05x}_{end:05x}_sha256"] = sha(data[start:end]) if end <= len(data) else "OUT_OF_RANGE"
            writer.writerow(row)
    print(f"Compared {len(IMAGES)} archived SMU bodies; wrote {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
