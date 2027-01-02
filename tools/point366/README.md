# Experimental RADV nearest filtering

This incremental patch targets the Round 359 private RADV tree based on Mesa 26.0.3. It depends on the earlier custom descriptor tags, bounds checks and texture lowering. It does not apply directly to stock Mesa.

The default is off. RADV_CYAN_POINT366 selects the optional shader compiler branch. Use a separate shader cache for each compiler variant. The branch handles uniform, single-level tagged RGBA8 textures with normalized repeat and nearest minification and magnification. Other samplers retain the general path.

Only the BC-250 executed the vkQuake comparisons. The 4700S recorded commands with submission disabled. This patch is experimental and does not resolve the reported graphics fault.
