# Passive 4700S queue diagnostics

This incremental patch targets the round 408 driver source. It leaves the original progress parameter intact. It does not set clocks, alter timeouts, trigger resets or submit jobs. The diagnostic module was built offline and has not run on the board.

The read-only prime_events471 parameter uses the existing authorization check. Each queue reports six decimal fields in order.

| Field | Meaning |
|---|---|
| ready | Snapshot when the queue is published. Bit 0 marks the snapshot, bit 1 indicates MAX_SCHEDULE_TIMEOUT, bit 2 indicates a completion IRQ reference, and bit 3 indicates a VM fault IRQ reference. These are software flags. |
| commit | Count after the ring commit routine returns on the tracked user VM path. This is a host event. |
| eop | Matching end-of-pipe interrupt handler entries. |
| fallback | Fence fallback timer callback entries, whether or not progress followed. |
| signal | Successful returns from dma_fence_signal for ring fences. |
| signal_error | Nonzero returns from dma_fence_signal. |

Sample counters independently and compare deltas over time. Take an idle baseline after setup. More than one hardware fence can be associated with a job, and an interrupt can process multiple fences. A single sample is not an atomic snapshot across counters or files. Signal success does not establish that the userspace client ran, copied data or verified it. Check the client milestones separately.

The observer and guard are integration sources for the existing local test layout. They require the board-specific sensors and the existing remote witness helper. The observer targets 25 ms between samples while a Vulkan phase is active and 200 ms otherwise. Remote acknowledgement and host scheduling can increase the actual interval. Measure it from monotonic timestamps. The decoder and log fixture tests read the previous five local kernel journals and assume they contain the native queue startup marker.

No clock increase or automatic replay is part of these tools. A diagnostic result needs a matching driver build, ready flags, an idle baseline, successful independent output verification, and the final idle sample.
