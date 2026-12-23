# ABL1 early GFX-mode request: 4700S vs BC-250 (2026-11-27)

## Scope and extraction

Compared the PSP directory `ABL1~0x31_22.4.6.0` payload from the 4700S C0A updater image and BC-250 P5 image. **Correction:** the first-pass extractor used PSPTool's `get_signed_bytes()` output, which was truncated at `size_signed`; the original sizes and hashes below were for those truncated prefixes. Complete-body extraction and corrected hashes are in `logs/abl/full-body-extraction-correction.md` and `extracted/psp/abl-full/manifest.json`. The helper/caller offsets below were verified unchanged by rerunning the Capstone analysis on the complete bodies.

- 4700S C0A ABL1 full decompressed body: 91,120 bytes, SHA-256 `241cfe79643ca40d4db4c42ca03248ac4d891bd09416c52d7e27701193fc819e`.
- BC-250 P5 ABL1 full decompressed body: 94,624 bytes, SHA-256 `af8cf5626a113afe72bc0687ca6f1a3b44fd6d46ca4f0119df3be2356a74203a`.
- Both carry the printed ABL version 22.4.6.0. Their payloads are ARM Thumb code, not x86 host PEI/DXE or Xtensa SMU images.

Reproduce by extracting the complete zlib stream from preserved stored PSP entries:

```sh
./.venv/bin/python scripts/extract-full-abl-body.py \\
  --outdir extracted/psp/abl-full \\
  --manifest extracted/psp/abl-full/manifest.json \\
  --image 4700s-c0a=PATH_TO_STORED_C0A_ABL1 \\
  --image bc250-p5=PATH_TO_STORED_BC250_P5_ABL1
./.venv/bin/python scripts/analyze-abl-gfx-init.py \\
  extracted/psp/abl-full/4700s-c0a.bin extracted/psp/abl-full/bc250-p5.bin
```

The complete-body GFX disassembly and direct-call candidates are preserved in `logs/abl/gfx-mode-full-body-recheck.txt` and `logs/abl/gfx-mode-full-all-builds.txt`; earlier `gfx-mode-caller-comparison.txt` and Ghidra imports used the truncated first-pass body and must not be used for whole-image claims. Ghidra 12.2 ARM v7 xref exports remain at `logs/abl/ghidra-*.txt` and likewise require rechecking against full-body imports.

## Direct static evidence

| Item | 4700S C0A ABL1 | BC-250 P5 ABL1 |
|---|---:|---:|
| `GnbSmuRequestChangeGfxModeCAR Entry` string | 0x58ec | 0x614c |
| helper entry inferred from preceding Thumb code | 0x58a8 | 0x6108 |
| helper uses PSP supervisor service | `svc #0x28`, SMU message argument `r0=0x0b` | same sequence |
| `GnbSmuRequestModeSwitchCAR Entry` string | 0x5984 | 0x61e4 |
| second helper entry | 0x5940 | 0x61a0 |
| second helper supervisor-service argument | `r0=0x0c`, `svc #0x28` | same sequence |
| `CAR GDDR6 DRAM Initialization - Phase 1` string | 0x6d24 | 0x759c |
| direct BL to GFX-mode helper | 0x6dec → 0x58a8 | 0x7664 → 0x6108 |
| direct BL to mode-switch helper | 0x6f0c → 0x5940 | 0x7e6a → 0x61a0 |

In each ABL1 body, the mode-change helper is called from the early GDDR6/CAR initialization routine only when the preceding SVC status (`r7`) is zero and a local state field equals 6. It passes zero as the helper argument. The subsequent `GnbSmuRequestModeSwitchCAR` helper is called with a result value computed by the same broader initialization function. The C0A and P5 sequences are structurally very similar but not byte-identical; there are build/platform structure offsets, call targets and local selector differences around the broader UMC/CAR routine. The small helper instruction sequences themselves are the same apart from relocated addresses. Across all nine sampled images, the instruction immediately after the GFX helper call loads a new value into `r0`; no caller branch consumes the helper return status. The helper itself logs a nonzero SVC return but the direct caller continues the initialization path. Exact per-build call addresses and the bounded interpretation are in `logs/abl/gfx-mode-return-status-audit.md`.

The helper logs label the request as `PSPSMC_MSG_ChangeGfxMode`, and function strings label the routine `GnbSmuRequestChangeGfxModeCAR`. PSPReverse's syscall table describes SVC `0x28` as “Send message to SMU and get result,” but its `Used by` field says SEV and does not list ABL. In the disassembly, `r0=0x0b` is the message ID, `r1` is the caller-provided mode argument, and `r2` points to a result word; the direct caller passes mode zero. This establishes an ABL call site labeled as a PSP-mediated SMU GFX-mode request in the GDDR6 initialization code. It does not establish which runtime handler receives SVC 0x28 or that the call succeeds.

## Interpretation boundary

This is evidence that the 4700S ABL1 retains an early graphics-related call site. The community source identifies SVC 0x28 as SMU-message transport in a SEV-oriented table; ABL handler support is not established. The ABL labels message 0x0b as `PSPSMC_MSG_ChangeGfxMode`. The target SMU's support/implementation for this message, the meaning of mode zero, and whether the request gates or powers a GPU remain unknown. No physical board was booted or probed, so success on a 4700S specimen is unverified. Later PCIe exposure, full GFX/NBIO setup, a valid IP table, shader queues and compute capability are not established by this call.

The ABL supervisor-call number 0x28 is distinct from its SMU message argument 0x0b/0x0c and from the queue/message indices in the separately analyzed type-0x8 Xtensa SMU image. Do not equate these namespaces. ABL strings and PSPReverse's community syscall table corroborate intended call purpose and transport class; they do not prove the target SMU's handler or hardware effect. The relationship of this CAR request to the 4700S's absent PSP type-0x20 IP-discovery object and missing later BC-250 GFX PEI serializers remains unknown. Further provenance and argument detail: [`svc28-smu-message.md`](svc28-smu-message.md).

No firmware was patched/flashed, and no hardware or mailbox was probed. This is static offline extraction and disassembly only.
