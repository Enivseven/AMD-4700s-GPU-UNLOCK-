# Runtime C03 SMU Wake & Donor Firmware (`smu-wake/`)

Opens the volatile C03 secure SMN gate at runtime (no SMU/PSP firmware flash needed), runs the wake handshake, programs fabric credits, and provides the donor firmware tables needed by `amdgpu`.

## Files

| File | Description |
|---|---|
| `wake_credits_driver.py` | Verified runtime wake sequence (`Q3 0x1B [3]`, `0x0900B00C/0x0900B034` handshake, golden TSC, credit loop `0..15`). |
| `wake_prediscovery.py` | Earlier pre-discovery wake helper. |
| `scripts/run_c03_runtime_unlock.py` | `C03VolatileUnlocker` that opens the volatile C03 SMN gate. |
| `bc250_smu/` | SMU mailbox transport & queue primitives Python package. |
| `ip_discovery.bin` | Donor IP discovery table installed to `/lib/firmware/amdgpu/ip_discovery.bin`. |
| `cyan_skillfish_gpu_info.bin` | Donor GPU info table installed to `/lib/firmware/amdgpu/cyan_skillfish_gpu_info.bin`. |
| `run.sh` | Portable wrapper: runs `wake_credits_driver.py`, installs donor firmware files, and optionally loads `AMDGPU_MODULE=/path/to/amdgpu.ko`. |
| `exploit-wrapper.sh` | Convenience wrapper invoking `run.sh`. |
| `probe.sh` | Quick userspace `/dev/dri/renderD129` + `vulkaninfo` + `clinfo` probe (for future Stage 5 testing). |

## Usage

On a **fresh boot** after Stage 1 (C03 256 MiB UMA + `1002:13fd` BIOS):

```bash
# Wake + install donor firmware only:
./smu-wake/run.sh

# Or wake + install firmware + load a built patched amdgpu.ko:
AMDGPU_MODULE=/path/to/amdgpu.ko ./smu-wake/run.sh
```

## Safety Warning

- **Never probe unverified SMN addresses with `sec_smn_read32`.**
  - `0x0113bxxx` is Xtensa-local addressing (returns `0`).
  - Unmapped `0x0913b10c` **wedges SMU Queue 3** until a cold power cycle.
- All hardcoded passwords and personal home paths have been removed from these scripts. `run.sh` calls `sudo -v` interactively.
