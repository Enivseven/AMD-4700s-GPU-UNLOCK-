# ABL4 SVC 0x28 memory-state requests

Date: 2026-11-27

## Evidence from full decompressed ABL4 bodies

After correcting the earlier `$PS1` extraction truncation, the complete ABL4 bodies were extracted for 4700S C0A (87,984 bytes) and BC-250 P5 (92,096 bytes). Both contain two aligned Thumb `svc #0x28` call sequences in the CAR/GDDR6 memory-initialization path:

| Platform | Call RVA | `r0` message ID before SVC | Nearby ABL string evidence |
|---|---:|---:|---|
| 4700S C0A | `0x8d74` | `7` | `GnbSmuPStateChangeCAR`; `PSPSMC_MSG_SwitchToStartupDfPstate` |
| 4700S C0A | `0x8e10` | `0xd` | `GnbSmuSwitchToMemTrainingPstateCAR`; `PSPSMC_MSG_RequestMemoryTraining` |
| BC-250 P5 | `0x9598` | `7` | same function/message labels |
| BC-250 P5 | `0x9634` | `0xd` | same function/message labels |

For each call, preceding instructions set `r1` to the caller's argument and `r2` to a stack result buffer; the SVC return in `r0` is tested and a nonzero status takes an error-log path. These calls are distinct from ABL1's `r0=0x0b` `ChangeGfxMode` request and `r0=0x0c` mode-switch request, although they use the same SVC number. This shows the ABL firmware uses SVC `0x28` as a generic call site for several differently labeled PSP-SMU messages in the memory-init flow.

It does **not** identify the runtime SVC handler, prove that the corresponding SMU commands are accepted on either SKU, or prove anything about GPU power/enumeration. The captured trusted-OS dispatchers' low-ID rejection remains a separate context and cannot be treated as the ABL call handler. The 4700S and BC-250 ABL4 body hashes and extraction checks are in `extracted/psp/abl-all-full/manifest.json`; exact instructions can be reproduced with Capstone Thumb LE disassembly around the listed offsets. No service was invoked and no hardware or firmware was changed.

## Archive-wide check

A halfword-aligned search of each complete decompressed ABL4 for the Thumb encoding 28 df found exactly two sites per body. The six bytes immediately before every site are 07 20 21 46 01 aa or 0d 20 21 46 01 aa, loading the respective immediate into r0, copying r4 into r1 and forming the stack result pointer in r2.

| Image | Message 7 offset | Message 0xd offset |
|---|---:|---:|
| C03 | 0x8c60 | 0x8cfc |
| C06, C07, C08, board stock | 0x8c68 | 0x8d04 |
| C09 | 0x8cc8 | 0x8d64 |
| C0A | 0x8d74 | 0x8e10 |
| Robin1, Robin3 | 0x9428 | 0x94c4 |
| Robin5 | 0x9598 | 0x9634 |

This covers direct Thumb SVC 0x28 instructions in these bodies. Calls through another component or a different interface fall outside this check.
