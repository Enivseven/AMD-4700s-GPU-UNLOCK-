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

The output gives the target followed by the four counts. Use `--mode ramp` for targets 304 through 320 in steps of four, or `--mode even` for the individual even-bit controls. Targets are one-based, so target 1 selects bit 0.

## Round 134 both selections per WGP

The same diagnostic driver ran each of the 40 selection bits individually. Both engines used the contiguous mask layout from Round 133. For each of 20 WGP positions, consecutive targets selected the even bit and then the adjacent odd bit. The two targets had to return the same raw location. Within that location the even selection used SIMD IDs 0 and 2 (mask `0x5`) and the odd selection used 1 and 3 (mask `0xa`). All 20 pairs showed this pattern across their four dispatch sizes.

| Measurement | Result |
|---|---:|
| WGP positions with complementary SIMD sets | 20/20 |
| Individual CU selections with correct placement and arithmetic | 40/40 |
| Workgroups per selection, in four dispatches | 16, 64, 256, 1,024 |
| Checked sums per selection | 43,520 |
| Checked sums across 160 dispatches | 1,740,800 |
| Wrong, missing, inconsistent, mislocated or guard-modifying results | 0 |

A temperature guard paused the run between targets 14 and 15. The remaining targets ran on the same queue after cooling. The completion sequence was continuous. The count excludes the initial probe and does not include Round 133 results.

To check the 40 local logs in order, use the following command.

```sh
python3 tools/check_wgp_coverage.py ./captures --prefix round134 --mode pairs
```

The checker validates full raw locations before interpreting the packed SIMD summaries. It requires two disjoint two-bit masks covering all four SIMD IDs per WGP and continuous completion sequences between targets.

This establishes individual selection coverage for the fixed kernel workload. Simultaneous sustained 40-CU load, general userspace compute, graphics and long-term stability remain unverified.
