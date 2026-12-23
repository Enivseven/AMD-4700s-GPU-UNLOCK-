#!/usr/bin/env python3
"""Print theoretical FP32 FMA ceilings for RDNA CUs at selected clocks.

This is arithmetic only. It does not estimate sustained Vulkan/LLM throughput,
and the supplied clocks/topologies are assumptions, not 4700S measurements.
RDNA CU model: 64 FP32 lanes, one FMA/lane/cycle, 2 FLOPs per FMA.
"""

import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--clocks-mhz", type=float, nargs="+", default=[1000, 1500, 2230],
        help="hypothetical GFX clocks in MHz (default: 1000 1500 2230)",
    )
    parser.add_argument(
        "--cus", type=int, nargs="+", default=[2, 4, 8, 16, 24, 36, 40],
        help="CU counts to calculate (default includes 36/40 topology references)",
    )
    args = parser.parse_args()
    print("CUs\t" + "\t".join(f"{clock:g}MHz_TFLOP/s" for clock in args.clocks_mhz))
    for cu_count in args.cus:
        if cu_count <= 0:
            parser.error("CU counts must be positive")
        values = [cu_count * 64 * 2 * clock / 1_000_000 for clock in args.clocks_mhz]
        print(f"{cu_count}\t" + "\t".join(f"{value:.3f}" for value in values))
    print("FP32 FMA peak only; excludes utilization, non-FP32 paths, memory limits, "
          "driver overhead, power/thermal limits, and CU health.")


if __name__ == "__main__":
    main()
