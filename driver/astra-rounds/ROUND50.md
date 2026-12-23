# Round 50 · MP0 and MP1 visibility

[Read-only sampler](round50-read.py) · [Warm measurements](round50-warm.txt) · [Round 49 probe](round49-run.log) · [PSP entries](round46-directory.tsv)

The boot ID remained b3d57298-22c6-43ef-be0f-ccf0cd2c41e0. No fresh baseline yet. In three samples with 13fd unbound, PCI command 3 and D0, memory size read 0x100, framebuffer and MP0 messages 33 and 64 read all ones, and MP1 messages 82 and 90 read 0 and 1. No mailbox command, module reload, reboot or firmware write in this round.

At base 0x16000 dwords, mp_11_0_8_offset.h maps MP1 messages 82 and 90 at +0x292 and +0x29a to BAR5 bytes 0x58a48 and 0x58a68. Those addresses and the two sampled MP0 words share a 4 KiB page. A failed mapping of that entire page cannot explain the pattern. Passive values can be stale. They do not prove a running SMU or identify why MP0 returned all ones.

## Cross-boot evidence

The research archive logs/status-before-combined-c03-test.md lines 245–249 ties the Dec 5 MP0 33 value 0x80000000 to BIOS date 05/28/2021 and a Dec 11 all-ones value to 04/08/2021. Driver startup differed. The archived logs/live-bios/c03-ready-mailbox-passive.json also shows MP0 33 all ones with readable MP1 values on boot 696fe0a5. The live DMI date is 04/08/2021. The raw archived C03 and physical stock AGESA markers end in 210407 and 210526 respectively. Dates alone cannot identify the active image or establish causality.

The Round 46 primary directory comparison merits renewed attention for PSP readiness specifically. C03 lacks types 2 and 0x28 present on physical stock. Neither a read of message 33 nor directory presence establishes a ready graphics service on message 64. No image replacement is justified by this correlation.

## Next measurement

After a physical cold boot confirm a changed boot ID, log any automatic 13fd probe, and run the sampler before manual initialization. Label a capture after an automatic discovery failure as post-probe. If MP1 is readable and MP0 already reads all ones, prioritize the firmware identity and MP0 visibility branch. If 33 or 64 is readable, retain the exact values and timing to compare against the warm trace. Stop if the device is bound or the sampler rejects the PCI state.
