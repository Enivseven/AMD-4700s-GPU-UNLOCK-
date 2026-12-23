# Round 62 · What reaches the EA register write

**Once reference ATOM command 22 begins and its memory-size query returns, there is no conditional branch before the write to absolute dword 0x277b.** A clear scratch 7 bit 9 permits the normal path through command 0 if the host dispatches it. Nothing measured proves the 4700S firmware makes that dispatch. The BC command embeds a board-specific memory base and cannot be replayed as a local initialization routine.

[Instruction listing](round55-atom.tsv) · [Reference comparison](register-diff.txt) · [Model and tests](round62-check.py) · [Results](round62-check.txt) · [Local samples](round62-local.txt) · [Reader](round62-read.py)

## Call order

* ROM +0xa533–0xa55e tests parameter bit 26 and scratch 7 bit 9. Normal first POST calls 26, 25, 22, 24 and 61. The other entry at +0xa558 calls 22, 24 and 61. An already posted normal entry can skip the calls.
* Command 26 at +0xa57e sets the low two bits of dword 0xe1f. Command 25 returns immediately. Command 22 sets parameter 0 to 1 at +0xa67f and calls 6 at +0xa686. Its parameter shift is zero. Command 6 reads dword 0xde3 at +0xa5bd. Captured sizes are 512 and 256 MiB.
* The four direct moves from +0xa7e6 through +0xa7fe precede the first loop and later scratch 11–13 arithmetic. Missing scratch inputs can affect later completion but cannot branch around those four moves in this image. [Round 61](ROUND61.md) documents the independent PMFW link evidence.

## Reference geometry

+0xa688–0xa6ab uses a 16 MiB unit for the framebuffer base and inclusive top. The mirrored offset from index 0x1a857 goes to dword 0x296b and supplies the start at 0x2975. +0xa7be–0xa7cc adds the framebuffer top-minus-base span for 0x2976. These are separate GPU-visible and physical address domains. The model uses the recorded offset, base and memory size as inputs. It reproduces both inputs and the five derived values in the reference dump.

| Dwords | BC-250 running | 4700S translated geometry | Driver or earlier evidence |
|---|---|---|---|
| 0x2980–81 FB | 0xf400–0xf41f | 0x460–0x46f | Current driver verifies this pair |
| 0x2975–76 local HBM | 0x450–0x46f | 0x460–0x46f | Earlier local dump 0–0xfffff |
| 0x2985–86 system aperture | 0x3d0000–0x3d07ff | 0x11800–0x11bff inclusive | gfxhub_v2_0.c lines 167–169 force 0–0x11c00 |

There is a phase difference. ROM +0xa6d5–0xa6e5 shifts the inclusive top left six, ORs 63, then **adds 1**. Thus ATOM issues 0x3d0800, one above the running reference readback. The Linux driver uses the inclusive end shifted by 18 before the local override. A later update is plausible. This comparison alone cannot assign the change to a particular writer. Do not copy the BC base or assume the firmware and running values must agree.

The local firmware buffer 0x46fd80000 and root 0x46fe00000 are inside both proposed and existing ranges. Simple range exclusion does not explain the stall. Prioritize a valid link sample before considering any range change.

## Live result and next test

Three passive samples on boot afdcb1f3 returned scratch 7 = 0, size = 0x100, BIF_FB_EN = 0, and all ones at every GC address. No powered value for 0x277b can be inferred. No driver reload, hardware writes or firmware changes in this round.

When GC is already readable and the device unbound, capture a new file with the following commands. The reader leaves GRBM selection unchanged. For a bound initialization trace use the existing Round 61 instrumentation.

```bash
cd /home/user/4700s-astra-brief
out=$(mktemp round62-powered.XXXXXXXX)
sudo python3 -I "$PWD/round62-read.py" > "$out" && python3 -I round62-check.py "$out"
```

A readable 0x277b = 1 with EA_LINK_BUSY set weakens the missing-bit explanation. A zero alongside missing neighboring settings favors an absent or reset command sequence. A zero with both neighbors matching warrants checking the reset transition and PMFW state first. No outcome alone establishes a safe write.
