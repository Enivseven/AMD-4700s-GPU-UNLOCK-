# Task: GPU memory-path register analysis (AMD GC 10.1 / Cyan Skillfish)

Context: hardware bring-up debugging on an AMD 4700S board (PCI 1002:13fd, gfx10-class GC).
The GPU's instruction-cache prefetch from memory never completes (the PRIME operation in
CP_PFP_IC_OP_CNTL times out). Every other subsystem matches a known-working reference board
(BC-250, 1002:13fe): RLC microcode running, VM/L2 config identical, FB aperture programmed,
GART enabled. The remaining suspects are the GCMC_VM_NB_* memory-routing registers, which are
ZERO on our board but programmed on the reference.

Reference files (same folder):
- register-diff.txt   — 88 registers that differ between our board and the working reference
- 4700s-l2win-dump.txt / bc250-l2win-dump.txt — full raw dumps
- AMD register headers: /home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/include/asic_reg/gc/gc_10_1_0_offset.h and gc_10_1_0_sh_mask.h

Board facts:
- 16 GB system RAM + 256 MiB graphics carveout at physical 0x460000000-0x46FFFFFFF (e820 reserved)
- Carveout programmed: FB_LOCATION_BASE=0x460, TOP=0x470, FB_OFFSET=0x460
- System aperture: LOW=0x0, HIGH=0x11c00 (covers all DRAM)
- GART window 0x0-0x1FFFFFFF, page table at 0x46FE00000

Questions:
1. From gc_10_1_0_sh_mask.h: what is the field layout (mask/shift/units) of
   GCMC_VM_NB_TOP_OF_DRAM_SLOT1, GCMC_VM_NB_LOWER_TOP_OF_DRAM2, GCMC_VM_NB_UPPER_TOP_OF_DRAM2?
   The IMU golden values (imu_v11_0.c) use mask 0xff800000 value 0xe0000000 for SLOT1 —
   confirm the units (8 MB per step at bit 23?).
2. For top-of-DRAM = 0x470000000 (17.75 GB), what values should
   NB_TOP_OF_DRAM_SLOT1 / NB_LOWER_TOP_OF_DRAM2 / NB_UPPER_TOP_OF_DRAM2 hold?
   Working reference board reads SLOT1=0x80000000, LOWER=0x80000001, UPPER=0x00000004.
3. What do GCMC_VM_NB_MMIOBASE (ref: 0x8000), GCMC_VM_NB_MMIOLIMIT (ref: 0xffff) and
   GCMC_VM_NB_PCI_CTRL (ref: 0x800000) mean, and what units are 0x8000/0xffff in?
   Our board has all three at zero.
4. Any other register in register-diff.txt that could plausibly stall the GC L2-to-memory
   fetch path (e.g. GCVM_L2_PROTECTION_FAULT_MM_CNTL3/4 = 0 vs 0xffffffff,
   GCVM_L2_CONTEXT1_IDENTITY_APERTURE_LOW = 0 vs 0xffffffff)? Rank by likelihood.

Deliverable: a ranked list of registers with recommended values and the exact reasoning
from the header definitions. No board access needed — pure header + data analysis.
