#!/usr/bin/env python3
"""Model Linux gfx_v10_0_get_cu_info WGP-to-CU bitmap math (no hardware I/O).

Inputs are full 32-bit values as read from CC_GC_SHADER_ARRAY_CONFIG and
GC_USER_SHADER_ARRAY_CONFIG. This reproduces reported topology only; it does
not model SPI dispatch, fuses, clocks, power, shader health, or 4700S behavior.
"""
import argparse


def parse_values(values, name):
    parsed = [int(value, 0) for value in values]
    if not parsed or any(value < 0 or value > 0xFFFFFFFF for value in parsed):
        raise argparse.ArgumentTypeError(f"{name}: expected 32-bit values")
    return parsed


def per_array(values, count, name):
    if len(values) == 1:
        return values * count
    if len(values) != count:
        raise ValueError(f"{name}: give one value or exactly {count} array values")
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", action="append", default=None,
                        help="full CC register word; repeat for per-array values")
    parser.add_argument("--user", action="append", default=None,
                        help="full GC_USER register word; repeat for per-array values")
    parser.add_argument("--arrays", type=int, default=4,
                        help="shader arrays (default matches BC-250 reference)")
    parser.add_argument("--wgps-per-array", type=int, default=5,
                        help="valid WGP positions per array (default BC-250 reference)")
    args = parser.parse_args()
    if not (1 <= args.arrays <= 16 and 1 <= args.wgps_per_array <= 16):
        parser.error("arrays and WGPs per array must be in 1..16")

    try:
        cc_values = per_array(parse_values(args.cc or ["0"], "--cc"), args.arrays, "--cc")
        user_values = per_array(parse_values(args.user or ["0"], "--user"), args.arrays, "--user")
    except (argparse.ArgumentTypeError, ValueError) as error:
        parser.error(str(error))
    valid = (1 << args.wgps_per_array) - 1
    total = 0

    print("Driver model: inactive = (~valid_positions) | CC_inactive | USER_inactive;")
    print("             active WGP bitmap = ~inactive, clipped to valid positions.")
    print("             each active WGP contributes two CU bits in gfx_v10_0.c.")
    for index, (cc, user) in enumerate(zip(cc_values, user_values)):
        cc_inactive = (cc & 0xFFFF0000) >> 16
        user_inactive = (user & 0xFFFF0000) >> 16
        active = (~((~valid & 0xFFFFFFFF) | cc_inactive | user_inactive)) & valid
        wgps = [bit for bit in range(args.wgps_per_array) if active & (1 << bit)]
        cus = [cu for wgp in wgps for cu in (2 * wgp, 2 * wgp + 1)]
        total += len(cus)
        print(f"array {index}: CC=0x{cc:08x} USER=0x{user:08x} "
              f"active_WGP=0x{active:04x} {wgps} CUs={cus} ({len(cus)})")

    print(f"reported topology total: {total} CUs / {total // 2} active WGPs")
    print("LIMIT: this is driver enumeration math, not proof that any CU executes.")


if __name__ == "__main__":
    main()
