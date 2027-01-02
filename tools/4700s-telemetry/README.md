# AMD 4700S die temperature and SVI2 telemetry

This Linux module reads a fixed list of sensor words on the tested board with PCI device 1002:13fd at 01:00.0. It uses the kernel's serialized amd_smn_read API on node 0. No SMU mailbox, target register write, GPU submission, clock change or voltage change is involved. The driver has no sensor write interface. Use only on the matching experimental board. This supersedes the older temperature-only diode475 source. Both builds have the same module name.

## Read the sensors

Build with headers matching the running kernel and the GPL export of amd_smn_read. This was tested on Fedora kernel 6.19.10-300.fc44.x86_64. Loading an external kernel module needs administrator privileges. If an earlier diode475 is loaded, stop its readers before switching versions.

```sh
make -C "/lib/modules/$(uname -r)/build" M="$PWD" modules
sudo insmod ./diode475.ko
python3 telemetry.py
python3 telemetry.py --samples 120 --interval 0.25 > run.jsonl
python3 compare.py run.jsonl
python3 test_telemetry.py
```

The sysfs raw and rails files under /sys/module/diode475/parameters are read-only. Samples are sequential. Short transients can occur between polls. The reader does not launch a workload or enforce safety limits. The comparison script also accepts monitor JSON Lines with a nested rails object.

## Register map and units

| Data | SMN | Decode |
|---|---|---|
| SE0 diodes | 0x59838–0x59854 and 0x59874–0x59890 | Eight words per block in steps of four bytes |
| SE1 diodes | 0x598C8–0x598E4 and 0x59904–0x59920 | Same ordering |
| GFX and CPU feedback | 0x5A00C and 0x5A010 | VID bits 23–16, IDD bits 7–0 |
| SVI status | 0x5A000 | Raw word |
| GFX commanded VID | 0x5A058 | Bits 31–24 |
| GFX clock status | 0x5F920 | Lock bit 16, live DID bits 26–20 |

Diode Celsius = `((word >> 12) & 0xFFF) * 0.125 - 49` using the calibration supplied by the board owner. These measure silicon. The GPU VRM has no temperature channel here. Voltage uses `1.55 - 0.00625 * VID`. Feedback conversion is provisional and requires bit 24 set and VID below 248. GFX feedback conversion is also suppressed for an off command. Raw words remain visible.

## Current and comparison with idle

The included idle.csv contains 95 observed samples spanning 18.89 seconds with no GPU workload. All 32 diode columns carry SMN addresses. The median GPU current code was 70 at 0.925 V feedback with 0.900 V commanded. The CPU median code was 4. Use --baseline with another CSV in the same schema for a different board or power state.

- IDD is an unsigned raw code. Code percentage means 100 × IDD / 255. This is not a percentage of the MOSFET rating or the overcurrent limit.
- compare.py reports current code minus idle median and a relative power proxy, `(feedback volts × IDD) / median(idle feedback volts × idle IDD)`. It assumes proportional current with a fixed scale and zero intercept on the same rail. A small idle denominator makes CPU ratios particularly variable.
- Amps and watts remain unavailable by default. Only supply --gfx-full-scale-a or --cpu-full-scale-a to telemetry.py for a rail with an independently calibrated linear full-scale value. The conversion is `amps = IDD × full_scale_A / 255`. compare.py multiplies that estimate by feedback voltage. Do not substitute the 45 A component rating. Current saturation, offsets and short droop events require separate validation.

No current trace exists for the preceding 720p hang. This baseline cannot reconstruct that incident.
