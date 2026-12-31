# Which WGPs ran each dispatch?

A retrospective audit of Round 133 found all 20 workgroup processor (WGP) locations in **one 32-workgroup dispatch**. Hardware IDs show where work ran during that dispatch. They cannot establish that every WGP was busy at the same instant.

Each cell below counts distinct (shader engine, shader array, raw WGP ID) tuples for one dispatch. The first column describes the eligible set.

| Eligible WGPs | 4 workgroups | 8 workgroups | 16 workgroups | 32 workgroups |
|---:|---:|---:|---:|---:|
| 4 | 2 | 2 | 4 | 4 |
| 8 | 4 | 4 | 8 | 8 |
| 12 | 4 | 6 | 12 | 12 |
| 16 | 4 | 8 | 16 | 16 |
| 20 | 4 | 8 | 16 | 20 |

The first two dispatches at every width used SE0 and SE1 respectively. At width 20 the final dispatch returned the mask `0x03070307` on each engine. Decoding the set bits as `16 * SA + WGP_ID` gives 0, 1, 2, 8, 9, 16, 17, 18, 24 and 25 per engine. Truncating WGP_ID to three bits would merge distinct locations.

The audit rechecked 870,400 individual and 9,600 ramp sums from the existing captures. These are the same 880,000 results reported in Round 133. The driver checked every lane. The offline tool checks the reported counts, endpoint values, placement, and fence sequence within each target.

## Reproduce the audit

Run the [offline checker](../tools/check_wgp_coverage.py) with Python 3.10 or later on a directory containing complete local captures named `round133-target-N.log`. It reads files only. Keep the captures private.

```sh
python3 tools/check_wgp_coverage.py ./captures
```

The output gives the target followed by the four counts. Use `--mode ramp` for targets 304 through 320 in steps of four, or `--mode even` for the individual even-bit controls. Targets are one-based, so target 1 selects bit 0. For a future odd-bit sweep use `--mode odd --prefix round134` with the corresponding captures.

## What remains open

Only one selection bit per WGP was tested in this sweep. The next comparison needs each neighboring odd bit with separate arithmetic, placement and SIMD checks. A WGP ID alone cannot certify both CU halves. Sustained full-die load and general userspace compute remain unverified.
