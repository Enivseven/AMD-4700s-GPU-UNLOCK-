#!/usr/bin/env python3
"""Correlate SMN addresses with generated NBIO address blocks or cfg registers.

This is a static mapping aid only. It does not prove a target device uses the
source NBIO revision or that candidate register/bit semantics apply.
"""
import argparse
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("header", type=Path, help="AMD/Linux NBIO *_offset.h (legacy cfg* or numeric range map)")
    parser.add_argument("indices", nargs="+", type=lambda x: int(x, 0))
    parser.add_argument(
        "--nbio-base", type=lambda x: int(x, 0), required=True,
        help="candidate high address base to subtract from each SMN index",
    )
    parser.add_argument(
        "--block", default="nbio_nbif_rcc_strap_BIFDEC1",
        help="addressBlock name to parse (default: RCC BIF strap decoder block)",
    )
    args = parser.parse_args()
    content = args.header.read_text(errors="replace")
    pat = re.compile(
        rf"// addressBlock: {re.escape(args.block)}\[(\d+)\.\.(\d+)\]\s*\n"
        r"// base address: (0x[0-9a-fA-F]+)", re.MULTILINE
    )
    match = pat.search(content)
    if match:
        range_start, range_end = (int(match.group(1)), int(match.group(2)))
        base_offset = int(match.group(3), 16)
        print(
            f"block={args.block} range=[{range_start:#x},{range_end:#x}] "
            f"base_address={base_offset:#x} header={args.header}"
        )
    else:
        range_start = range_end = base_offset = None
        print(f"header={args.header}; no numeric address-block range")
    cfg_regs = {}
    for name, value in re.findall(
        r"^#define\s+(cfg\w+)\s+(0x[0-9a-fA-F]+)\s*$", content, re.MULTILINE
    ):
        cfg_regs.setdefault(int(value, 16) & 0xffff, []).append(name)
    for index in args.indices:
        offset = index - args.nbio_base
        if range_start is not None:
            inside = range_start <= offset <= range_end
            relative = offset - base_offset
            slot = relative // 4 if relative >= 0 and relative % 4 == 0 else None
            slot_text = f" block_dword_slot={slot:#x}" if slot is not None else ""
            print(
                f"smn_index={index:#010x} candidate_offset={offset:#06x} "
                f"in_block={'yes' if inside else 'no'}{slot_text}"
            )
        else:
            names = cfg_regs.get(offset, [])
            print(
                f"smn_index={index:#010x} candidate_offset={offset:#06x} "
                f"cfg_low16_matches={','.join(names) if names else 'none'}"
            )


if __name__ == "__main__":
    main()
