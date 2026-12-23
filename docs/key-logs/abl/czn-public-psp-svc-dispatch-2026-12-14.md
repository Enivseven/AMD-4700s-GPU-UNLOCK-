# Public Cezanne PSP SVC dispatcher cross-check — 2026-12-14

## Why this was checked

The 4700S and BC-250 ABL images contain ARM/Thumb `SVC #0x28` sites described by a public PSPReverse table as an SMU-message service. That table does not identify the actual 4700S receiver. I checked public Cezanne PSP binaries and release notes for another visible service layer that could clarify the distinction.

## Acquired public binaries

The 20,224-byte Cezanne PSP bootloader (`TypeId0x01_PspBootLoader_CZN.sbin`, version 0.11.11.75) was obtained from the established ChromiumOS coreboot AMD blob mirror. Its load address is `0x14100`; in the 0.11.11.75 release-note manifest, entry type `0x01` is Stage 1. This is the binary whose SVC dispatcher was first traced below. The same source package separately contains the 67,648-byte A/B Stage 2 (`TypeId0x73_PspBootLoader_AB_CZN.sbin`), which is analyzed in the correction section below. AMD's public `firmware_binaries` repository supplied older Cezanne bootloader binaries and release notes for source comparison. Paths, URLs and SHA-256 values are recorded in `SOURCES.md` and `logs/SHA256SUMS`.

## Static SVC-vector trace in Cezanne Stage 1

For the 20,224-byte Stage 1 entry, the `$PS1` header reports load address `0x14100`, signed body size `0x4c00`, and total entry size `0x4f00`. Its vector literals are at file offsets `0x120..0x13c`; the SVC vector (vector slot 2) points to runtime address `0x14254`.

The handler at `0x14254` saves the application registers, reads the trapped SVC immediate from the instruction preceding the saved return PC (16-bit path if SPSR.T is set; otherwise 32-bit), then indirect-calls a dispatcher pointer loaded from a literal at runtime `0x14430`. That pointer is `0x00016c89`, a Thumb function at `0x16c88`.

The Thumb Stage 1 dispatcher compares the service number against a small set. Direct accepted cases visible in its branch tree are decimal IDs `6`, `12`, `26`, `28`, `47`, and `96`–`100`, plus a bounded table-dispatch range `101`–`110` (individual entries may still reject). The exact decimal value `40` (`0x28`) takes the default unsupported-service path in this Stage 1 dispatcher. The comparison for decimal `28` is immediate `0x1c`, so do not confuse SVC `0x1c` with SVC `0x28`.

This is a concrete example that PSP SVC numbering and service availability are bootloader/build/context-specific. It does **not** identify the receiver for 4700S ABL's `SVC #0x28`, and it does not prove that the 4700S request fails: another PSP stage or context may be active for ABL. The Cezanne dispatcher is not a transferable patch source for the 4700S.

## AMD's documented iGPU-control service

The Cezanne PSP release notes record under PSP Bootloader release 0.11.0.14: `PLAT-47178 Add SVC call to set iGPU is disabled.` This is direct evidence that a Cezanne bootloader gained a service for reporting/setting an iGPU-disabled state. AMD's public Cezanne AGESA bootloader release notes separately record a boot hang fixed for an SMT + iGPU-disable configuration. These notes establish a platform-specific firmware control path on Cezanne; they do not establish that the 4700S uses it, that it powers the GPU island, or that it can issue the BC-250-only GFX wake sequence.

## Relation to the 4700S question

- It is no longer accurate to say that no AMD PSP bootloader has an iGPU-related SVC: Cezanne release notes document one.
- It is still unsupported to infer an equivalent 4700S service from that note. The 4700S/BC ABL call sites and firmware families differ, and the 4700S signed SMUs audited so far lack the BC-250 wake/credit/restore sequence.
- The Cezanne public Stage 1 dispatcher does not accept service number 40 (`0x28`) in the visible switch, while the separately inspected Stage 2 does accept it (see correction below). This reinforces that public syscall labels are not a universal PSP ABI. It does not settle the 4700S ABL receiver.
- No command was sent to any hardware, and no binary was modified. Acquired binaries remain pristine originals.

## Reproduction notes

The binary was inspected statically: PSP `$PS1` header fields, ARM SVC vector and handler were decoded; the service routine at `0x16c88` was disassembled in Thumb mode with Capstone. No firmware was executed. The Stage 1 conclusion above is specific to the CZN 0.11.11.75 TypeId 0x01 image.

## Version correction from the historical AMD blob

The historical AMD `firmware_binaries` commit (33fc7df8; AMD's adjacent release notes identify 0.11.0.68) contains a TypeId 0x01 legacy Stage 2 binary, 67,712 bytes with load address `0x100`. Its SVC dispatcher at runtime `0x71f0` dispatches IDs 0–98 through a Thumb table. For decimal 40 (`0x28`), the table entry at `0x724c` branches to `0x73e4`, then `0x7722`. That path validates an argument pointer and calls `0x6e94`; the callee writes message and argument fields into an internal request/response context, polls a status field, and returns a response through an output pointer. This behavior is consistent with the public PSPReverse/AMD-SP-Loader `_SVC_SMU_MSG` label for ID 40, although the parameter ABI is not proven by that label.

### Stage 2 cross-check and correction of the stage attribution

The 0.11.11.75 TypeId 0x73 A/B Stage 2 entry was then traced independently. Its SVC vector at runtime `0x128` reaches an ARM handler at `0x288`; the handler's dispatcher pointer resolves to Thumb code at `0x71b8`. This dispatcher bounds IDs at decimal 99 and uses `TBB` at `0x71ec`. Decimal 40 (`0x28`) indexes a table byte at file offset `0x7218`, branches to `0x73bc`, then to `0x7864`. That route validates its request fields and calls `0x6e84`. The callee writes the request fields into a shared context, clears and polls a status word, returns an output value, and cleans up the context. This is direct static evidence that the inspected Stage 2 accepts SVC `0x28` as a mediated request path; it agrees with the older Stage 2 trace.

The earlier statement that the *later Stage 2* rejected SVC `0x28` was a stage-label error: the dispatcher at `0x16c88` belongs to the 20 KB TypeId 0x01 Stage 1 binary, not the current TypeId 0x73 Stage 2. The corrected comparison is therefore: the inspected Stage 1 dispatcher rejects decimal 40, while both the historical 0.11.0.68 TypeId 0x01 Stage 2 and the current 0.11.11.75 TypeId 0x73 Stage 2 route it through a request/response path. This makes the service-context distinction stronger, not a 4700S wake solution.

The PLAT-47178 note for an iGPU-disabled SVC is separate. Its ID and implementation have not been identified, and it cannot be equated with SVC `0x28` or the BC-250 cold-start sequence. The 4700S receiver and the iGPU-disabled service remain unresolved.

The 0.11.0.68 binary is from AMD's public repository history (commit `33fc7df8ffbc85d36bfb81b8d8adfe2c791c4630`) and is preserved as `originals/public-cezanne-psp/history/33fc7df8-bootloader.sbin`, SHA-256 `5c0ecde28a9770b54760ac9b4bc49befa6d08a19bab45de863c100fe7bd8b398`.
