"""Verify the Robin5 ATOM window calculation against the preserved BC VFCT and log."""
from pathlib import Path
import struct
import re

root = Path(__file__).resolve().parents[1]
physical = root / "logs/physical-comparison-dec08"
rom = next((root / "extracted/atom-embedded").glob("Robin5*.rom")).read_bytes()
vfct = (physical / "bc250-live-vfct.bin").read_bytes()
live_rom = vfct[104:]
def word(data, offset):
    return struct.unpack_from("<H", data, offset)[0]

master = word(rom, word(rom, 0x48) + 30)
for slot in (0, 6, 0x16):
    offset = word(rom, master + 4 + 2 * slot)
    size = word(rom, offset)
    assert rom[offset:offset+size] == live_rom[offset:offset+size]
    print(f"Matching command table {slot:#x}, ROM offset {offset:#x}, {size} bytes")

for offset, expected in {
    0xa67c: "370000020500010000005206",
    0xa5bd: "020000e30d5b",
    0xa688: "0105802900f40000",
    0xa6a0: "1a0500042c0500fff300000101812900",
}.items():
    assert rom[offset:offset+len(bytes.fromhex(expected))] == bytes.fromhex(expected)

log = (physical / "bc250-boot-graphics-excerpt.txt").read_text()
match = re.search(r"VRAM: (\d+)M (0x[\da-fA-F]+) - (0x[\da-fA-F]+)", log)
size_mib = int(match[1])
start = 0xf400 << 24
end = ((0xf3ff + (size_mib >> 4) + 1) << 24) - 1
assert (start, end) == (int(match[2], 16), int(match[3], 16))
print(f"{size_mib} MiB reproduces the BC driver range {start:#x} through {end:#x}")

# These offsets are relative to the table header, including its six-byte prefix.
asic = word(rom, master + 4)
entry = rom[asic:asic + word(rom, asic)]
assert entry[9:16] == bytes.fromhex("4b e5 00 04 49 2e 00")
assert entry[16:27] == bytes.fromhex("4a 05 53 00 00 02 00 00 49 2d 00")
assert entry[27:37] == bytes.fromhex("52 1a 52 19 52 16 52 18 52 3d")
assert entry[37:45] == bytes.fromhex("0d 05 53 00 00 02 00 00")
assert entry[word(entry, 25)] == 0x5b
assert entry[word(entry, 14):] == bytes.fromhex("52 16 52 18 52 3d 5b")
print("ASIC_Init has two routes to framebuffer table 0x16 and a conditional early return.")
