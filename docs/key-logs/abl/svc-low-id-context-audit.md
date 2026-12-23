# ABL low-numbered SVC context versus extracted trusted OS

Date: 2026-12-14

## Direct ABL evidence

The C0A ABL1 Thumb listing contains non-GFX low-ID services in reachable helper code:

- At C0A `0x5d65c`/`0x5d736` and BC P5 `0x5ded4`/`0x5dfae`, ABL issues `svc #4` after placing a page-aligned address in `r0`. It saves the return value as a mapped base and subsequently reads or writes data through that base using a separate low-12-bit offset (`ldrb [r6,r4]` / `strb [r5,r6]`). On an error path it passes the returned mapping to `svc #5` before returning (C0A `0x5d684`/`0x5d75e`; P5 `0x5defc`/`0x5dfd6`). This matching behavior on both platforms is operational use of a map/unmap service, not an isolated SVC encoding.
- At `0x5c760`, `0x5dea4`, and `0x6003e`, ABL places an output pointer in `r0`, invokes `svc #0x1c`, and consumes the status/output. At `0x5c760`, the following instructions read `[sp+0xc]` and branch on values 2 or 5; at `0x5dea4`, the returned status is checked before continuing.
- The graphics/memory SMU requests remain separate calls to `svc #0x28`, with IDs in `r0`.

The pinned community PSPReverse syscall table describes SVC 4/5 as SMN map/unmap services. AMD-SP-Loader's pinned dictionary names decimal service 28 (`0x1c`) `SVC_GET_BOOT_MODE`, with an output pointer; this name/argument pattern is supported by AMD's public Cezanne `bl_syscall_public.h` `svc_get_boot_mode()` declaration. The Cezanne header is a related-generation API reference; the immediate callsite and buffer consumption above are local 4700S evidence.

## Consequence for the TOS trace

The previously analyzed 4700S and BC P5 trusted-OS dispatchers reject IDs below `0x51` in their ordinary table path. That includes SVC 4, 5, `0x1c`, and `0x28`. ABL1's direct use of SVC 4/5 for map/unmap and `0x1c` for boot-mode querying shows that the captured trusted-OS low-ID table cannot be treated as the universal receiver for the ABL call context. A different PSP service/context layer is required for these observed ABL calls; the exact dispatcher and whether it is ROM-resident remain unknown.

This strengthens the reason not to infer that ABL's `svc #0x28` is rejected just because the separate TOS dispatcher rejects it. It does not show that `ChangeGfxMode` succeeds, that its mode value powers GFX, or that its receiver performs the BC PMFW handshake. No ABL call was executed and no hardware state was read.

## Reproduction

- C0A ABL1 disassembly: `disassembly/abl-full-relocated/thumb-seeded/4700s-c0a-abl1.instructions.tsv`.
- PSP TOS low-ID trace: `logs/psp-trusted-os-4700s-svc28-dispatch.md`.
- Community SVC metadata: `sources/psp-docs-svc_syscall_table.txt`, `sources/AMD-SP-Loader/data/syscalls.json`.
