#!/usr/bin/env python3
"""Report literal graphics/PCI policy operands in selected PEI listings.

This is a bounded text scan of existing objdump listings. A hit is not proof
that a value is a PCI ID or that the instruction executes at boot.
"""
import argparse
import re
from pathlib import Path

MODULES = {
    "AmdNbioBaseARIPei.asm": "NBIO Base PEI",
    "AmdNbioGfxARIPei-d0ff5e04-1d07-491d-970e-e220a3b79611-1.asm": "GFX PEI",
    "AmdNbioPcieARIPei-2b9e5a05-686f-4e72-af0a-2d7baa61e918-1.asm": "PCIe PEI",
    "AmdNbioSmuV10Pei-7307bd0f-8b7a-4ba5-9af6-3997d1e32786-1.asm": "SMU PEI",
    "AmdFabricAriPei.asm": "Fabric PEI",
}
VALUES = (0x13DB, 0x13FE, 0x13FF, 0x113C, 0x115C, 0x115D, 0x13E2, 0x142E)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path, help="disassembly root directories")
    args = parser.parse_args()
    print("root\tmodule\tvalue\tline\tlisting")
    for root in args.roots:
        for filename, label in MODULES.items():
            path = root / filename
            if not path.is_file():
                continue
            for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
                for value in VALUES:
                    token = rf"(?<![0-9a-f])0x{value:04x}(?![0-9a-f])"
                    if re.search(token, line.lower()):
                        print(f"{root.name}\t{label}\t0x{value:04x}\t{number}\t{line.strip()}")


if __name__ == "__main__":
    main()
