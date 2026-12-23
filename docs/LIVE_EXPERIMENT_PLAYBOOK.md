# AMD 4700S C03 runtime-unlock live playbook

Status: **offline-complete, hardware-unproven.** This file is the intended order
of operations for the first authorized live experiment. It does **not** authorize
execution by itself and it never flashes firmware.

## Mandatory preconditions

1. Serial console or another out-of-band recovery view is attached and observed.
2. Physical reset/power-cut path is ready. If the SMU wedges, cold-cycle; do not
   blind-retry.
3. Stable known-good power. Do not run on a marginal PSU.
4. Existing BIOS/PCM backups are still present and verified.
5. The 4700S enumerates as `1002:13fd` and no other heavy GPU workload is running.
6. You accept that a wedged SMU may require a power cycle and that this is an
   experiment, not a guaranteed unlock.

## Stage 0 — dry run

```sh
sudo python3 scripts/run_c03_runtime_unlock.py
```

Expected: JSON plan, `mode=dry_run`, `flash_used=false`, confirmation string
shown. Resolve any mismatch before continuing.

## Stage 1 — loopback RPC proof

Purpose: prove ring takeover, transfer table, gate, code upload, hook, and RPC
result path, with no GPU register writes.

```sh
sudo python3 scripts/run_c03_runtime_unlock.py \
  --execute --confirm RUN-C03-VOLATILE-NOT-FLASHABLE \
  --payload-kind loopback --invoke-payload
```

Success criteria in JSON:

- `"loopback_verified"` step.
- RPC status is `1`.
- Result is `0xc03fa11`.
- Post-cleanup observed state shows the same key registers as preflight.

Abort if any verification fails; capture the full output before powering off.

## Stage 1b — SRAM execute proof (optional, highly recommended)

Between loopback and preconfig. Proves 0x12100 actually executes and writes to
SMU SRAM scratch; it performs no GPU MMIO.

```sh
sudo python3 scripts/run_c03_runtime_unlock.py \
  --execute --confirm RUN-C03-VOLATILE-NOT-FLASHABLE \
  --payload-kind magic_return --invoke-payload
```

Success: `"magic_return_verified"`, RPC status `1`, result `0x05ec01a2`.
Failure of loopback but success here, or vice versa, narrows the fault domain
ring/DMA vs execution.

## Stage 2 — native preconfiguration without third helper

Purpose: call C03's own stock prep helpers through RPC. This still performs no
custom GPU wake sequence.

```sh
sudo python3 scripts/run_c03_runtime_unlock.py \
  --execute --confirm RUN-C03-VOLATILE-NOT-FLASHABLE \
  --payload-kind preconfig
```

Success criteria: both `native_preconfig_first` and `native_preconfig_second`
steps report mailbox status `1`, and post-cleanup state matches expectations.

If either call rejects or hangs, stop and cold-cycle. Do not escalate to stage 3
until both stock helpers complete repeatedly.

## Stage 3 — optional third helper

Leave this out until there is a deliberate operand choice. The third helper's
automatic C03 operand source is not proven, and a bad value is worse than none.
When ready, it must be explicit:

```sh
sudo python3 scripts/run_c03_runtime_unlock.py \
  --execute --confirm RUN-C03-VOLATILE-NOT-FLASHABLE \
  --payload-kind preconfig \
  --invoke-third-helper --third-value 0xVALUE
```

Do not use this stage merely because the first two worked.

## Stage 4 — host-side credit loop (disabled)

Do not run this stage. The current runner does not restore the 48 indexed
credit-register values after writing them, and read-back success alone does not
prove that the operation is reversible. The `--host-credit-loop` execution path
now fails closed before opening the PCI mailbox. Re-enable only after a
board-specific mapping is established and a complete capture/restore path is
implemented and reviewed. No instruction here authorizes testing on the
working BC-250.

The `wake` payload invocation is also blocked in the runner because it changes
the timing/request state, post-ack registers, a sideband flag, and the GTS pair
without restoring them. The 4700S handshake and payload remain offline
artifacts, not runnable procedures.

## After any stage

Cold-cycle before booting a normal desktop session. Compare `lspci -nnk`,
`dmesg | grep -i amdgpu`, and any displayed behavior against the pre-test
snapshot. A successful loopback does **not** imply working CUs; it proves the
runtime primitive only.

## Hard prohibitions

- Do not flash.
- Do not write persistent BIOS/PCM state.
- Do not repeat a failed stage without new evidence.
- Do not use the working BC-250 for these C03-specific commands.
