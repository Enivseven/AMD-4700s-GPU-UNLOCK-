# vkQuake console batching

This optional source patch targets [vkQuake 1.13.1](https://github.com/Novum/vkQuake/tree/9060acb7cc5198c261b245603149ad5459f4ee0c). It modifies the console renderer and adds a local batch of up to 256 visible glyphs. It keeps draw order, flushes before the separate input prompt and leaves other text paths alone. Distributed under GPL-2.0-or-later with the upstream license included. No engine binary or game data is included.

With a clean checkout of that revision, set `src` to the checkout directory. Run these commands from this tool directory.

```sh
git -C "$src" apply --check "$PWD/batch.patch"
git -C "$src" apply "$PWD/batch.patch"
work=$(mktemp -d)
python3 -I "$PWD/check.py" "$src" "$work"
```

Build vkQuake following the upstream instructions. The default path is unchanged. Add `-batchconsole` to opt in. The check extracts the patched C functions, substitutes a host vertex buffer and mock draw calls, then compares vertex bytes in 50 cases with GCC's undefined-behavior traps enabled. This check does not exercise Vulkan.

The reference comparison covered one 320 × 240 startup frame on each of llvmpipe and the BC-250. It does not establish a frame rate or demonstrate Quake on the 4700S GPU.
