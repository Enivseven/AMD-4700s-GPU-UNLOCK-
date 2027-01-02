# Round 357 graphics and compute IB observations

The incremental patch uses the private Round 356 driver and its existing first graphics and compute rings. It adds a read-only parameter `prime_ib357` under the same authorization as the existing progress parameters. It neither requests additional register reads nor changes hardware commands.

The single producer for each ring resets staging before emitting the top-level IBs of a native user job. Each emitter records bits 27 through 24 of the control word immediately before passing it to the ring writer. Precommit publishes the per-ring summary under the existing progress lock. A new job resets any staging left by a canceled submission. This assumes one experimental native device, as do the existing private counters.

The first qualifying nonzero GFXHUB VMID fault to acquire that lock after quarantine freezes both latest summaries, the IRQ VMID and the fault status already sampled by the handler. This takes place before the general log rate limit. The fault status can be stale, absent, or coalesced. The snapshot can race later precommits. A command in the snapshot need not be the one that faulted.

## Reading saved data

Use `python3 -I decode.py < saved-line.txt` on a saved parameter line. The first field of each ring is the number of user precommits. The remaining fields give intended ID, expected and encoded IB counts, a bit mask of encoded IDs, target sequence, VM fence presence and sequence, progress sample presence and last processed sequence. Ignore the processed sequence when its sample flag is zero. Progress is the last software observation following that precommit, potentially older than the interrupt.

* An incomplete count leaves the comparison open. A different mask points to a discrepancy in the software observations.
* Consistent controls with another fault ID leave attribution open. This cannot verify ring memory, nested IBs, the VM actually used by a shader, or the causal relationship between an IRQ and the latest job.
* A matching VM-stage sequence only indicates observed fence progress. It does not validate translations.

## Offline checks

Pass the path to the patched amdgpu source directory as the sole argument to each script. No driver loading or GPU submissions are involved.

* `python3 -I test.py PATH` compiles the snapshot implementation with host stubs and checks the decoder.
* `python3 -I packets.py PATH` extracts both ring emitters, their VMID accessor and control flags. A stub collects dwords for synthetic combinations of graphics and compute, VMIDs, length boundaries, and flag branches. It checks control fields only. Other packet fields, flag labels, and hardware side effects are stubbed. The script also accepts the four preceding archived trees without tracking.
