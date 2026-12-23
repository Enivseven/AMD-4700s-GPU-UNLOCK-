# Cezanne Stage 2 SVC 0x1f cross-check for the 4700S DEBUG_UNLOCK call

Date: 2026-12-15

## Question

The 4700S TypeId 0x13 `DEBUG_UNLOCK` payload invokes SVC `0x1f` with a 0x440-byte data block. Can a public AMD firmware from another generation identify what that SVC does and whether it is a plausible GPU-wake route?

## Inputs and repeatable route extraction

The public AMD Cezanne TypeId 0x13 `TypeId0x13_PspEarlyUnlock_CZN.sbin` body contains the same Thumb `SVC #0x1f` call shape: output/request pointer in `r0`, pointer to a data block in `r1`, and `r2 = 0x440`. The 4700S C0A call is at body offset `0xeb4`; Cezanne's is at `0xe7e`. Both payloads use the call in their secure-debug/early-unlock path. The Cezanne source is recorded in `SOURCES.md`; source file SHA-256 is `d80e103d898fa8ffd2ff80261544f74cd1a36a96de7a9115f49e62ddbb62a3c7`, extracted body SHA-256 is `a64008f0ac07e44c6e6b62510a661323d11ac174477d36ce4be7b45f98da0384`.

The existing static dispatcher tracer `scripts/inspect_czn_psp_svc_dispatch.py` was run with `--svc-id 0x1f` against two Cezanne A/B Stage 2 binaries:

- 0.11.11.75, source SHA-256 `eb8edf5bcaf75e72bd7cc43e4cf5a18150d3a853e254c21f96ab9588f42dc6a8`; route JSON: `logs/abl/czn-stage2-075-svc1f-route.json`.
- 0.11.0.68, source SHA-256 `c3c927fdd6023eedcd86840104ff2db2a291e030a05972f1a4b4b1753fab8660`; route JSON: `logs/abl/czn-stage2-068-svc1f-route.json`.

Both dispatch tables accept SVC ID `0x1f` (decimal 31), within their 0–98 range. The newer handler routes through `0x77b2` to `0x3d18`; the older version routes through `0x7696` to `0x3c98`.

## Handler behavior visible in the newer Cezanne Stage 2

The `0x77b2` route checks the caller's first buffer for a 0x38-byte range, checks the second pointer/length pair, and calls `0x3d18` with the original three arguments. The callee rejects null pointers and lengths above 0x440, then passes the 0x38-byte request block and the provided data to internal writer/serialization code using PSP-resident destinations `0x11dc0` and `0x11930`. It returns status zero after those operations. The older `0x7696 -> 0x3c98` route shows the same broad pattern, with a 0x30-byte request block and its own internal destinations.

This is consistent with SVC `0x1f` acting as a secure-debug request ingestion/validation service for the official Cezanne early-unlock payload. It is not a demonstrated MMIO mapper or GPU-wake service: the traced route validates and processes caller buffers, and this analysis found no GC/SMN wake writes in that route.

## Meaning for 4700S and limits

The Cezanne result strengthens the interpretation that the matching 4700S call belongs to generic secure-debug plumbing. It does **not** prove that 4700S SVC `0x1f` has an identical handler or ABI: service tables and execution contexts vary by PSP stage, and the 4700S Trusted OS static dispatcher does not expose low ID `0x1f` through its ordinary table. The documented TOS rejection must not be used to claim that the ABL call fails; earlier Cezanne ABL evidence likewise shows calls that are handled by a different stage/context.

The 4700S DEBUG_UNLOCK page-list pointer (`0x55f90`) remains a separate runtime address. Neither the Cezanne route nor this comparison proves that SVC `0x1f` populates that list, grants access to the `0x0100b00c/0x0100b034` handshake, or can substitute for the missing 4700S SMU wake sequence. This closes only the hypothesis that SVC `0x1f` is itself an obvious GPU register-write primitive; it does not rule out a platform-specific PSP service or runtime table setup.

All work was static and offline. No SVC was invoked, no hardware or registers were accessed, no firmware was modified, and the Gemini research directory was not read or changed.
