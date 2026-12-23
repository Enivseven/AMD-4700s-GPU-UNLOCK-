# ABL1 body extraction correction

Date: 2026-11-27

## Correction

The first-pass ABL1 body files under `extracted/psp/abl-body/` and `extracted/psp/abl-matrix/` are truncated. The prior `scripts/extract-abl-body.py` copied `size_signed` bytes from PSPTool's `--decompress` output. In the retained ABL1 entries, the `$PS1` header has `compressed=1` and a larger `size_uncompressed`; PSPTool's `get_signed_bytes()` truncates its decompressed buffer to `size_signed`. That made the saved ABL bodies about 46–49 KB instead of about 91–95 KB. This is an extraction bug in our research artifacts, not an AMD firmware defect.

The early GFX helper/caller code was within the retained prefix. It has now been rescanned against full bodies for all nine sampled ABL1 images; the helper strings, one direct caller per image, call offsets and immediate return overwrite are unchanged. This confirms the bounded conclusions about that code path. Any prior claim that the first-pass ABL disassembly covered the complete ABL1 image is withdrawn. In particular, the old Ghidra export at `disassembly/abl-c0a-vectors/` covers only the truncated input and cannot establish absence of later ABL logic.

## Correct extraction

`scripts/extract-full-abl-body.py` reads a preserved stored `$PS1` entry, decompresses the zlib stream using the header's `zlib_size`, and requires the decompressed length to equal `size_uncompressed`. It generated full bodies and a hash manifest under `extracted/psp/abl-full/`. The full sizes are:

| Body set | Decompressed bytes |
|---|---:|
| 4700S C03/C06/C07/C08 | 91,104 |
| 4700S C09/C0A | 91,120 |
| BC-250 P2/P3 | 94,608 |
| BC-250 P5 | 94,624 |

The old `scripts/extract-abl-body.py` now rejects compressed inputs where `size_uncompressed != size_signed`, directing the analyst to the full extractor. It remains for compatible uncompressed/equal-length cases. A bounded sweep of every `$PS1` file under `extracted/psp-uncompressed/` found exactly 50 mismatched records, all duplicate copies of ABL0–ABL4 from the 4700S C0A and BC-250 P5 bundles. Those five ABL stages have now been extracted in full for both C0A and P5 under `extracted/psp/abl-all-full/`; the trusted-OS payloads audited separately have `size_uncompressed=0` and `zlib_size=0`, so the same compression/truncation issue does not apply to those captures.

## Entry pointer and load-address boundary

The `$PS1` header still reports `load_addr=0`, but ABL0 code supplies a platform-specific runtime map for the complete C0A and BC-250 P5 sets: ABL0 at `0x54100`, ABL1–ABL4 destination `0x57000`, and execution at `0x57100`. The ABL1 entry pointer therefore resolves into its body. This replaces the earlier unresolved-target statement; the resolved entry is not, by itself, an SVC handler. Generic AMD-SP-Loader bases `0x15100`/`0x16200` remain unrelated static assumptions. Full derivation and exact addresses: `runtime-load-map-and-svc-context.md`.

The community loader is pinned locally at commit `0d9e7d40fbdb234c15840c2dfa9ef0feabf65276`; source of the static assumption: `sources/AMD-SP-Loader/bn_view_abl.py`. The project's README notes that load addresses are static assumptions and can be incorrect for a particular firmware. This was used as a lead only; Binary Ninja was not run.

A Ghidra 12.2 headless pass was rerun on the complete 91,120-byte C0A body. It decodes additional later code but still omits the known GFX SVC helper, so instruction-list coverage remains incomplete even with the right input length. Details and exact command: `logs/abl/ghidra-full-body-c0a.md`.

No firmware or hardware was modified. This correction was found during static offline auditing.
