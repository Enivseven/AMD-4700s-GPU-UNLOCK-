# VM setup and job fence observations

This incremental kernel patch is for the private R317 tree. It preserves the previous progress output. The new read-only prime_stages341 parameter reports the most recent precommit on each monitored ring, with fields in the following order.

| Field | Meaning |
|---|---|
| pre | Number of precommits |
| vmid | Software VMID for this job |
| has_vm | The job retained an initialized VM-stage fence in the same fence context |
| vm | VM-stage sequence, possibly zero after wrap |
| target | Final job sequence |
| processed | Last sampled fence processor sequence |
| written | Last sampled writeback sequence |
| sampled | Progress was sampled after recording this target |

A VM-stage fence can also cover other setup work. Its sequence alone does not establish a valid translation or completed draw. The processor sample precedes callback delivery. File holds count entries on the deferred-release list and are sampled separately under its lock. Several entries can refer to one file. This is neither a module reference count nor permission to unload anything.

The reader compares progress records before and after the detail snapshot and rejects inconsistent ring values. These are passive observations. The driver retains its existing scheduling, quarantine, wait and release policies.

## Host checks

Run in this directory without GPU access.

```sh
cc -pthread -O2 -Wall -Werror check.c -o check
./check >original 2>fixture
python3 -I test.py
```

The counter test uses extracted kernel functions and host stubs. The separate holds.py harness takes the path to the patched amdgpu source directory. It extracts the actual deferred-release functions and exercises them with simulated callbacks and file references.
