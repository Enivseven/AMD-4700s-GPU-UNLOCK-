# Buffer-only texture experiment

These files document the controlled Round 233 comparison. The Mesa 26.0.3 lab patch replaces the earlier linear patches and was used with the project's private driver changes. Keep this build isolated. Its zero-valued fallback intentionally breaks unsupported sampling cases. The diagnostic shader logging option emits machine code and should stay off outside controlled tests.

The Vulkan client uses the included GLSL shaders compiled as C arrays named vert and frag. It waits at PIPELINE_READY. The local supervisor compared the compiled graphics shaders against the setup binaries, inspected their decoded instructions and checked cooling and kernel health before releasing the client. The client alone does not enforce those checks. The eight angle codes were 0, 5, 10, 15, 20, 25, 30 and 31. Codes 30 and 31 reverse face order at angles 0 and 1.

See the [hardware results](../../docs/COMPUTE_REPEAT.md#rounds-232-and-233-textured-frames-on-the-4700s). This is research source, unsuitable as a system-wide driver.
