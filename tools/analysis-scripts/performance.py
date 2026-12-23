#!/usr/bin/env python3
"""Compute ideal FP32 peaks and optional raw memory interface bandwidth.

The default 36-CU row is a reported nominal 4700S/PS5 design reference; the
40-CU row is a separate BC-250 comparator, not a claimed 4700S maximum.
"""
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--ghz', type=float, nargs='+', default=[1.0, 1.5, 2.23])
parser.add_argument('--bus-bits', type=int)
parser.add_argument('--gbps-per-pin', type=float)
args = parser.parse_args()
if any(clock <= 0 for clock in args.ghz):
    parser.error('clock rates must be positive')
if (args.bus_bits is None) != (args.gbps_per_pin is None):
    parser.error('supply both memory parameters')
if args.bus_bits is not None:
    if args.bus_bits <= 0 or args.gbps_per_pin <= 0:
        parser.error('memory parameters must be positive')
    print(f'Raw memory interface: {args.bus_bits * args.gbps_per_pin / 8:.1f} GB/s')
print('CUs | ' + ' | '.join(f'{clock:g} GHz' for clock in args.ghz))
for cus in (2, 4, 8, 16, 24, 36, 40):
    print(f'{cus:3} | ' + ' | '.join(f'{cus * 64 * 2 * clock / 1000:.3f}' for clock in args.ghz))
