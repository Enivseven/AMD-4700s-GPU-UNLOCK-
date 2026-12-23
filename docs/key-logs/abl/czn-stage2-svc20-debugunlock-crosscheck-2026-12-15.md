# Cezanne Stage 2 SVC 0x20 cross-check for DEBUG_UNLOCK

Date: 2026-12-15

## Question

Does the SVC `0x20` called at the end of the Cezanne and 4700S TypeId `0x13` DEBUG_UNLOCK paths look like a producer for the 4700S runtime SMN page list, or a graphics wake primitive?

## Inputs

- Cezanne Stage 2 0.11.11.75: `originals/public-cezanne-psp/TypeId0x73_PspBootLoader_AB_CZN.sbin`, SHA-256 `eb8edf5bcaf75e72bd7cc43e4cf5a18150d3a853e254c21f96ab9588f42dc6a8`; route output `logs/abl/czn-stage2-075-svc20-route.json`.
- Historical Cezanne Stage 2 0.11.0.68: `originals/public-cezanne-psp/history/33fc7df8-TypeId0x73_PspBootLoader_AB_CZN.sbin`, SHA-256 `c3c927fdd6023eedcd86840104ff2db2a291e030a05972f1a4b4b1753fab8660`; route output `logs/abl/czn-stage2-068-svc20-route.json`.
- Cezanne caller: extracted TypeId `0x13` body `extracted/psp-analysis/debug-unlock-czn/TypeId0x13_PspEarlyUnlock_CZN.sbin.body.bin`.
- 4700S C0A caller: extracted body `extracted/psp-analysis/debug-unlock/DEBUG_UNLOCK~0x13_29.20.0.B.body.bin`, SHA-256 `a24e516f03329776a1b8300738e7b76e1897d25eb38533a6c11bcd0efe25668b`.

## Decoded 0.11.11.75 handler

The SVC dispatcher accepts ID `0x20`; its TBB route lands at `0x73c6`, whose first branch is to handler `0x77d4`. The handler:

1. Reads the caller pointer from `[r4]`, validates a `0x38`-byte region with helper `0x715c`, and returns an error on validation failure.
2. Calls `0x6fa4` with that pointer.
3. The callee rejects a null pointer, sets copy length to `0x38`, loads destination literal `0x00011dc0`, and calls `0x638` through `BLX`.
4. `0x638` is ARM-state byte/word copy code. The service returns zero after the copy; null input returns status 7.

The `0x11dc0` value is PSP-resident memory. This route contains no visible SMN/GC register operation, page-table mapping, or write to the DEBUG_UNLOCK page-list address. SVC `0x20` therefore looks like a fixed-size context/state submission in this Cezanne Stage 2, not a graphics-wake operation.

Historical 0.11.0.68 follows the corresponding `0x73aa -> 0x76ac` route and the same `0x6fa4` copy helper/destination, but copies `0x30` bytes rather than `0x38`. This version change shows the record layout is versioned; its fields have not been identified.

## Caller timing and 4700S relevance

The official Cezanne TypeId `0x13` caller passes its stack pointer in `r0` to SVC `0x20` at body offset `0xf1c`, immediately before its final SVC `0`. The 4700S C0A DEBUG_UNLOCK similarly sets `r6=sp`, passes `r0=r6` to SVC `0x20` at `0xf52`, then invokes SVC `0`. Thus the caller shapes and end-of-path placement are consistent with publishing a local context/result record. This is suggestive only: the 4700S SVC handler is not available in the analyzed artifacts, so Cezanne's service ABI cannot be assigned to 4700S as fact.

The 4700S page-list pointer (`0x55f90`) remains a separate runtime object. This analysis does not show whether Cezanne's `0x11dc0` record is semantically related to debug unlock, but its fixed-size copy path is not a producer for a list populated earlier in the caller's execution. It does not resolve who initializes `0x55f90`, or whether a 4700S PSP service could alter it indirectly.

## Conclusion and limits

This closes one narrow candidate: the Cezanne Stage 2 SVC `0x20` handler is a bounded copy of a 0x30/0x38-byte caller record to PSP-resident memory, and its matching C0A call is at finalization. There is no evidence in this route for SMN mapping, GPU wake writes, or population of the 4700S runtime page list. Field semantics and the 4700S SVC `0x20` implementation remain unknown.

All work was static and offline. No SVC was invoked, no hardware or registers were accessed, no firmware was modified, and Gemini's directory was not read or changed.
