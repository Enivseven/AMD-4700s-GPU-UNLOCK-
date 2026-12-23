# DEBUG_UNLOCK runtime page-list layout and SVC 0x39 cross-check

Date: 2026-12-15

## Question

What does the C0A SVC `0x39` call do, and is it the source of the SMN page list consumed later at PSP virtual address `0x55f90`?

## C0A caller dataflow

Input: extracted signed C0A `DEBUG_UNLOCK~0x13_29.20.0.B`, body SHA-256 `a24e516f03329776a1b8300738e7b76e1897d25eb38533a6c11bcd0efe25668b`.

At body offsets `0x0e84–0x0eb4`:

- `0xe88` loads constant `0x37612584`; `0xe8c` stores it in a stack slot at `sp+0x38`.
- `0xe8e–0xe90` passes `r0=sp+0x38`, `r1=4` to SVC `0x39`.
- The caller checks status at `0xe92`; nonzero exits with error `0x4c` before the unlock request. On the success path, it reads the 4-byte result at `sp+0x38`.
- It loads context base `0x55ff4`, stores the SVC output at `[0x55ff4+4]` (`0x55ff8`), stores `0x56040` at `[0x55ff4]`, then invokes SVC `0x1f` with a 0x440-byte request derived from `0x56040+0x448`.

PSPReverse's pinned syscall table describes SVC `0x39` as filling a caller buffer with random bytes using the CCP TRNG (`r0` buffer, `r1` length). The C0A register/length shape and status check match that documented interface. Thus the SVC result is best interpreted as a 4-byte random word/nonce saved at `0x55ff8`, not a returned pointer. This remains a cross-reference to community reverse-engineering documentation, not proof of the exact 4700S handler implementation.

## Relationship to the page list

C0A's later page loop at `0x1472–0x14b8` loads a fixed pointer literal `0x55f90` and reads up to `0x32` 16-bit entries. The maximum table extent is `0x32*2 = 0x64` bytes, so it occupies `[0x55f90, 0x55ff3]`. The context base starts immediately after it at `0x55ff4`; the random word is stored four bytes later at `0x55ff8`. This exact adjacency is strong evidence for an intentionally laid-out per-module global/runtime data region, with the allowlist array preceding a context header.

The `SVC 0x39` destination is first a stack slot and then the distinct context word at `0x55ff8`; the code does not copy it into any of the 50 page-list entries. The C0A signed body has no direct store to `0x55f90` or to an entry addressed through the page-list pointer before the `SVC 0x1f` request. The table contents therefore remain unaccounted for by this call. Candidate sources remain the SVC `0x1f` handler, another PSP runtime/setup path, or a request/authorization path outside the visible caller; none is proven.

The same family layout is present in BC P5 with page-list pointer `0x55f86` and context base `0x55fec`, a `0x66` delta. Both page loops cap at 50 entries (0x64 bytes); the extra two-byte gap in P5 is consistent with versioned/aligned data layout, but the bytes' runtime contents are not captured here. The C0A table-to-context delta is exactly 0x64.

## Cross-check against public Cezanne Stage 2

The public PSPReverse table's SVC `0x39` description is not itself proof that Cezanne Stage 2 exposes the service to every SVC caller. The two analyzed Cezanne A/B Stage 2 dispatch tables route ID `0x39` to their generic unsupported-service status-9 return. Their hashes, dispatcher routes and JSON traces are in `logs/abl/czn-stage2-075-svc39-route.json` and `logs/abl/czn-stage2-068-svc39-route.json`. This demonstrates why SVC semantics cannot be transferred blindly between PSP stages/contexts. It does not show that the C0A caller fails: the same firmware family has stage/context-specific SVC dispatch, and its actual SVC `0x39` receiver is not extracted in this study.

## Conclusion and limits

This corrects the earlier tentative interpretation of the C0A output as a pointer: the call shape is consistent with a 4-byte TRNG output, likely a nonce stored in the DEBUG_UNLOCK context. It narrows the page-table producer question by showing that SVC `0x39` writes a separate context word, not the table. The table's placement immediately before the context base suggests a fixed global data layout, but does not tell whether PSP module loading zeroes it, whether SVC `0x1f` populates it, or whether another runtime component supplies authorized pages.

All analysis was static/offline. No SVC, PSP service, register or hardware was accessed; no firmware or hardware was modified; Gemini's directory was not read or changed.
