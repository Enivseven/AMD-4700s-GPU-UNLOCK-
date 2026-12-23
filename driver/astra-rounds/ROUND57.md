# Round 57 · Native discovery and the exact P3 message table

The current 13fd function remains unbound on boot afdcb1f3. The [kernel log](round52-boot.log) places the MMIO size message at 18.075567 s and the invalid signature at 18.075775 s. The 208 µs interval is consistent with the wait loop exiting immediately. We lack a mailbox sample from inside this specific probe. Subsequent passive samples showed all ones.

## Why the wait can end immediately

The [loaded and installed build IDs match](round57-installed.txt). Fedora amdgpu at +0x9f7f7 reads register 0x16061 and +0x9f804–0x9f806 tests the sign bit. It loops when the sign bit is clear. Both 0xffffffff and 0x80000000 pass. The local source has the same behavior in amdgpu_discovery.c:277–339. The wait is advisory. Exhaustion still leads to the normal discovery read.

Native discovery is selected on this boot with discovery=-1. A memory size of 0x100 MiB implies offset 0x0fff0000 after subtracting 64 KiB. The older Dec 6 instrumented probe returned 64 bytes of 0xff there. That trace belongs to another boot. The signature rejection alone cannot recover today's bytes. An earlier firmware file override with discovery=2 used BC topology and bypassed this memory read entirely.

## Diagnostic build

[Incremental patch against the isolated Round 49 tree](round57.patch) · [Build directory](round57-build-dir.txt) · [Build log](round57-build.log) · [Polling tests](round57-test.py)

The new ipd_13fd_trace parameter defaults off. It applies only to the non-VF 1002:13fd native memory path. It counts and rejects all-ones mailbox readings during the same 2,000-iteration loop and records first, last, unavailable count and readiness. It samples scratch 7/11/12/13 before the native read, then reports its first four bytes and whether the entire buffer is 0xff. There are no added register writes. The existing native indexed read can write MM_INDEX selectors. The underlying Round 49 module includes prior experimental changes. This is a development build, separate from the installed module. No live reload was performed.

The extracted C polling loop passed seven synthetic tests. Cases include all ones with tracing off and on, valid response on poll 2000, transient all ones followed by zero and a ready response, immediate ready, and persistent zero with tracing off and on. These tests cover the wait behavior only.

| Future observation | Interpretation |
|---|---|
| All 2,000 polls unavailable and all_ff=1 | No evidence of usable MP0 or native TMR access across the window. Repeating the wait alone is unlikely to help. |
| Ready after unavailable samples and signature 07 14 21 28 | Timing is plausible. Require normal checksums and table validation before treating discovery as successful. |
| Readable ready word and all_ff=1 | Separate mailbox visibility from the indexed memory path. |
| Mixed or zero data and invalid signature | Check native table placement and firmware provisioning. A readable mailbox does not ensure a table exists. |
| Signature valid but PRIME later fails | Discovery is a separate issue. Compare the subsequent driver and firmware initialization stages. |

## Driver compatibility

[Queue matrix](round57-queues.tsv) · [Input hashes](round57-queues.txt) · [Offline comparison](round57-queues.py)

The archived P3 0.58.6.0 queue pointer array is at body +0x7a8c. P5 is +0x7a94 and C03 +0x7a44. All start queue 0 at +0x706c. Using the local parser, P3 and P5 each have 62 slots and C03 has 55. Names follow pm/swsmu/inc/pmfw_if/smu_v11_8_ppsmc.h:35–74. A matching Xtensa entry pattern establishes a plausible handler, without proving identical semantics or runtime availability.

Of 11 messages mapped by pm/swsmu/smu11/cyan_skillfish_ppt.c:69–81, the first seven have plausible handlers on all three. C03 has a null RequestGfxclk slot, and ForceGfxVid, UnforceGfxVid and GetEnabledSmuFeatures fall outside its queue 0 range. Both BC builds have all 11. P3 RequestActiveWgp and QueryActiveWgp point to +0x2b1d0 and +0x2b350. C03 has zero in both positions. Neither WGP command appears in the Linux Cyan message map.

A second all-ones value has a different origin. cyan_skillfish_get_enabled_mask at lines 566–574 fills the mask with 0xff in software. It cannot prove applied firmware features. cyan_skillfish_is_dpm_running at lines 360–372 calls smu_cmn_get_enabled_mask directly, which uses message 0x3d twice for low and high halves in smu_cmn.c:691–719 if the first succeeds. Failure returns false to the caller. In amdgpu_smu.c:1818–1828 that can log disabled DPM. These functions are reached later than discovery. A missing power-management handler cannot explain the current -22, and the lack of a WGP command in the Linux map weakens claims that normal Linux binding must request WGP activation this way.
