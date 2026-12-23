#!/usr/bin/env python3
"""Offline arithmetic model of the C03 Q2:0x23 ring geometry.

This program reads no devices and sends no mailbox messages. It only models
the statically decoded append-handler address arithmetic for the documented
30-entry/subqueue layout. Runtime counter state and exploitability are not
verified by this simulation.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Image:
    name: str
    ring_base: int
    tr_table_ptr_slot: int
    arg_limit: int
    arg_base: int


def simulate(image: Image) -> None:
    assert (image.tr_table_ptr_slot - 4 - image.ring_base) % 16 == 0
    target = image.tr_table_ptr_slot - 4
    desired_counter = (target - image.ring_base) // 16
    assert desired_counter < 256
    assert desired_counter < image.arg_limit
    assert image.arg_base & 0xff == 0

    ring_entries_per_subqueue = 30
    subqueue_q4_start = 3 * ring_entries_per_subqueue
    q4_overflow_index = subqueue_q4_start + ring_entries_per_subqueue
    counter_array_offset = 30 * 4 * 16
    assert q4_overflow_index * 16 == counter_array_offset

    # The 31st q4 append begins at the counter array. Its first dword is
    # arg0 + DAT_17dcc; the append handler later masks this counter to 8 bits.
    overflow_first_dword = image.arg_base + desired_counter
    q1_selected_index = overflow_first_dword & 0xff
    q1_entry_address = image.ring_base + q1_selected_index * 16

    # The final dword of the q4 overflow entry sets q4's own counter to 1;
    # the handler's post-write increment therefore leaves it at 2.
    q4_counter_after_overflow = 2

    assert q1_selected_index == desired_counter
    assert q1_entry_address == target

    print(f"{image.name}:")
    print(f"  arg0 validation: {desired_counter} < 0x{image.arg_limit:x} -> pass")
    print(f"  q4 append #31 starts at ring+0x{counter_array_offset:x}, the counter area")
    print(f"  counter[0] written = 0x{overflow_first_dword:08x}; low byte = {q1_selected_index}")
    print(f"  following q1 append targets ring index {q1_selected_index} = 0x{q1_entry_address:05x}")
    print(f"  transfer-table pointer slot - 4 = 0x{target:05x} -> address geometry matches")
    print(f"  q4 counter after its post-write increment = {q4_counter_after_overflow}")


if __name__ == "__main__":
    simulate(Image("4700S C03 0.46.D.0", 0x184C0, 0x193F4, 0x001FFFFF, 0x16C00000))
