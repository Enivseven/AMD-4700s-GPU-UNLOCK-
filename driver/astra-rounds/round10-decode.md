# Round 10 · GC 10.1 GL2 register decode

> Round 11 correction. The operator confirmed that the apparent zero GL2C window came from truncated output. Configuration replay is retired.

## Address reconciliation

The values below come from the eight archived 4700S index-0 timeout dumps in rounds 4–8. All eight agree throughout the selected windows. The [last archived dump](round8-20261221-013604-bank0.log) was captured after a failed PRIME. The operator supplied a compressed reference sequence and reported zeros in round 9. There is no matched raw round 9 pair here. These are candidate alignments, not a claim that the two boards were read at identical phases or indices.

Segment 1 offsets in the header and driver log are DWORD indices. For an address relative to the beginning of GL2C, add 4 × (index − 0x2e00) bytes. For a BAR byte address use 4 × (GC segment 1 DWORD base + index). On the archived profile base 0xa000, the first word is at BAR offset 0x33800. A label 2e04 used as a byte increment from 2e00 maps to DWORD 2e01, while literal DWORD 2e04 is ADDR_MATCH_SIZE. Neither one consistent byte stride nor a literal DWORD interpretation fits the entire supplied list.

| Reported label | Value | Candidate DWORD | Byte delta | Identification |
|---|---|---|---|---|
| 2e00 | f35fff7f | 2e00 | +00 | CTRL |
| 2e04 | 9402002f | 2e01 | +04 | CTRL2 |
| 2e0c | ffffffcf | 2e03 | +0c | ADDR_MATCH_MASK |
| 2e10 | 7 | 2e04 | +10 | ADDR_MATCH_SIZE |
| 2e14 | 10 | 2e05 | +14 | WBINVL2.DONE |
| 2e18 | 42108421 | 2e07 | +1c | CM_CTRL0. The literal +18 byte location is SOFT_RESET. |
| 2e20 | 180f1008 | 2e08 | +20 | CM_CTRL1 |
| 2e28 | 00010000 | 2e0a | +28 | MDC_PF_FLAG_CTRL |
| 2e2c | 00000188 | 2e0c | +30 | CTRL3. The literal +2c byte location is CM_CTRL2. |
| 2e30 block | ffffffcf / 7 / 2 | 2e21 / 22 / 24 | +84 / 88 / 90 | GL2A match and return policy |
| 2e30 block | 21302130 ×3 | 2e25 / 26 | +94 / 98 | Only two steering words corroborated. Third value unresolved. |

## Scope and dependencies

[AMD PAL](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L1041-L1068) describes GL2A and GL2C as global performance blocks with multiple instances. Their counter indices are global to the chip, independent of SE/SA. This does not specify the banking of each configuration register. The GC offset and mask headers lack such annotations. The test treats GL2C words as candidate slice-local views and GL2A words as candidate arbiter-local views. Pipe steering names encode all four quadrants, so mode 3 handles the pair once at index 0. Identical readbacks can reflect shared storage, broadcast setup, ignored index selection or identical defaults. An unknown reference index cannot establish uniformity. Earlier GRBM_GFX_INDEX readback was zero even with nonzero selections.

**No mandatory request-acceptance sequence is specified here.** Check HALT_FOR_RESET, CYCLE and valid register access first. IO_CHANNEL_ENABLE is the closest named control. CTRL/FIFO encodings, match parameters and steering follow in diagnostic priority. WBINVL2.DONE and STATUS are observations. The Cyan golden table in gfx_v10_0.c lines 3603–3609 sets both steering words under mask 0x77707770, both match masks, CTRL2 under 0xfc02002f and CTRL3 under 0x2188, plus a clock bit. soc15.c lines 483–491 preserve unmasked bits. A full reference replay goes beyond that table. The other reference values largely match generic defaults. The patch excludes CTRL3 scratch and clock override and preserves the steering fields outside the Cyan mask.

Sources in the target tree are gc_10_1_0_offset.h lines 8131–8184, gc_10_1_0_sh_mask.h lines 29759–29990 and gc_10_1_0_default.h lines 4089–4115. Each field below is extracted from the archived words. Multi-bit values are raw codes. Field names describe the controlled function, but the headers do not define every encoding, timing unit or access type. The log-buffer counters at 2e0d–2e13 are outside the replay.

## Decoded fields

### 0x2e00 · GL2C_CTRL

Archived `0xf35fff7f` · generic default `0xf35fff7f`

Cache sizing, throughput rate, writeback headroom, FIFO capacities, metadata priority, hashing and hit-queue policy. The whole reference word equals the generic default. A zero word deserves an accessibility check before interpreting its size codes.

| Field | Bits | Raw value |
|---|---:|---:|
| `CACHE_SIZE` | 1:0 | 0x3 |
| `RATE` | 3:2 | 0x3 |
| `WRITEBACK_MARGIN` | 7:4 | 0x7 |
| `METADATA_LATENCY_FIFO_SIZE` | 11:8 | 0xf |
| `SRC_FIFO_SIZE` | 15:12 | 0xf |
| `LATENCY_FIFO_SIZE` | 19:16 | 0xf |
| `METADATA_TO_HI_PRIORITY` | 20 | 0x1 |
| `LINEAR_SET_HASH` | 21 | 0x0 |
| `FORCE_HIT_QUEUE_POP` | 23:22 | 0x1 |
| `MDC_SIZE` | 25:24 | 0x3 |
| `METADATA_TO_HIT_QUEUE` | 26 | 0x0 |
| `IGNORE_FULLY_WRITTEN` | 27 | 0x0 |
| `MDC_SIDEBAND_FIFO_SIZE` | 31:28 | 0xf |

### 0x2e01 · GL2C_CTRL2

Archived `0x9402002f` · generic default `0x1402002f`

Probe queue, address comparison, fill sizing, hit-under-miss, read-only path, global cache request arbitration, writeback completion and metadata prefetch policy. The only change from the header default is bit 31 in the three-bit MDC_PF_DISABLE field. Its value 4 is not a general L2 disable. FORCE_MDC_INV is a possible action field, so the patch skips this slice when asserted.

| Field | Bits | Raw value |
|---|---:|---:|
| `PROBE_FIFO_SIZE` | 3:0 | 0xf |
| `ADDR_MATCH_DISABLE` | 4 | 0x0 |
| `FILL_SIZE_32` | 5 | 0x1 |
| `RB_TO_HI_PRIORITY` | 6 | 0x0 |
| `HIT_UNDER_MISS_DISABLE` | 7 | 0x0 |
| `RO_DISABLE` | 8 | 0x0 |
| `FORCE_MDC_INV` | 9 | 0x0 |
| `GCR_ARB_CTRL` | 12:10 | 0x0 |
| `GCR_ALL_SET` | 13 | 0x0 |
| `MDC_PF_BLOCK` | 15:14 | 0x0 |
| `MDC_PF_MAX_SIZE` | 16 | 0x0 |
| `FILL_SIZE_64` | 17 | 0x1 |
| `USE_EA_EARLYWRRET_ON_WRITEBACK` | 18 | 0x0 |
| `WRITEBACK_ALL_WAIT_FOR_ALL_EA_WRITE_COMPLETE` | 19 | 0x0 |
| `METADATA_VOLATILE_EN` | 20 | 0x0 |
| `RB_VOLATILE_EN` | 21 | 0x0 |
| `PROBE_UNSHARED_EN` | 22 | 0x0 |
| `MAX_MIN_CTRL` | 24:23 | 0x0 |
| `MDC_PF_LINEAR_METADATA` | 25 | 0x0 |
| `MDC_UC_TO_C_RO_EN` | 26 | 0x1 |
| `MDC_PF_MIN_PAGE_SIZE` | 28:27 | 0x2 |
| `MDC_PF_DISABLE` | 31:29 | 0x4 |

### 0x2e02 · GL2C_STATUS

Archived `0x00000000` · generic default `0x00000000`

Diagnostic flags for noncacheable floating-point atomics and compressed accesses. Read only in this test.

| Field | Bits | Raw value |
|---|---:|---:|
| `NONCACHEABLE_FLOAT_ATOMIC` | 0 | 0x0 |
| `BC_COMPRESSED_WRITE_ATOMIC` | 1 | 0x0 |
| `COMPRESSED_GEN1_INVALID_SIZE` | 2 | 0x0 |
| `COMPRESSED_GEN0` | 3 | 0x0 |

### 0x2e03 · GL2C_ADDR_MATCH_MASK

Archived `0xffffffcf` · generic default `0xffffffff`

Address comparison mask. Bits 4 and 5 are clear. A mask alone gives neither the address units nor the cache destination.

| Field | Bits | Raw value |
|---|---:|---:|
| `ADDR_MASK` | 31:0 | 0xffffffcf |

### 0x2e04 · GL2C_ADDR_MATCH_SIZE

Archived `0x00000007` · generic default `0x00000007`

Maximum comparison count code. No count-minus-one convention is documented here.

| Field | Bits | Raw value |
|---|---:|---:|
| `MAX_COUNT` | 2:0 | 0x7 |

### 0x2e05 · GL2C_WBINVL2

Archived `0x00000010` · generic default `0x00000010`

Writeback/invalidate completion indication. DONE=1 is an observation. Never replay as a command.

| Field | Bits | Raw value |
|---|---:|---:|
| `DONE` | 4 | 0x1 |

### 0x2e06 · GL2C_SOFT_RESET

Archived `0x00000000` · generic default `0x00000000`

HALT_FOR_RESET is a direct reason to investigate reset sequencing when set. The test skips that slice and never writes reset.

| Field | Bits | Raw value |
|---|---:|---:|
| `HALT_FOR_RESET` | 0 | 0x0 |

### 0x2e07 · GL2C_CM_CTRL0

Archived `0x42108421` · generic default `0x42108421`

Hash mask for the CM logic. The header does not describe the hash function.

| Field | Bits | Raw value |
|---|---:|---:|
| `HASH_MASK` | 31:0 | 0x42108421 |

### 0x2e08 · GL2C_CM_CTRL1

Archived `0x180f1008` · generic default `0x180f1008`

Additional hash bits, burst timing, RVF sizing, coherency, arbitration, compression policies and filtering. The word equals the generic default.

| Field | Bits | Raw value |
|---|---:|---:|
| `HASH_MASK` | 3:0 | 0x8 |
| `BURST_TIMER` | 15:8 | 0x10 |
| `RVF_SIZE` | 19:16 | 0xf |
| `WRITE_COH_MODE` | 24:23 | 0x0 |
| `MDC_ARB_MODE` | 25 | 0x0 |
| `READ_REQ_ONLY` | 26 | 0x0 |
| `COMP_TO_CONSTANT_EN` | 27 | 0x1 |
| `COMP_TO_SINGLE_EN` | 28 | 0x1 |
| `BURST_MODE` | 29 | 0x0 |
| `UNCOMP_READBACK_FILTER` | 30 | 0x0 |
| `WAIT_ATOMIC_RECOMP_WRITE` | 31 | 0x0 |

### 0x2e09 · GL2C_CM_STALL

Archived `0x00000000` · generic default `0x00000000`

Queue stall word. No per-queue breakdown in this header. Observed only.

| Field | Bits | Raw value |
|---|---:|---:|
| `QUEUE` | 31:0 | 0x0 |

### 0x2e0a · GL2C_MDC_PF_FLAG_CTRL

Archived `0x00010000` · generic default `0x00010000`

Metadata prefetch flag timer. Timebase unspecified.

| Field | Bits | Raw value |
|---|---:|---:|
| `TIMER` | 31:0 | 0x10000 |

### 0x2e0b · GL2C_CM_CTRL2

Archived `0x00000000` · generic default `0x00000000`

Read burst timer. Observed only.

| Field | Bits | Raw value |
|---|---:|---:|
| `READ_BURST_TIMER` | 7:0 | 0x0 |

### 0x2e0c · GL2C_CTRL3

Archived `0x00000188` · generic default `0x000001a8`

Metadata cache policy, compression and atomic routing, priority classes, IO channel, bank hashing, clock override and scratch. Bit 8 enables the IO channel by name. This is the strongest named channel-enable candidate. Bit 5 differs from the generic default and is outside the Cyan golden write mask. No evidence makes it a prerequisite.

| Field | Bits | Raw value |
|---|---:|---:|
| `METADATA_MTYPE_COHERENCY` | 1:0 | 0x0 |
| `MDC_PF_COLOR_USE_REQ_METADATA` | 2 | 0x0 |
| `METADATA_NOFILL` | 3 | 0x1 |
| `METADATA_NEXT_CL_PREFETCH` | 4 | 0x0 |
| `COMPRESSED_ATOMICS_AVOID_EA_READ` | 5 | 0x0 |
| `HTILE_TO_HI_PRIORITY` | 6 | 0x0 |
| `UNCACHED_WRITE_ATOMIC_TO_UC_WRITE` | 7 | 0x1 |
| `IO_CHANNEL_ENABLE` | 8 | 0x1 |
| `FMASK_TO_HI_PRIORITY` | 9 | 0x0 |
| `DCC_CMASK_TO_HI_PRIORITY` | 10 | 0x0 |
| `BANK_LINEAR_HASH_ENABLE` | 11 | 0x0 |
| `COMP_TO_CONST_CAM_CHECK_ENABLE` | 12 | 0x0 |
| `FGCG_OVERRIDE` | 15 | 0x0 |
| `SCRATCH` | 31:16 | 0x0 |

### 0x2e20 · GL2A_ADDR_MATCH_CTRL

Archived `0x00000000` · generic default `0x00000000`

Arbiter address-match disable word. No documented per-bit mapping. Observed only.

| Field | Bits | Raw value |
|---|---:|---:|
| `DISABLE` | 31:0 | 0x0 |

### 0x2e21 · GL2A_ADDR_MATCH_MASK

Archived `0xffffffcf` · generic default `0xffffffff`

Arbiter address comparison mask. The Cyan table sets the same word for GL2A and GL2C.

| Field | Bits | Raw value |
|---|---:|---:|
| `ADDR_MASK` | 31:0 | 0xffffffcf |

### 0x2e22 · GL2A_ADDR_MATCH_SIZE

Archived `0x00000007` · generic default `0x00000007`

Arbiter maximum address comparison count code.

| Field | Bits | Raw value |
|---|---:|---:|
| `MAX_COUNT` | 2:0 | 0x7 |

### 0x2e23 · GL2A_PRIORITY_CTRL

Archived `0x00000000` · generic default `0x00000000`

Arbiter priority-disable word. No documented per-bit mapping. Observed only.

| Field | Bits | Raw value |
|---|---:|---:|
| `DISABLE` | 31:0 | 0x0 |

### 0x2e24 · GL2A_CTRL

Archived `0x00000002` · generic default `0x00000002`

Return arbitration timer reset value and burst retention. STAY_ON_BURST=1 selects burst retention.

| Field | Bits | Raw value |
|---|---:|---:|
| `RTN_ARB_TIMER_RESET_VALUE` | 0 | 0x0 |
| `STAY_ON_BURST` | 1 | 0x1 |

### 0x2e25 · GL2_PIPE_STEER_0

Archived `0x21302130` · generic default `0x32103210`

Routes pipes 0–3 in quadrants 0 and 1 to channel codes 0, 3, 1, 2. Cyan changes pipes 1–3.

| Field | Bits | Raw value |
|---|---:|---:|
| `PIPE_0_TO_CHAN_IN_Q0` | 2:0 | 0x0 |
| `PIPE_1_TO_CHAN_IN_Q0` | 6:4 | 0x3 |
| `PIPE_2_TO_CHAN_IN_Q0` | 10:8 | 0x1 |
| `PIPE_3_TO_CHAN_IN_Q0` | 14:12 | 0x2 |
| `PIPE_0_TO_CHAN_IN_Q1` | 18:16 | 0x0 |
| `PIPE_1_TO_CHAN_IN_Q1` | 22:20 | 0x3 |
| `PIPE_2_TO_CHAN_IN_Q1` | 26:24 | 0x1 |
| `PIPE_3_TO_CHAN_IN_Q1` | 30:28 | 0x2 |

### 0x2e26 · GL2_PIPE_STEER_1

Archived `0x21302130` · generic default `0x32103210`

Same routing for quadrants 2 and 3. No third steering register is defined at 0x2e27.

| Field | Bits | Raw value |
|---|---:|---:|
| `PIPE_0_TO_CHAN_IN_Q2` | 2:0 | 0x0 |
| `PIPE_1_TO_CHAN_IN_Q2` | 6:4 | 0x3 |
| `PIPE_2_TO_CHAN_IN_Q2` | 10:8 | 0x1 |
| `PIPE_3_TO_CHAN_IN_Q2` | 14:12 | 0x2 |
| `PIPE_0_TO_CHAN_IN_Q3` | 18:16 | 0x0 |
| `PIPE_1_TO_CHAN_IN_Q3` | 22:20 | 0x3 |
| `PIPE_2_TO_CHAN_IN_Q3` | 26:24 | 0x1 |
| `PIPE_3_TO_CHAN_IN_Q3` | 30:28 | 0x2 |
