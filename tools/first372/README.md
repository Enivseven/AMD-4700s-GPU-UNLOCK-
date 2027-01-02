# First pair for pixel shaders

This opt-in experiment targets the Round 334 version of ac_cmdbuf.c in private Mesa 26.0.3. Apply it in place of the Round 351 split-mask change. With the four-bit SPI mask and late allocation disabled on the two Cyan test devices, RADV_CYAN_FIRST_PS372 selects 0x3 for pixel shaders. The existing geometry path also selected 0x3. Register settings show eligibility only.

One native 4700S startup capture passed. Two longer vkQuake tests hung the board. This build is unsafe for routine use.
