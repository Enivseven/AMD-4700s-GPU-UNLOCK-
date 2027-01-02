# Kernel journal reader for short supervised sessions

The Python reader uses libsystemd and the current boot ID. It needs permission to read the kernel journal. Supply a cursor from a current kernel entry, without a trailing newline. The anchor must still exist. Each call seeks again, confirms the exact cursor and returns the subsequent kernel messages. The reader stops on a missing cursor, invalid text, oversized messages or an oversized window. Use it from one thread and close it in a finally block.

The game supervisor first checks the full monitored history and the session against journalctl. During play it reads the entire session on each check, requires the previous window as an exact prefix, scans for stop markers and verifies the kernel progress counters. It writes the preparation record synchronously and checks the window and counters again before each permit. A closing journalctl capture independently verifies the hashes of all checked prefixes and the recorded fence sequence. A cursor failure stops the run. The reader alone cannot authorize a GPU job.

Journal records can lag, so the separate counters and fence checks remain essential. No kernel messages or cursors are included here.
