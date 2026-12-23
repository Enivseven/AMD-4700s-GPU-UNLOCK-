"""Compare four candidate shadow bytes with factory DRM CU masks in SE/SH order."""
import argparse
from itertools import permutations


def compare(shadow, cu_masks):
    if any((mask ^ (mask >> 1)) & 0x155 for mask in cu_masks):
        raise ValueError("A CU pair is split. Neither whole-WGP model explains this capture.")
    observed = [sum(((mask >> (2 * i)) & 1) << i for i in range(5)) for mask in cu_masks]
    for name, lanes in [
        ("low-forward", shadow),
        ("high-reversed", [int(f"{value:08b}"[::-1], 2) for value in shadow]),
    ]:
        predicted = [(~value) & 31 for value in lanes]
        orders = [order for order in permutations(range(4)) if [predicted[i] for i in order] == observed]
        print(f"{name}: predicted active WGP masks in byte order {predicted}, compatible lane orders {len(orders)}/24")
        if len(orders) == 1:
            print("Byte index for each SE/SH:", *orders[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bytes", required=True, nargs=4, type=lambda s: int(s, 0), help="bytes at 0x5d5c1 in ascending address order")
    parser.add_argument("--cu", required=True, nargs=4, type=lambda s: int(s, 0), help="factory CU masks SE0.SH0, SE0.SH1, SE1.SH0, SE1.SH1")
    args = parser.parse_args()
    if any(x < 0 or x > 255 for x in args.bytes) or any(x < 0 or x > 1023 for x in args.cu):
        parser.error("Expected four unsigned bytes and four ten-bit CU masks.")
    try:
        compare(args.bytes, args.cu)
    except ValueError as exc:
        parser.error(str(exc))
