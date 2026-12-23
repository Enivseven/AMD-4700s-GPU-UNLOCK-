"""Resolve each known state setter's literal from its Xtensa machine code."""
from pathlib import Path
import struct

root = Path(__file__).resolve().parents[1] / "extracted"
setters = {"46.D": 0x27cfc, "46.10": 0x27e74, "46.11": 0x27e6c,
           "46.12": 0x280e4, "58.6": 0x29cf8, "58.7": 0x2a038}
for version, setter in setters.items():
    if version == "58.6":
        wrapper = next((root / "psp/Robin3.00--Robin3.00").glob("*~0x8*"))
        body = wrapper.read_bytes()[256:256 + 262144]
    else:
        body = next((root / "smu/body").glob(f"*~0x8*{version}.*")).read_bytes()
    pc = setter + 3
    assert body[pc] == 0x31
    disp = int.from_bytes(body[pc + 1:pc + 3], "little") - 65536
    literal = ((pc + 3) & ~3) + 4 * disp
    base = struct.unpack_from("<I", body, literal)[0]
    print(version, hex(setter), hex(base + 2), body[base + 2], sep="\t")
