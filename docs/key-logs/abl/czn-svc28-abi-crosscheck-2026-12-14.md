# Cezanne PSP Stage-2 SVC 0x28 request ABI cross-check

Date: 2026-12-14. Offline static disassembly of three public AMD Cezanne PSP Stage-2 binaries, compared with the already extracted 4700S/BC-250 ABL call sites. No hardware or firmware was accessed or changed.

## Direct observation

In all three Cezanne Stage-2 builds, the dispatcher routes SVC `0x28` to a handler that reaches a generic SMU request helper. In the current TypeId `0x73` Stage 2, the handler at `0x7864` validates the third argument as a four-byte output buffer, loads the three-word request tuple from its saved SVC frame (`ldm.w r4, {r0, r1, r2}` at `0x7888`), and calls the generic helper at `0x6e84`.

At `0x6e84`, the helper preserves `r0` (message ID), `r1` (message argument), and `r2` (result pointer). It obtains a shared request/response context, clears and polls a status word, stores the message argument and message ID in that context, waits for completion, copies the response into the caller's result pointer, and releases the context. The same basic helper pattern appears at `0x6d9c` and `0x6e04` in the two historical Stage-2 binaries. Exact input hashes, handler/helper addresses, and instruction listings are in `logs/abl/czn-svc28-abi-crosscheck.json`; reproduce with `python3 scripts/audit_czn_svc28_abi.py` in the research venv.

This tuple matches the 4700S C0A and BC-250 P5 ABL helper call shape already established locally: `r0=0x0b` (labeled `PSPSMC_MSG_ChangeGfxMode`), `r1=0` at the observed caller, and `r2` points to a result word. This is stronger evidence that the ABL call is intended as a mediated PSP-to-SMU message request, rather than a direct host queue write.

## What this does and does not imply

- **New positive clue:** AMD's public Cezanne Stage-2 implements SVC `0x28` as a generic SMU message/response bridge with the same three-register request shape used by the 4700S/BC ABL callsite. It supports the plausibility of an analogous PSP-resident bridge handling the 4700S request.
- **Not a 4700S handler trace:** the 4700S image has no matching public TypeId `0x01` Stage-2 payload in its extracted PSP directory. Its ABL service receiver may be in immutable PSP ROM or another context. The Cezanne binary cannot establish that implementation.
- The trace does not show whether message `0x0b` is accepted on 4700S, what mode argument zero means, or whether the service runs BC-250's additional credit, B00C/B034 handshake, or GTS setup.
- The existence of this separate PSP route means absence of a message from the host-facing Q0–Q4 table alone cannot rule out every privileged PSP-to-SMU path. It still cannot create GPU power, PCI response, or functional compute by itself.
- No SVC, SMU mailbox, hardware register, or device was invoked.

## Reproduction scope

The audit script parses each `$PS1` load address and signed-body boundary, reuses the established SVC dispatcher parser for service `0x28`, and disassembles the callsite and target helper using Capstone. This is a static path reconstruction; the shared context's physical implementation and run-time completion were not observed.
