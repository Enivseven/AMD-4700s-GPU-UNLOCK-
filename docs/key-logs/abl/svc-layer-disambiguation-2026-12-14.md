# SVC 0x28 receiver: distinguish the TOS table from ABL services

Date: 2026-12-14. Static cross-image control-flow reconciliation.

## Evidence

1. ABL0's rebased C0A listing uses PSP SVC `0x02` while loading directory selectors `0x31`–`0x34`; the resolved ABL1 entry is then branched to. The same load pattern is present across the retained firmware generations. See `logs/abl/runtime-load-map-and-svc-context.md` and `disassembly/abl-bootstrap/rebased/abl0-c0a.instructions.tsv` around `0x542e2–0x54376`.
2. The extracted 4700S and BC-250 trusted-OS payloads have an analyzed dispatcher that returns unsupported status 9 for IDs below `0x51` on its ordinary route, and status `0x0e` in the examined restricted-context route. This includes both SVC `0x02` and `0x28`; see `logs/psp-trusted-os-4700s-svc28-dispatch.md`.
3. ABL0 must proceed past its SVC `0x02` directory-load calls for the observed static path to load and branch into ABL1. That path is inconsistent with treating the extracted TOS table as the single universal receiver for every ABL SVC in all contexts.

## Interpretation

The TOS `0x28` rejection is not dispositive evidence that ABL1's labeled `PSPSMC_MSG_ChangeGfxMode` request fails. At minimum, the boot flow has a service/context distinction: the ABL0 directory-load SVC calls are not explained by the visible TOS low-ID rejection. A ROM-resident PSP service, a context switch, or another dispatch layer remains possible. The exact receiver for ABL1's `0x28` request, its status and result semantics, and its route to the SMU are still unknown.

The 4800S external type-0x1 bootloader does not resolve this. Its vector at body offset `0x08` points to `0x294`, inside a cache-maintenance loop; the offline listing has no decoded SVC instructions or named graphics service. Its runtime mapping and ownership of the ABL service ABI are unproved. See `logs/psp-svc-dispatcher-cross-platform-check.md`.

## Consequence for GPU recovery

The evidence does not justify either of these conclusions: “TOS rejects `0x28`, so the 4700S graphics request cannot work,” or “ABL calls `ChangeGfxMode`, so the GPU is enabled.” The caller and message label establish an intended early request; only a target-specific handler trace or a captured service response can determine whether it is accepted and what mode zero does. The missing handler may reside in immutable PSP ROM, which is not present in the acquired SPI/update files. No safe firmware patch can be based on this unresolved SVC path alone.

No SVC was invoked, no hardware was accessed, and no firmware was modified.
