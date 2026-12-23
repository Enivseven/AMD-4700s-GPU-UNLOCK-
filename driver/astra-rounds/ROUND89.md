# Round 89 · Isolated KIQ scratch trial

[Patch against Round 88](round89.patch) · [Build](round89-build.log) · [Mock tests](round89-tests.txt) · [Capture runner](round89-capture.sh)

Round 87 is the last measured graphics baseline. Round 88 remains built and unrun. The first KIQ trial uses a fresh boot because Round 87 failed to confirm CP idle. Run only one diagnostic per boot. The initial graphics firmware upload and PFP PRIME still establish the verified TCC window. No graphics unhalt, legacy RB0 activation, clear state, KCQ or KGQ mapping occurs in the new branch.

## Source decisions

- In the Round 89 gfx_v10_0.c, the 13fd block in gfx_v10_0_cp_resume at line 9784 returns before normal KIQ setup. Setting async_gfx_ring alone cannot select KIQ. The opt-in branch at 10523 precedes the graphics trial. The existing diagnostic ME control write at 8464 remains enabled.
- amdgpu_gfx.c lines 269–303 assign the KIQ to an available queue 0. MEC2 is possible. Use the allocated queue and unhalt only its owner. The 13fd compute enable helper normally invalidates the cache again. The diagnostic avoids that second invalidate and uses the existing disable helper on exit.
- The direct loader sets CPC VMID 0 with clamp 1, execution enabled and cache policy 0. Require control 0x10. Compare four nonzero entries on MEC1 and also MEC2 when it owns KIQ. Verify the firmware version address is restored. Require CPC IC operation 0x22 before and after unhalt.
- gfx10_kiq89_state at 9860 takes the SRBM mutex and selects the allocated bank. The precheck rejects active queues. The configured and running checks require VMID 0, the expected base, empty pointers and enabled matching doorbell. The KIQ callback table at 12940 uses gfx_v10_0_ring_test_ring at 4036. It writes the sentinel and submits one SET_UCONFIG_REG with NOP padding. The trial calls it once outside the selector lock.
- The stop helper at 9907 requests dequeue, bounds the wait and halts both MECs. An unconfirmed stop leaves TCC unchanged. Successful diagnostic completion deliberately returns -ECANCELED to stop probe. The runner exit code does not establish hardware success.

## Read the result

| Observation | Interpretation and next step |
|---|---|
| No kiq89 owner line | Inspect setup, PFP PRIME and direct-load errors first. |
| jt87 mismatch, CPC control mismatch or PRIME timeout | No KIQ submission. Check MEC image, base, readback and VM faults. |
| Configured or running check fails | Compare owner, HQD base, VMID, active, doorbell and CPC IC state. |
| Software WPTR advances, HQD WPTR stays zero | Check doorbell hit, offset, range and bank selection. |
| HQD WPTR advances and RPTR stays zero | Check CPC and CPF, pipe power, instruction pointers, fault and scheduler state. This can also be KIQ-specific. |
| RPTR moves but scratch stays at sentinel | Check packet execution and scratch visibility. |
| test=0 check=0 scratch=0xdeadbeef | KIQ executed a packet. Confirm clean stop, then test KCQ mapping and a compute ring separately. Shader execution is still unproven. |
| Stop unconfirmed | No more submissions this boot. |

The working board's live async setting was supplied by the user and was not independently sampled. This diagnostic cannot establish complete independence from shared front-end logic or prove a common cause from two timeouts.

## Hardware result on boot 51621259

[Capture](round89-run.log) · [Key lines](round89-check.txt) · [Module state](round89-state.txt)

PFP primed in 15 polls. The allocator assigned KIQ to MEC2 pipe 1 queue 0. CPC base control read 0x10. Both 224-word loaders wrote version 0x90. The MEC1 diagnostic selected four addresses successfully and restored 0x90, with zero matches. It exited before checking MEC2, issuing CPC PRIME, activating KIQ or submitting a packet. The idle guard passed and TCC restored to 0xffffff00. This result says nothing about KIQ execution.

The Round 89 sampling rule selected indices 223 through 220. In both installed Cyan images, the declared 224-dword section starts at byte 0x415b0, contains a $PS1 marker at word 4 and a 384-byte length at word 5. The structured region appears to occupy words 64 through 159. The four samples fell in the trailing region. The previous mock modeled all 224 words as readable and missed that distinction.

Round 90 keeps firmware and uploads unchanged. It measures the structured 96 words at their declared relative positions and also counts matches at a 64-word displacement. Only 96 direct matches per checked engine permit queue activation. An ordinary content mismatch permits a halted CPC cache measurement. An address or restoration error stops earlier.
