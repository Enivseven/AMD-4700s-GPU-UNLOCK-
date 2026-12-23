# Full ABL SVC #0x28 call census

Date: 2026-12-14

## Method

Scanned the complete extracted ABL0–ABL4 bodies for halfword-aligned Thumb encoding `28 df` (`svc #0x28`). The reproducible scanner is `scripts/scan_abl_svc28_candidates.py`; its raw candidate rows, including bytes around each match, are in `logs/abl/abl-svc28-census-all-stages.tsv`. The scanner is only a byte-level inventory. The identified code sites were cross-checked against the existing Thumb-seeded Ghidra instruction listing for 4700S C0A ABL1 and the previously audited ABL4 code.

The nine ABL1 firmware bodies (4700S C03/C06/C07/C08/C09/C0A and BC-250 P2/P3/P5) have seven aligned service calls each. ABL2 and ABL3 have none. The complete ABL4 bodies available for both platforms (C0A and P5) each have two. This yields 67 sites across the unique stage/build inputs; duplicate C0A/P5 ABL1 extractions in the two input directories account for the scanner's 81 output rows.

## Message IDs and evidence

| ABL stage / function | `r0` message ID | Label or behavior evidence |
|---|---:|---|
| ABL1 `GnbSmuGetMemFreqOfDfPstateCAR` | `0x0a` | Adjacent firmware strings name `PSPSMC_MSG_QueryMemFreqOfDfPstate`; the call's status is checked before logging the result. |
| ABL1 `GnbSmuGetNumOfDfPstatesCAR` | `0x08` | Adjacent strings name `PSPSMC_MSG_QueryNumberOfDfPstates`. |
| ABL1 `GnbSmuInitAblCAR` | `0x09` | The return log at the call's error path is `PSPSMC_MSG_ConfigSocRail returns ...`. |
| ABL1 `GnbSmuInitAblCAR` | `0x0e` | The return log at `base + 0x44` is `PSPSMC_MSG_SetupFclkPll returns ...`. |
| ABL1 `GnbSmuInitAblCAR` | `0x0f` | The return log at `base + 0x88` is `PSPSMC_MSG_SetupUclkPll returns ...`. |
| ABL1 `GnbSmuRequestChangeGfxModeCAR` | `0x0b` | Function and message strings explicitly name `PSPSMC_MSG_ChangeGfxMode`; the direct caller supplies argument zero. |
| ABL1 `GnbSmuRequestModeSwitchCAR` | `0x0c` | Function and message strings explicitly name `PSPSMC_MSG_RequestModeSwitch`; the observed caller supplies argument zero. |
| ABL4 memory-init path | `0x07` | `GnbSmuPStateChangeCAR` and `PSPSMC_MSG_SwitchToStartupDfPstate` strings; return status is tested. |
| ABL4 memory-init path | `0x0d` | `GnbSmuSwitchToMemTrainingPstateCAR` and `PSPSMC_MSG_RequestMemoryTraining` strings; return status is tested. |

For C0A ABL1, the first five calls are at runtime addresses `0x5c5cc`, `0x5c67c`, `0x5c792`, `0x5c868`, and `0x5c89a`; the previously known graphics calls are at `0x5c9cc` and `0x5ca64`. The five earlier calls are all genuine instruction sites: each loads an immediate into `r0`, prepares `r1` and a result pointer in `r2`, executes `svc #0x28`, and checks the returned status. Their corresponding body offsets and surrounding bytes are in the TSV. The two ABL4 calls and their register setup are independently documented in `abl4-pspsmc-memory-requests.md`.

## Interpretation and limits

This confirms that ABL uses SVC `0x28` as a generic PSP-mediated SMU-message interface for rail, clock, memory-state and graphics-mode requests. It is not a GPU-only switch. The service calls execute in early initialization code and are present in both 4700S and BC-250 ABLs, so their mere presence does not explain the platform difference.

The census does **not** locate the receiver for SVC `0x28`, show that any request succeeds on a 4700S, or prove that hidden PSP/ROM service code performs the missing BC PMFW handshake. Nor does it show that ABL itself writes local PMFW addresses `0x0100b00c`/`0x0100b034`; the separate BC handshake routine is in the Xtensa SMU firmware. The TOS dispatcher trace remains a different observed service context and cannot be generalized to this ABL path.

No SVC was invoked, no hardware state was read, and no register, firmware or system setting was changed.
