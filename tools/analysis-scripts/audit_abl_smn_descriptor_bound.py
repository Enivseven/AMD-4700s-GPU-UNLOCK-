#!/usr/bin/env python3
"""Conservative address bound for ABL1's descriptor-driven SVC4 caller.

Inputs are taken from C0A ABL1 Thumb code:
- 0x5faf4 selects descriptor types from bits 27..29.
- It preserves a 12-bit descriptor offset.
- A byte at object+0x49 supplies a 7-bit page selector (value >> 1).
- For special types it composes a low SMN window with base 0x50000,
  0x53000, or 0x1c000; some paths include a per-node index.
- Callers set that index from signed-byte loops/counts, so valid nonnegative
  values are 0..127. This script uses the full 0..127 range as an over-bound.

This is static arithmetic only. It does not model SVC policy or assert that
all malformed descriptors are rejected.
"""

MAX_SELECTOR = 0xFF
MAX_PAGE_SELECTOR = MAX_SELECTOR >> 1
MAX_DESCRIPTOR_OFFSET = 0xFFF
MAX_NODE_INDEX = 0x7F
PAGE = 1 << 20

# Conservative additive upper bounds; OR operations cannot exceed these sums.
max_common_page = MAX_PAGE_SELECTOR * PAGE
max_type1 = (
    max_common_page + 0x50000 + MAX_DESCRIPTOR_OFFSET
    + 0x2000 + 0x200 + (MAX_NODE_INDEX << 8)
)
max_type2 = max_common_page + 0x50000 + MAX_DESCRIPTOR_OFFSET + 20 * MAX_NODE_INDEX
max_type3 = max_common_page + 0x53000 + MAX_DESCRIPTOR_OFFSET
max_type4 = 0x1C000 + MAX_DESCRIPTOR_OFFSET
max_other = MAX_DESCRIPTOR_OFFSET

bounds = {
    "type1_conservative_max": max_type1,
    "type2_conservative_max": max_type2,
    "type3_conservative_max": max_type3,
    "type4_max": max_type4,
    "other_max": max_other,
}
for name, value in bounds.items():
    print(f"{name}=0x{value:08x}")

max_generated = max(bounds.values())
print(f"overall_conservative_max=0x{max_generated:08x}")
for target in (0x0900B00C, 0x0900B034):
    print(f"target_0x{target:08x}_above_bound={target > max_generated}")

# Exact 0x0100b00c/34 are the PMFW-local spelling. The SVC4 ABI maps *SMN*
# addresses, so the global candidates 0x0900b00c/34 are the relevant comparison.
# The local spelling also cannot be formed by the parser templates: type 1/2
# and type 3 force bits 16..19 to 0x5, type 4 forces 0x1, and other types have
# no high page. The target has bits 16..19 == 0.
for target in (0x0100B00C, 0x0100B034):
    print(f"local_target_0x{target:08x}_middle_nibble=0x{(target >> 16) & 0xF:x}")
print("generated_type_middle_nibbles=0x0(other),0x1(type4),0x5(type1/2/3)")
