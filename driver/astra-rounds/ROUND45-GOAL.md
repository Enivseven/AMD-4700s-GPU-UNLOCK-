# Round 45+ STRATEGIC PIVOT: make PSP run its own GPU init

## Mission
Stop emulating PSP's GPU initialization register-by-register. Instead, find what tells the
PSP/SMU firmware stack "a GPU is present - initialize it", and flip that in the firmware so PSP
does the ENTIRE init itself: microcode loading, GL2C/GL2A configuration, GCEA/fabric credit
setup, SDP link enable - everything we have been hand-building for 45 rounds.

## Why this is plausible (evidence ledger)
- The 4700S CC harvest registers are WRITABLE and read power-on defaults: the fuses do NOT mark
  the GPU absent. Hardware-wise the die is complete (40 CUs, 16 TCCs, RLC runs, CP responds).
- A prior firmware experiment changed a setting and the GPU appeared as 1002:13fd on the bus:
  firmware state provably gates GPU enumeration/visibility.
- PCD token 0x4b is a multi-consumer gate (see logs/4700s-pcd-4b-multi-consumer-gate.md);
  the BC-250 image has its own PCD analog (token 0x82) - logs/bc250-p5-pcd-82-*writers.tsv.
- The BC-250 board image 0.46.E.0 runs the full chain on the same die family. Something in its
  PSP/DXE/SMU configuration says "GPU present" that the 4700S images say differently (or omit).
- The 4700S GFX Configuration IFR form is EMPTY in C08/C0A community images - the form exists
  structurally but has no entries, suggesting the integration data PSP needs was stripped.
- The board BIOS is on an external socket: flashing is safe, reversible, and owner-operated.

## Source material (all local, read-only analysis)
- /home/user/ai-projects/amd-4700s-research/
  - FINAL_REPORT.md, PROGRESS.md, SOURCES.md - master state
  - logs/4700s-smu-hob-producer-trace.md - what the SMU reads from firmware/HOBs
  - logs/4700s-smu-policy-hob-trace.md - SMU policy inputs
  - logs/4700s-smu-dxe-token-4b-trace.md and logs/4700s-pcd-4b-multi-consumer-gate.md - the
    token 0x4b gate analysis (who reads it, what it decides)
  - logs/bc250-p5-pcd-82-*writers.tsv - BC-250 PCD 0x82 writers (its GPU-present analog?)
  - logs/4700s-community-bios-mod-analysis-2026-11-27.md - what the C08/C0A mods changed
  - logs/c0a-gfx-dxe-pre-get64-callback.md - the GFX DXE module behavior
  - disassembly/ - Ghidra/Xtensa outputs for all saved SMU images (board 046E, C03, C06, C07,
    C0A, BC P5)
  - originals/community-bios-mods/ and the official C03-C0A update images - flashable material
  - extracted/ - PSP type-0x20 HARDWARE_IP_CONFIG body (the BC-250 donor data already extracted)

## Questions, in priority order
1. GATE: What exact input(s) does the PSP/SMU stack consult to decide whether to run graphics
   initialization? Candidates ranked: (a) PCD token 0x4b / its consumers, (b) a HOB produced by
   PEI that SMU policy reads, (c) GFX Configuration integration data (CU counts, display config)
   that PSP forwards to SMU, (d) an SMU-internal flag derived from the D0F0 PCI config or the
   B0xx mailbox handshake, (e) fuse/PSP entry boot mode. For each candidate: the file+offset
   evidence, which firmware component reads it, and what value difference between 4700S C03 and
   BC-250 046E would flip it.
2. DELTA MAP: Systematic comparison of the 4700S C03 image against BC-250 046E restricted to
   "GPU present" plumbing: DXE modules present/absent, PCD values, HOB producers, PSP BIOS
   directory entries, SMU firmware literal pools (the Q2/Q3 ring analysis already maps many).
   Produce a table: item, 4700S state, BC-250 state, gate relevance.
3. VARIANT SCAN: The official C03/C06/C07/C0A images differ. Diff their PSP/DXE/SMU against each
   other for anything GPU-gating. If any official variant behaves differently, testing it is a
   ZERO-SIGNING-RISK experiment (AMD-signed images, external socket).
4. FLASH PLAN: For the top candidate, produce either (a) a data-only UEFI edit (Setup variable,
   PCD default, or a padded structure - the C08/C0A precedent proves data edits boot), or
   (b) an exact list of bytes to change with before/after and a rollback image. The owner
   flashes; nothing is flashed without a named expected outcome and a rollback.

## Constraints
- You never flash; you produce edits + expected outcomes + rollback instructions. I flash and test.
- SMU firmware binaries are RSA-2048 signed: assume NO bytecode edits to SMU/PSP images. Data
  structures, PCDs, HOBs, DXE PE data sections and Setup forms are the editable surface (with
  the community-mod precedent as the boot-safety evidence).
- Update Findings.md with a new "FIRMWARE ROUTE" section; keep the GC register-route findings
  intact below it - both routes stay open.
- If you conclude the gate cannot be flipped without code signing, say so with the specific
  signature check that blocks it, and identify the nearest data-only workaround.

## Deliverable for round 46
The gate analysis (question 1) plus the delta map skeleton (question 2). I will then run any
image-variant comparisons you need extracted (UEFIExtract/IFR parses of C06/C07/C0A are partially
done in logs; tell me which additional parses to run).
