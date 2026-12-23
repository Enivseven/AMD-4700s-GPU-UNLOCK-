# PSP ABL1 GFX-mode request across BIOS releases

Date: 2026-11-27

## Scope and method

Initial note: the first body matrix here used PSPTool's `get_signed_bytes()` output and was truncated at `$PS1 size_signed`; see `logs/abl/full-body-extraction-correction.md`. The full body matrix supersedes those old lengths and hashes. Use `scripts/extract-abl-comparison.py` against the archived full images or `scripts/extract-full-abl-body.py` on preserved stored entries; corrected hashes and exact lengths are in `extracted/psp/abl-full/manifest.json`. The direct Thumb call analysis has been rerun on all nine full bodies and saved as `logs/abl/gfx-mode-full-all-builds.txt`.

The full extractor verifies zlib output length against each `$PS1 size_uncompressed` field and retains source/body SHA-256 values. This does not verify PSP signatures or address unrelated PSP parser warnings; this is an offline static comparison.

## Results

| Image | ABL1 version | full body bytes | full body SHA-256 prefix | GFX helper RVA | direct caller RVA | mode-switch helper/caller |
|---|---:|---:|---|---:|---:|---|
| 4700S C03 | 21.4.7.0 | 91,104 | `7fdb6a8d8342…` | 0x57c0 | 0x6cb8 | 0x5858 / 0x6dd8 |
| 4700S C06 | 21.5.26.0 | 91,104 | same | 0x57c0 | 0x6cb8 | 0x5858 / 0x6dd8 |
| 4700S C07 | 21.5.26.0 | 91,104 | same | 0x57c0 | 0x6cb8 | 0x5858 / 0x6dd8 |
| 4700S C08 | 21.5.26.0 | 91,104 | same | 0x57c0 | 0x6cb8 | 0x5858 / 0x6dd8 |
| 4700S C09 | 22.2.9.0 | 91,120 | `d36867f989d9…` | 0x57fc | 0x6d40 | 0x5894 / 0x6e60 |
| 4700S C0A | 22.4.6.0 | 91,120 | `241cfe79643c…` | 0x58a8 | 0x6dec | 0x5940 / 0x6f0c |
| BC-250 P2 | 21.11.9.0 | 94,608 | `ce0d5f3350b1…` | 0x5fbc | 0x74c4 | 0x6054 / 0x7cc6 |
| BC-250 P3 | 21.11.26.0 | 94,608 | same | 0x5fbc | 0x74c4 | 0x6054 / 0x7cc6 |
| BC-250 P5 | 22.4.6.0 | 94,624 | `af8cf5626a11…` | 0x6108 | 0x7664 | 0x61a0 / 0x7e6a |

The two inspected 4800S SPI dumps were not included in this ABL1 matrix because PSPTool reports ProjectXBDK-BL6 45.0.0.210809 and a compact type-0x30 ABL0, with no type-0x31 ABL1 entry. This is a different bootloader organization, not evidence that the 4800S lacks graphics initialization. Its firmware still requires a separate ProjectX boot-path comparison; these ABL1 call offsets cannot be compared to it directly.

All nine bodies contain both `GnbSmuRequestChangeGfxModeCAR` and `GnbSmuRequestModeSwitchCAR` helpers. In every compared body the GFX helper issues PSP SVC `0x28` with SMU message argument `r0=0x0b`, caller-supplied `r1` mode and `r2` result pointer. The direct call from the CAR/GDDR6 Phase 1 path occurs when the preceding result is zero and a local state value is six; the helper argument passed by that caller is zero. The paired mode-switch helper uses message argument `0x0c`. The control-flow pattern therefore persists across every examined firmware generation and both product families. In each of the nine caller blocks, the instruction immediately after the direct BL overwrites `r0`, so the caller does not branch on a status returned by the helper. However, the helper itself checks the SVC status: a nonzero status enters an error/assertion path that ends in a terminal loop; only its zero-status path returns to the caller. Therefore this is not accurately described as an unconditional best-effort call: a rejected request can stall ABL before the caller resumes, while a successful return still does not prove that graphics initialized or that mode 0 enables it. Per-build return-use and fail-loop evidence: `logs/abl/gfx-mode-return-status-audit.md` and `logs/abl/gfx-mode-failure-loop.tsv`.

For 4700S specifically, C03/C06/C07/C08 are one byte-identical ABL1 build despite different BIOS packages; C09 and C0A update the ABL1 body but preserve the same identified GFX request and gate. BC-250 P2/P3 likewise share one body, with P5 updated but retaining the same call pattern. This makes ABL1 release divergence an unlikely explanation for a difference in whether the GFX-mode request exists. It does **not** show that the platform-specific SMU accepts message 0x0b, what mode zero means, or that this early CAR request activates the later PCI graphics function. Platform-specific divergence remains visible in host PEI GFX setup, IP-discovery data and the demonstrated live Linux endpoint.

## Evidentiary limits

- “One direct caller” means one direct Thumb `BL` found by the script's halfword-aligned scan; computed calls, function pointers and alternate code paths are not excluded.
- The full body table reports zlib-decompressed ABL1 payload hashes. It does not claim that C03–C0A are raw factory SPI captures; they are public updater images.
- The mode argument is zero at this direct caller. No source found in this sweep documents the enum value or the receiver's effect.
- No board was booted, no SVC was invoked live, and no firmware/hardware was modified.
