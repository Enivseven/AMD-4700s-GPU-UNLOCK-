# Direct copies of single-level R32_UINT textures

This patch targets the Round 285 version of radv_meta_copy.c in the private Mesa 26.0.3 tree. It requires the existing linear image layout and checked copy helper. RADV_CYAN_R32_UPLOAD376 defaults off. Eligible images have sampled and transfer destination usage, with optional transfer source usage for readback. The copy preserves all four bytes per texel and waits for DMA completion.

The BC-250 passed readback and a short vkQuake level test. The 4700S has not validated this change. The earlier driver hung the board twice during level tests.
