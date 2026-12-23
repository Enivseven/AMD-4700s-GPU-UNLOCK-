# Full SVC-ID census for 4700S C0A and BC-250 P5 ABL1

## Method

Parsed only Ghidra instruction TSV lines explicitly disassembled as `svc imm`, from the existing Thumb-seeded, relocated ABL1 listings:

- `disassembly/abl-full-relocated/thumb-seeded/4700s-c0a-abl1.instructions.tsv`
- `disassembly/abl-full-relocated/thumb-seeded/bc250-p5-abl1.instructions.tsv`

Reproducer: `scripts/census_abl_svcs.py`. Output: `logs/abl/abl1-svc-id-census.tsv`. This is a static instruction inventory, not a runtime call trace; dead/conditional functions can contribute sites.

## Result

The two builds have the same set of directly disassembled SVC immediates:

`0x04, 0x05, 0x06, 0x0a, 0x19, 0x1b, 0x1c, 0x26, 0x27, 0x28, 0xf3`.

The `SVC 0x28` count is exactly seven in each ABL1. Existing semantic tracing maps these calls to generic PSP-mediated SMU requests; the early graphics path asks for SMU messages `0x0b` and `0x0c` with argument zero. `SVC 0x1c` occurs three times in each and is used as a query path. SVC 0x04/0x05 and 0x26/0x27 appear in paired helper patterns; their full service ABIs are not asserted here. SVC 0x06, 0x0a, 0x19, 0x1b and 0xf3 have not been fully semantically mapped in this census.

Static occurrence counts differ in the 0x26/0x27 pair (C0A 18/17, P5 20/21), while the other common service counts match. Those counts do not mean the extra calls execute in a normal boot path.

No additional SVC immediate unique to C0A appears in this disassembled ABL1 inventory that can be matched to the Cezanne release-note item “Add SVC call to set iGPU is disabled.” A separate Cezanne ABL-to-PSP trace now strongly associates the documented service with SVC `0x61`, though the stored field remains unsymbolized. This census is scoped to ABL1 only: it cannot prove absence of an equivalent 4700S service. It does show no obvious extra ABL1 service call in C0A relative to BC P5. Separately, both platforms’ PSP trusted-OS images contain SVC `0x61` in a different call context; see `logs/abl/psp-tos-svc61-context-compare.md`. Do not equate that TOS service with Cezanne ABL SVC `0x61` from the matching number alone. The common ABL SVC 0x28 path itself carries graphics-mode messages, but that is not evidence that it performs the BC-only B00C/B034 wake/credit/context sequence.

## Interpretation limits

- Addresses are those of the existing relocated ABL1 listings; no firmware bytes were altered.
- Static code presence is not proof of executed branches or successful service completion.
- Identical SVC IDs across builds do not prove identical PSP ROM implementations or ABI semantics.
- This comparison does not locate the PSP receiver or provide a way to invoke it from Linux/x86.
- No hardware, SMN register, or firmware write occurred.

Follow-up scope check: `logs/abl/svc61-all-stages-audit-2026-12-14.md` scans all five extracted ABL stages in C0A and P5 for the aligned Thumb encoding of Cezanne's candidate iGPU-disabled service `SVC #0x61`. No match was found. This is a bounded direct-call check; it does not rule out an equivalent implementation under another service ID or interface.
