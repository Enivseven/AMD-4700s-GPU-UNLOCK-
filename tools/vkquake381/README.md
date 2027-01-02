# vkQuake level test

The incremental patch targets the Round 364 startup tree based on vkQuake 1.13.1. It assumes the earlier console batching and single warp mip changes. It contains no game data. Use a separate test configuration. The private 4700S driver still needs an external supervisor for every graphics submission.

* `-directlevel` suppresses loading-console frames until the client signs on. Use it only with an automatic map load, since a failed signon can leave the window blank.
* `-smallconsole` samples the 640×512 console background into a persistent 128×128 image. It leaves the console dimensions unchanged.
* `-tracklevel` logs the player position on each signed-on frame. The test-only options `-keytest379` and `-windowtest380` end the tracked run after 360 and 90 frames respectively. The former needs external XTest input. `-shortwalk` is the earlier twelve-frame scripted movement test.
* The SDL changes accept later SDL 2 minor versions and allow an offscreen software control. Both native tests used X11.

The level configuration selected e1m1 at 320×240, 15 FPS, no vsync, no sound, no network play, CPU lightmap updates and non-compute water warp. The private RADV library used the first-pair shader option and the Round 377 integer copy option. The wrapper waited for each fence and checked the driver progress counters before granting the next submission. The engine patch alone cannot provide these checks or initialize the device.
