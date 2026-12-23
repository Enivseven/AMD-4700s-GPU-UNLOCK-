# PSP ABL runtime load map and SVC context

Date: 2026-11-27

## Result

The early ABL stage addresses can be resolved across all nine retained 4700S/BC-250 ABL1 builds. The loaded base differs by firmware generation. This corrects the earlier “unresolved entry” note. It does **not** recover the SVC `0x28` handler or prove the GPU is enabled.

## ABL0-derived mapping

Across all nine versions, ABL0 code maps at `0x54100`: its Thumb-tagged main-entry pointer resolves to an in-body push prologue. The complete ABL0 body hashes show three generations. C03/C06/C07/C08 and BC-250 P2/P3 share one 3,856-byte body (`cd74db…bd2e`); C09 is 7,952 bytes (`6d3fa1…b4c3`); C0A and BC-250 P5 share a 7,952-byte body (`340555…d19e29`). Full entries and source hashes: `extracted/psp/abl0-matrix/manifest.json`.

The early generation (C03/C06/C07/C08 and BC-250 P2/P3) loads ABL1–ABL4 at `0x56000` and branches to code at `0x56100`. C09, C0A and BC-250 P5 load them at `0x57000` and branch to `0x57100`. In each, ABL0 issues PSP SVC `0x2` for directory selectors `0x31`–`0x34`; the pinned PSPReverse SVC table describes SVC 2 as loading a directory entry. Example C0A: at `0x542e2` it loads `r7=0x57000`, computes `r5=0x57100` at `0x54314`, and dispatches with `blx r5` at `0x54376`. The independently extracted C03 listing has the same flow but its literal gives `r7=0x56000`. This version distinction matters; applying the C0A base to all firmware would produce wrong offsets. Reproduce the full matrix with `.venv/bin/python scripts/audit-abl-runtime-map.py`; output is `logs/abl/abl-runtime-map-matrix.tsv`.

## ABL entry pointer resolution

The word at ABL body offset `0x10` is a Thumb-tagged pointer. Clear the Thumb bit and subtract that image's ABL code base. The resulting offsets are within every full ABL1 body and point to valid Thumb function prologues:

| Platform/image | ABL code base | ABL1 entry RVA |
|---|---:|---:|
| 4700S C03/C06/C07/C08 | `0x56100` | `0x659c` |
| 4700S C09 | `0x57100` | `0x6608` |
| 4700S C0A | `0x57100` | `0x66b4` |
| BC-250 P2/P3 | `0x56100` | `0x6db0` |
| BC-250 P5 | `0x57100` | `0x6f2c` |

The audit script validates each mapping and the target Thumb prologue. It does not claim equivalent entry analysis for ABL2–ABL4 outside the complete C0A/P5 extraction set.

Ghidra imports were rebased to `0x57100`; each ABL1 was explicitly seeded as Thumb at its entry pointer. The exports are under `disassembly/abl-full-relocated/thumb-seeded/`. The C0A listing now disassembles the known helper at absolute address `0x5c9a8`, its SVC `0x28` at `0x5c9cc`, and the direct caller at `0x5deec`. This fixes the earlier base-zero Ghidra omission: that omission was an analysis setup limitation, not evidence the helper was absent.

## What this says about GPU initialization

This establishes the ABL load path and verifies that the C0A ABL1 code issues the graphics-mode SVC request in the correct runtime-address context. The helper's strings label message `0x0b` as `ChangeGfxMode`; its caller passes mode zero. The code logs the SVC status, but the direct caller overwrites the returned status without testing it and continues. The same path appears in BC-250 P5. Therefore the call is a real, conditionally executed request in both firmwares, but success and meaning of mode zero remain unproven.

The SVC receiver still cannot be assigned confidently. PSPReverse documents SVC `0x28` as an SMU-message service used by SEV, not ABL. The captured 4700S and BC-250 trusted-OS dispatchers reject low IDs including `0x28`; BC-250's working graphics proves those captured tables alone are not the whole ABL request path. The separate Xtensa host-queue message `0x0b` is not this PSP-private command. The PSP bootloader's internal runtime handler, selected call context, result semantics, and SMU response remain open questions. See `logs/abl/svc28-smu-message.md` and `logs/psp-trusted-os-4700s-svc28-dispatch.md`.

## Reproduction and limits

- Full body hashes and lengths: `extracted/psp/abl-all-full/manifest.json`.
- ABL0 rebased listing: `disassembly/abl-bootstrap/rebased/abl0-c0a.instructions.tsv`.
- Rebased, Thumb-seeded ABL1 listings: `disassembly/abl-full-relocated/thumb-seeded/`.
- Exact static call/register analysis: `logs/abl/svc28-smu-message.md` and `logs/abl/gfx-mode-return-status-audit.md`.

This proves static mappings for the nine retained ABL1 builds, not that a live 4700S follows a particular update package or that its SVC request succeeds. No live service, register, firmware write, flash, or hardware experiment was performed.
