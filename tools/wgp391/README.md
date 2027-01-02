# Single-WGP Vulkan compute test

The patch is relative to the Round 256 ac_cmdbuf.c linked into a private copy of the Round 296 driver. The scripts document the research workspace and depend on its pinned Round 350 test client, guard and kernel counters. Use of these scripts on a stock system is unsupported.

The selection is a two-digit decimal index 00 through 19. The tens digit selects the engine, and the units digit selects a pair in the contiguous 20-bit compute mask established in Round 134. Only that engine receives a nonzero mask. The shader does not record physical wave IDs. Mask selection, a numeric pass and physical occupancy are separate observations. The change does not isolate a graphics stage.
