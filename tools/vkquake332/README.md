# Reference-board water rendering experiment

The optional single.patch targets [vkQuake 1.13.1](https://github.com/Novum/vkQuake/tree/9060acb7cc5198c261b245603149ad5459f4ee0c). The engine changes are distributed under GPL-2.0-or-later with the upstream license included. No game data or binary is included.

With the new -singlewarpmip option, the game allocates only the top water texture level. It skips mip generation and transitions directly from the actual producer stage to fragment sampling. The default continues to allocate five levels. The reduced path may increase aliasing when water is minified.

The accompanying warp.patch is incremental against the private Round 288 RADV image allocation source. It opts into linear layout for a single-level, single-layer 512 × 512 RGBA8 water target with the observed usage flags. The existing bounded sampled-view checks still apply. The patch depends on the earlier experimental renderer and is not a standalone Mesa change.

The captured reference path used console batching, rasterized water, CPU lightmap updates, direct X11 presentation and a Vulkan graphics queue on the BC-250. The host still performs game simulation. The result covers the starting area of one level. The captured starting view may not show water. The experiment does not validate all water surfaces, underwater effects, other maps, or the 4700S graphics path.
