# Optional vkQuake console filter

This GPL-2.0-or-later patch targets [vkQuake 1.13.1](https://github.com/Novum/vkQuake/tree/9060acb7cc5198c261b245603149ad5459f4ee0c). It applies alongside the [console batching patch](../vkquake316/). No game data or engine binary is included.

With the experimental `-pointconsole` option, vkQuake requests nearest filtering for its console background at image registration. This can make the background appear sharper or more pixelated. Other pictures and level textures use the original filter selection. Without this option, the code leaves the flags unchanged.

This is a candidate for comparison. Reference rendering was checked on a BC-250. All 4700S checks here were recording-only. There is no evidence yet of successful native vkQuake execution on the 4700S.
