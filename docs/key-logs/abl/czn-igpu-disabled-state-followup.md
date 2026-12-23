# Follow-up clues on AMD's "iGPU is disabled" PSP state

Date: 2026-12-14

## Evidence

The public Cezanne PSP release notes list `[BOOTLOADER] PLAT-47178 Add SVC
call to set iGPU is disabled` under release `0.11.0.14`. The same release-note
file later lists `[BOOTLOADER][TOS] PLAT-53198 - [RN] Skip RSMU interrupt for
CLKB registers when iGPU is disabled` in an RN-specific release entry. The
locally retained file is `originals/public-cezanne-psp/PSP_ReleaseNotes.txt`;
the online mirror is:

- https://chromium.googlesource.com/chromiumos/third_party/coreboot/amd_blobs/+/refs/heads/release-R123-15786.B/cezanne/PSP/PSP_ReleaseNotes.txt

The second item is a useful architectural clue: AMD firmware components
consume an "iGPU disabled" condition to avoid a specific RSMU interrupt path.
That is consistent with the state serving as a guard/notification consumed by
other firmware, rather than the SVC itself necessarily being a GPU power-on
operation.

## Direct SVC caller/handler trace

The extracted TypeId 0x30 Cezanne AGESA bootloader contains one aligned Thumb
`SVC #0x61` at module `0x00`, file offset `0x930`. The nearby code loads a byte
from `[sp+0x20]`, zero-extends that value into argument bits 0–15, places a
byte from `[sp+0x34]` in bits 16–23, and preserves the high byte of `r8` in
bits 24–31 before invoking `SVC #0x61`. This is a packed 32-bit argument, not
an obvious one-bit boolean.
The matching Cezanne PSP Stage 2 TBB accepts service ID decimal 97 (`0x61`):

- Historical 0.11.0.68 Stage 2 dispatches ID `0x61` to `0x7942`; that handler
  loads an internal state address (`0x101e4` in that build), loads the first
  argument, and branches to `0x791a`, which executes `str r0, [r1]`.
- Current 0.11.11.75 A/B Stage 2 dispatches ID `0x61` to `0x7abc`; that handler
  loads internal state address `0x101a8`, loads the first argument, and branches
  to `0x7a92`, which executes `str r0, [r1]`.

The ABL caller, corresponding PSP service ID, first-argument global store, and
the release-note feature title make SVC `0x61` the strong candidate for
`PLAT-47178`'s “set iGPU is disabled” service. It is not a proved symbol-level
mapping: the variable is unsymbolized, the packed argument's fields are not
decoded, and the release note does not state the service ID. The companion
AGESA release note `PLAT-66952` says that disabling iGPU while using a dGPU
caused SDMA0 to block S0i3 entry because of a “missing call in ABL.” This is
consistent with an ABL-to-PSP state notification/use, but does not identify
that missing call as `SVC #0x61` by name.

Reproduction: `scripts/trace_czn_svc61_state.py` produces
`logs/abl/czn-svc61-caller-and-dispatch-2026-12-14.json`. The source binary,
two PSP bootloaders, script and JSON are SHA-256 recorded in `logs/SHA256SUMS`.

## Limits

- PLAT-53198 explicitly names Renoir (`[RN]`), while PLAT-47178 is in the
  Cezanne PSP release history. The release-note proximity does not prove that
  the changes are connected or share an ABI.
- The release note itself does not identify the SVC number or argument format;
  the static trace strongly associates `SVC #0x61` with the feature but lacks
  symbols proving the semantic name of the stored global.
- This does not show that either service starts a disabled GPU, maps to the
  BC-250 `0x0100b00c`/`0x0100b034` handshake, or exists in the 4700S PSP.
- This does not identify the consumer of the stored global or prove whether
  the state is only descriptive, controls power policy, or affects sleep/resume.
  The 4700S unlock question remains unresolved by this cross-platform clue.

## Research consequence

Prioritize identifying the service's *consumer* and side effects before
assuming it is a wake command. The direct caller and storage route are now
traced, but no consumer of the unsymbolized state has been identified. Keep
the 4700S cold-start handshake and Cezanne's iGPU-disabled state as separate
hypotheses.

## Version-aligned historical check (Dec 14)

Compared matching AMD `firmware_binaries` snapshots rather than mixing a
current ABL with an unrelated PSP build. In commit `3e4a2e53`, the extracted
CZN TypeId 0x30 ABL has zero aligned Thumb SVC `0x61` callsites, and its
TypeId 0x01 PSP Stage 2's SVC table has an exclusive upper bound of `0x61`,
so service `0x61` is not accepted. In commit `163812cb`, the TypeId 0x30 ABL
has one call at module 0 offset `0x964`; the same commit's TypeId 0x01 PSP
Stage 2 accepts `0x61` and routes it to code that loads the first argument
and reaches `str r0, [r1]`. That build's literal is `0xf1dc`; it is an
internal address/value in that image, not established here as the same
address-space symbol as the later `0x101a8` global in TypeId 0x73 Stage 2.
The paired appearance/disappearance is stronger evidence for the setter
interpretation than a cross-version pairing, but still does not identify the
stored variable by symbol or prove any GPU power transition. Reproducible
traces: `czn-svc61-2020-abl-version-trace.json` and
`czn-svc61-2021-abl-version-trace.json`.
