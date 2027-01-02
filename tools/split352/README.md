# Separate geometry and pixel eligibility on GFX1013

This incremental patch targets the experimental Round 334 Mesa ac_cmdbuf.c. It defaults off. The selector checks the two test device IDs, GFX10 generation, GFX1013 family, a minimum of four good CUs per shader array, the explicit four-bit mask and the existing disabled late allocation policy. It only narrows the pixel mask. Other workloads may emit different geometry masks.

For the recorded startup, Mesa's generated G_00B01C_CU_EN and G_00B21C_CU_EN fields both occupy bits 15 through 0. The compute preamble separately selects the low pair on shader array zero of each of the two engines. Neither a programmed mask nor a completed draw identifies the physical CUs which executed each wave.

The offline checker accepts the default and split startup recordings, the two corresponding reference captures as text logs and the six-frame game log, in that order. It drops reference upload packet chunks before fence two while retaining interleaved draw and shader records. It compares selected fields, checks the game preamble, and rejects six modified records. The separate game audit verifies actual pixel bytes and kernel completion. Private logs, binaries and game content are excluded.
