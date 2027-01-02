# Ordered X11 presentation check

The SDL test library intercepts full-window XCB PutImage calls for the 192 × 144 test window. It copies the visible BGR bytes, forwards the request and waits for a reply on the presenting connection before the capture thread reads the window on its own connection. It compares all three color channels and ignores the X padding byte. The window must remain readable. This checks X11 window contents, not physical scanout or GPU fence completion.

The test is specific to the linear X11 path. It does not handle arbitrary window sizes, partial updates, shared memory or direct scanout. Other window uploads pass through. The fixed game clock advances by 50 ms each frame.

The controls and runner here are the BC-250 reference version only. The runner needs the existing private driver, shader digest allowlist, initialization profile, game, shared libraries and isolated X display. The 4700S used its existing six-frame controller with the same capture library and additional independent shader, pixel, temperature and kernel checks.

Run `python3 -I compare.py before.log ordered.log target.log` on existing paired reference traces and a six-frame target log. It checks recorded values only. Neither raw logs nor game binaries are included.
