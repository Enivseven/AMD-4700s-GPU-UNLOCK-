# C03 BIOS Mod (256 MiB High UMA + PCI `1002:13fd`)

This directory contains the minimal, verified **7-byte BIOS modification** required on an AMD 4700S desktop kit (running official **C03** firmware) to:

1. Expose the integrated Cyan Skillfish RDNA1 GPU as PCI device **`1002:13fd`** instead of the dummy endpoint.
2. Enable **256 MiB high UMA** memory reservation with an updated APCB checksum.

## Files

| File | Description |
|---|---|
| `patch_c03_uma256.py` | Reproducible Python patcher. Checks input SHA-256 against official stock C03, applies the 7 exact bytes, and prints input/output SHA-256. |
| `C03-256MB-UMA-13fd.bin` | Clean 16 MiB image built directly from stock official C03 + the 7 bytes below. **Zero board-specific NVRAM** (`0x000000–0x01ffff` is 100% stock C03). |

## Checksums

| Image | Size | SHA-256 |
|---|---:|---|
| Official stock C03 (`C03`) | 16,777,216 B | `a64569287b437b798700c3d53376d0749e655dd6b4c12952c0fa9ec206b7a923` |
| Patched `C03-256MB-UMA-13fd.bin` | 16,777,216 B | `03edc3142b4f67f644aa59d809c4301cd37503e74ba06db4732b566265b085cc` |

Verified against the working hardware baseline (`recovery-dec11-pre-gfxmode.bin`):
- `0x000000–0x01ffff` (NVRAM region): **0 bytes different** from official stock C03.
- `0x020000–0xffffff` (entire firmware body): **0 bytes different** from the verified booting 256 MiB UMA + `1002:13fd` board image.

## Exact 7-Byte Diff

| Offset | Stock | Patched | Purpose |
|---|---:|---:|---|
| `0xab1010` | `0x42` | `0x40` | APCB checksum byte (adjusted for +2 byte-sum delta) |
| `0xab1460` | `0x00` | `0x01` | APCB UMA mode = `1` (high UMA placement) |
| `0xab1462` | `0x00` | `0x01` | APCB UMA size = `1` (256 MiB) |
| `0xe2a2da` | `0x75` | `0xeb` | NBIO PEI bypass (`jnz` -> `jmp`) to expose `1002:13fd` |
| `0xe308f6` | `0x0f` | `0x90` | NBIO PEI bypass (`setz cl` -> `nop` 1/3) |
| `0xe308f7` | `0x94` | `0x90` | NBIO PEI bypass (`setz cl` -> `nop` 2/3) |
| `0xe308f8` | `0xc1` | `0x90` | NBIO PEI bypass (`setz cl` -> `nop` 3/3) |

> **Why high UMA?** Earlier low-UMA placement broke GRUB memory allocation. High UMA (`0xab1460 = 0x01`) boots Linux cleanly and gives `amdgpu` the expected 256 MiB window (`0x10000000`).

## Usage

To reproduce `C03-256MB-UMA-13fd.bin` from your own official stock C03 file:

```bash
python3 bios/patch_c03_uma256.py /path/to/stock-C03.fd bios/C03-256MB-UMA-13fd.bin
```

## Flashing Safety & Warnings

1. **Always take two independent full 16 MiB SPI backups** of your own board's flash chip and verify identical SHA-256 before writing anything.
2. **Use a discrete PCIe GPU** for display output (the 4700S has no onboard display outputs).
3. **Have an external SPI programmer ready** (e.g., CH341A / RP2040 serprog with proper 3.3 V isolation) in case of a bad flash.
4. **DO NOT flash the Dec 11 APCB selector `0x016A = 1` experiment** — it is intentionally excluded from this repository because it had no confirmed same-board POST and coincided with a no-video state requiring off-board SPI recovery.

## Redistribution Note

If publishing this repository publicly on GitHub/GitLab, consider whether you want to host the full 16 MiB OEM-derived `C03-256MB-UMA-13fd.bin` binary or remove it and keep **only** `patch_c03_uma256.py` so users patch their own legally obtained stock C03 image. The patcher reproduces the exact verified image byte-for-byte.
