# ABL1 entry stub indirect target audit

Date: 2026-11-27

## Observation

The first 16 bytes of each extracted ABL1 body are identical in shape:

```asm
stmdb sp!, {r4,lr}
ldr   r2, [literal at 0x10]
blx   r2
ldmia sp!, {r4,pc}
```

The word at body offset `0x10` is a Thumb-tagged code pointer. It changes between some ABL builds. The pointer's numeric value is outside the corresponding extracted body's raw RVA range. A runtime-load-map analysis resolved it for all nine full ABL1 images. ABL0-derived mapping is platform/build-specific, rather than a generic community-loader assumption:

| ABL body | Full decompressed body size | word at `0x10` |
|---|---:|---:|
| 4700S C03 | 91,104 | `0x0005c69d` |
| 4700S C06 | 91,104 | `0x0005c69d` |
| 4700S C07 | 91,104 | `0x0005c69d` |
| 4700S C08 | 91,104 | `0x0005c69d` |
| 4700S C09 | 91,120 | `0x0005d709` |
| 4700S C0A | 91,120 | `0x0005d7b5` |
| BC-250 P2 | 94,608 | `0x0005ceb1` |
| BC-250 P3 | 94,608 | `0x0005ceb1` |
| BC-250 P5 | 94,624 | `0x0005e02d` |

ABL0 maps at `0x54100` in all nine sampled builds, but the ABL1–ABL4 destination changes: C03/C06/C07/C08 and BC-250 P2/P3 use code base `0x56100`; C09/C0A and BC-250 P5 use `0x57100`. All nine pointer values resolve to valid in-body Thumb prologues at RVAs `0x659c`, `0x6608`, `0x66b4`, `0x6db0`, and `0x6f2c` for the respective release groups. The complete build-by-build result is `logs/abl/abl-runtime-map-matrix.tsv`; the derivation and limits are in `runtime-load-map-and-svc-context.md`. This resolves each ABL1 target as code inside its stage, but does not identify it as an SVC handler. The indirect-call trampoline is not proof of an exception vector table.

## Significance and limits

The next static target is the pre-ABL SVC dispatch/transport and how it services `svc #0x28` from the GFX-mode helper. The trusted-OS callback/dispatcher is a separate path and does not establish that transport.

The complete raw bodies are preserved under `extracted/psp/abl-full/`; their per-body hashes are in `extracted/psp/abl-full/manifest.json`. The older `extracted/psp/abl-matrix/` and `disassembly/abl-c0a-vectors/` artifacts are truncated first-pass material and must not be used for whole-image negative claims. Reproduce the pointer table with:

```sh
python3 - <<'PY'
from pathlib import Path
import struct
for p in sorted(Path('extracted/psp/abl-full').glob('*.bin')):
    b = p.read_bytes()
    print(p.name, len(b), f'0x{struct.unpack_from("<I", b, 0x10)[0]:08x}')
PY
```

No firmware was changed, no live service was invoked, and no hardware was accessed.
