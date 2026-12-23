# Round 49 · Verified framebuffer, inaccessible MP0 samples

Boot [REDACTED_UUID], Fedora 6.19.10-300.fc44.x86_64. One temporary reload. No firmware flash or reboot.

[Probe log](round49-run.log) · [Unbound samples](round49-unbound.txt) · [Read-only sampler](round49-read.py) · [Combined diagnostic patch](round49.patch) · [Build log](round49-build.log) · [IP discovery decode](round49-ipd.json)

| Sampling point | Memory size | FB base | MP0 33 | MP0 64 |
|---|---|---|---|---|
| Unbound with controls, three samples | 0x100 | 0xffffffff | 0xffffffff | 0xffffffff |
| Before IP software init | 0x100 | 0x460 | 0xffffffff | 0xffffffff |
| After GMC hardware init | 0x100 | 0x460 | 0xffffffff | 0xffffffff |
| Before firmware allocation | 0x100 | 0x460 | 0xffffffff | 0xffffffff |

GFXHUB verified 0x460/0x46f/0x460. GART table 0x46fe00000. Neither sampled MP0 register became readable as the framebuffer became readable. The three in-driver samples span 3.557 ms. They cannot establish a full readiness timeout or what happened before this warm reload.

The active IP discovery file matches the archived BC-250 input by SHA-256 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5. The 38 records and checksums parse. Its GC and MP0 segment-zero bases yield BAR5 byte offsets 0xa600, 0x58184 and 0x58200 for the three fields above. The donor data cannot confirm physical 13fd MP0 routing. The 40-CU topology is also a donor capacity.

## Confirmed cause of this probe's -12

The previous module's build ID e28a34fc238d2b97552fb030ae9ca328c70d71aa matched the compile-check source directory's built module. The temporary module's loaded build ID 475931bfc5bd769503909f3702bf1f5d12a90f17 matched the isolated build. Both used discovery=2, fw_load_type=2, ip_block_mask=31, dc=0 and vm_update_mode=3 with the headless 13fd Cyan2 profile. amdgpu_ucode.c:563–574 explains how parameter 2 resolves to internal load=1 (PSP, amdgpu_ucode.h:550–555) on this IP-discovery device.

Mask 31 disabled GFX and SDMA. The trace recorded size=0 pfp=0 ret=0 present=0. The allocator succeeded without allocating a zero-byte object. The caller mapped its absent buffer to -ENOMEM as predicted in Round 48. No ring, LOAD_IP_FW, PRIME or CU execution occurred. The diagnostic module remained live with zero references and 01:00.0 unbound. The render node belongs to 03:00.0.

## Next discriminator

Capture the same four words on a fresh boot before manual initialization or driver retries. Record any automatic probe first. The December 5 capture saw message 33 equal 0x80000000 on another boot. It did not measure 64. If 33 is readable early but later becomes all ones, narrow down that transition before drawing conclusions about the Trusted OS. If both are already all ones while NBIO reads correctly, establish native MP0 mapping and platform initialization. A readable 33 with an inaccessible 64 narrows the issue to the graphics service or its mapping. If 64 satisfies the readiness predicate, a meaningful PSP loading trial requires populated graphics firmware descriptors.

The native discovery path tests only bit 31 at amdgpu_discovery.c:295–297, which also passes on 0xffffffff. This run used file discovery. The PSP ready mask instead rejects all ones. Keep both tests separate. Do not retry mask 31 to test PSP firmware acceptance.
