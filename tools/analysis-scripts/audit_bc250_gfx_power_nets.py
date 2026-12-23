#!/usr/bin/env python3
"""Summarize selected BC-250 GenCAD power nets; read-only offline parser."""
from pathlib import Path
import hashlib
import sys

BOARDVIEW = Path(__file__).resolve().parents[1] / "sources/pcb/bc250/ASRock_AMD_BC-250_ISL_X5R_r1.00.cad"
NETS = (
    "APU_VDDCR_GFX_RUN", "CORE_GFX_EN", "VDDCR_GFX_RUN_PG",
    "GFX_SW1", "GFX_SW2", "GFX_SW3", "GFX_SW4",
    "+VDDCR_GFX_PWM1", "+VDDCR_GFX_PWM2", "+VDDCR_GFX_PWM3", "+VDDCR_GFX_PWM4",
    "APU_VDDCR_CORE_RUN",
)


def main() -> int:
    raw = BOARDVIEW.read_bytes()
    text = raw.decode("ascii", errors="replace").replace("\r\n", "\n")
    print(f"file={BOARDVIEW}")
    print(f"size={len(raw)} sha256={hashlib.sha256(raw).hexdigest()}")
    for name in NETS:
        start = text.find(f"SIGNAL {name}\n")
        if start < 0:
            print(f"{name}: MISSING")
            continue
        end = text.find("\nSIGNAL ", start + 1)
        block = text[start:end if end >= 0 else len(text)]
        nodes = [line[5:] for line in block.splitlines() if line.startswith("NODE ")]
        soc_pins = [node[5:] for node in nodes if node.startswith("U25 ")]
        board_parts = [node for node in nodes if node.startswith(("PUA", "PLA"))]
        print(f"{name}: node_count={len(nodes)} U25_pins={len(soc_pins)} board_parts={'; '.join(board_parts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
