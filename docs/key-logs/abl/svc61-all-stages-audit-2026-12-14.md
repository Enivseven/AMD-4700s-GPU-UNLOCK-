# Cezanne iGPU-disabled SVC ID check across all extracted ABL stages

Date: 2026-12-14. Offline byte-pattern census of the complete extracted C0A 4700S and P5 BC-250 ABL0–ABL4 bodies. No firmware or hardware was accessed or changed.

## Result

Searched every halfword-aligned position for the Thumb encoding `SVC #0x61` (`61 df`). There were zero matches in all ten stage bodies (both platforms, five stages each). The input body sizes and SHA-256 values are preserved in `logs/abl/abl-svc61-all-stages.tsv`; reproduce with `python3 scripts/scan_abl_svc61_all_stages.py`.

This extends the earlier ABL1-only SVC-ID census. It makes it less likely that the Cezanne ABL's exact SVC `0x61` call was simply overlooked in another extracted ABL stage in these two images. It does **not** show that 4700S has no equivalent iGPU-disabled control: another service ID, a non-SVC call path, a PSP ROM service, or platform data could implement equivalent behavior. It also does not determine the receiver or effect of the 4700S ABL's existing SVC `0x28` graphics-mode request.

The scanner is deliberately only a byte-pattern census; a hit would require instruction-boundary, mode, reachability, and call-argument validation. A no-hit result is bounded to direct aligned Thumb encodings in these ten extracted bodies. The Cezanne release-note/SVC association remains a cross-generation clue, not a 4700S ABI specification.
