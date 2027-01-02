# Private 13fd native progress counters

The incremental patch targets the experimental Round 294 amdgpu tree. It requires the existing native driver, authorization helper, fault latch, and VM precommit logging path. It is not a patch for stock Linux. The read-only module parameter is restricted to the same diagnostic owner or administrator as the private binding. It keeps two ring histories for a single board over a module lifetime. It stores no user addresses, client identities, ring pointers or DMA objects.

The version 1 line starts with a quarantine flag and count of other rings. For each of graphics and compute, the six integers give cumulative native VM precommits, cumulative precommits outside VMID 1, the last target, the last observed processed sequence and writeback, and a sample flag. The flag clears at precommit. A sequence of zero can be valid after wrap. A sample is a historical observation during fence processing and may be stale. It cannot certify hardware execution or completion of a particular user's work.

A reader must verify the boot and loaded build independently, use isolated windows and retain real API completion, output validation, and fault checks. The host checks exercise only the scalar logic under mock locks and registers. They perform no device access.

```sh
gcc -Wall -Werror -O2 -pthread -fsanitize=undefined -fsanitize-undefined-trap-on-error check.c -o check
python3 test.py
```

The host test includes the same counter implementation as the patch. The parser rejects malformed, mixed-ring, quarantined or unsettled samples. No throughput or stability claim follows from those tests.
