# Round 128 · Empty wave stalls with SE1 SA0 bit 2

Boot [REDACTED_UUID]. The baseline verified 43,520 sums. Target 62 requested SE1 SA0 bit 0 and completed at fence 11. Target 64 requested bit 2 with the same single wave32 and s_endpgm at 0x40000400. Hardware reached 12 of 13. Targets 104 and 144 were skipped.

SE1 reported 0x08000006 (SPI_BUSY plus DB and CB clean). No sampled TCP, UTCL0 or GL1C change. No HQD error or VM fault was reported. Active counters were zero at the snapshots. This hang requires neither arithmetic nor shader data access. Instruction fetch, placement, eligibility, timing and queue state remain open. Empty shaders have no HW ID output. Do not infer a physically defective CU or extrapolate to the WGP0 vector load timeout.

Unmap returned -110, stop unconfirmed, PCI function unbound, enable 0. No reload on this boot. See round128-run.log, round128-target-62.log, round128-target-64.log and round128-stop.log.

## Round 129

Opt-in prime_pair129 selects both CU mask bits within a WGP for single-wave targets only. The baseline and MQD stay unchanged. Sample banked CC and USER masks, SPI resource reservation enables for CU0 through CU3 and a second active counter. Confirm the sent mask in the log. It describes the submitted command, not a hardware readback.

1. Target 62 requests mask 3 on SE1. Failure invalidates the paired control.
2. Target 64 requests mask 0xc on SE1. Failure means pairing alone did not restore completion. Compare the effective WGP masks and SPI reservations. A pass permits a checked scalar report.
3. Targets 144 then 124 request WGP1 on SE1 then SE0. Require both a correct sum and a valid matching HW ID for placement evidence. Neither a fence alone nor a paired report certifies both CUs.
4. Stop at first failure. Do not retry after an outstanding hardware fence.
