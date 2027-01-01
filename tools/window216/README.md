# Windowed Vulkan depth check

This source corresponds to the successful Round 216 run. It draws directly into an XCB swapchain with a D32 depth attachment. Fragment colors come from a storage buffer. It does not use a sampled image. The test captures the X11 window after each presentation, converts BGRX to RGBA with alpha set to 255 and writes raw bytes to stdout.

Build with `bash build.sh` using Vulkan and XCB development headers, glslang and SPIRV-Tools. The original 128 × 96 reference came from earlier depth-tested offscreen poses. Run `python3 verify.py prepare` to create the eight pose bytes. Verify a saved capture using `python3 verify.py out.rgba`.

The application takes the device selector `4700s` or `bc250` and reads pose bytes from stdin. Keep stderr separate from the binary stdout stream, including when using an X server wrapper. The test used a private 24-bit Xvfb screen, private RADV, software WSI with a buffer copy, no separate compute queue, per-frame waits and an external cooling and timeout monitor. The renderer does not supply these safeguards itself. Do not run during a faulted boot. The later texture experiment is excluded.

This is a correctness test. Frame pacing includes a deliberate delay before each capture. It does not measure FPS, test physical scanout or establish general game compatibility.
