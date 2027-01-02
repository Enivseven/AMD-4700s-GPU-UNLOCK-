# GFX1013 input attachment synchronization comparison

The incremental Mesa patch targets the private Round 347 tree. The experimental policy defaults to off. It adds scalar and L2 invalidation requests for graphics destination access masks expanded to include input attachment reads. Expanded masks can include broad memory reads, including during transfers. The patch also records two control words per eight-dword release or acquire packet. No address fields are logged.

The offline checker takes two recording logs in default and stronger order and a paired reference log. Run `python3 -I compare.py default.log stronger.log reference.log` on those existing logs. It selects the reference graphics window between the second and third completed fences. Only the selected recorded fields are compared. The experiment covers the padded 320×240 batched startup frame.

Mesa 26.0.3 radv_cs.c translates the L2 invalidation flag into both writeback and invalidate. In the generated amdgfxregs.h, G_490_GLV_INV, GL1_INV, GL2_INV and GL2_WB use bits 14, 15, 20 and 21. All four are set in 0x70f514. For the acquire packet, G_586_GLK_INV is bit 7 and G_586_SEQ starts at bit 16. The 0x10080 word requests scalar invalidation with sequence 1. This describes recorded packet requests. The checker cannot observe physical cache contents.
