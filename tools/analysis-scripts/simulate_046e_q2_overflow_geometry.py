#!/usr/bin/env python3
"""Offline arithmetic cross-check for the board-stock 4700S 0.46.E.0 SMU.

Reads only the archived extracted firmware body. Sends no commands and does
not access hardware. This validates static constants and address arithmetic,
not the runtime queue state, exploitability, or any GPU behavior.
"""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin"


def u32(blob: bytes, offset: int) -> int:
    return struct.unpack_from("<I", blob, offset)[0]


def main() -> None:
    b = BODY.read_bytes()
    assert len(b) == 0x40000, f"unexpected body length: {len(b):#x}"

    # These are values loaded by the 0x28f08 Q2:0x23 handler's literal pool.
    arg_limit = u32(b, 0x17aa8)
    group0_base = u32(b, 0x17de0)
    ring_base = u32(b, 0x17de4)
    assert (arg_limit, group0_base, ring_base) == (0x001fffff, 0x16c00000, 0x184d0)

    # Independently traced by the table-pointer call path rooted at 0x1811c.
    slot = u32(b, 0x1811c)
    assert slot == 0x19404
    target = slot - 4
    index = (target - ring_base) // 16
    assert target - ring_base == 0xF30
    assert (target - ring_base) % 16 == 0
    assert index == 243 and index < 256 and index < arg_limit

    # Same static handler layout: 30 records per subqueue, 16 bytes each;
    # four counter dwords immediately follow the 120-record region.
    records_per_subqueue = 30
    subqueues = 4
    record_bytes = 16
    q4_overflow_record = subqueues * records_per_subqueue
    counter_offset = q4_overflow_record * record_bytes
    assert counter_offset == 0x780

    constructed_counter = group0_base + index
    assert (constructed_counter & 0xFF) == index
    q1_target = ring_base + (constructed_counter & 0xFF) * record_bytes
    assert q1_target == target

    print("Board-stock 4700S SMU 0.46.E.0 static geometry:")
    print(f"  handler literal argument limit = 0x{arg_limit:08x}")
    print(f"  group-0 argument base          = 0x{group0_base:08x}")
    print(f"  Q2:0x23 ring base              = 0x{ring_base:05x}")
    print(f"  transfer-table pointer slot   = 0x{slot:05x}")
    print(f"  candidate overwrite address   = slot - 4 = 0x{target:05x}")
    print(f"  relative offset / 16          = 0x{target-ring_base:x} / 16 = {index}")
    print(f"  static bound check             = {index} < 0x{arg_limit:x}: pass")
    print(f"  constructed low byte           = (0x{constructed_counter:08x} & 0xff) = {constructed_counter & 0xFF}")
    print(f"  31st q4 append starts           = ring + 0x{counter_offset:x} (counter-area boundary)")
    print(f"  following q1 selected address = 0x{q1_target:05x}")
    print("  result: constants and arithmetic align; runtime behavior remains untested")


if __name__ == "__main__":
    main()
