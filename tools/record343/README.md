# vkQuake startup recording controls

These are separate diagnostics for the vkQuake 1.13.1 engine based on revision 9060acb7cc5198c261b245603149ad5459f4ee0c, with the earlier console batching and single warp mip changes. The engine patches follow the upstream GPL license. No assets, game executables or shader binaries are included.

The 4700S recording patch leaves staging commands unsent and terminates immediately after closing the first graphics command buffer. The process does not signal a substitute fence. It cannot play the game. The test checked the executable imports, withheld all private RADV permits and applied the additional x86-64 deny.c filter to the child process. The filter rejects the ordinary AMDGPU command submission ioctl and checks its behavior with an invalid file descriptor. This narrow filter is one independent check, not a general sandbox.

The BC-250 label patch is applied separately to a rendering build. The optional -consolepad appends 24 visible characters while retaining the actual device name. The experiment compared startup with and without -batchconsole for both labels. The controller captured one image and intentionally withheld further work.

Counts come from the driver draw trace, which includes an additional three-vertex draw compared with the earlier application trace. The comparison covers draw order, vertex counts, and vertex and fragment executable bytes. It does not compare resource contents, command packets, memory mappings or output pixels between GPUs.
