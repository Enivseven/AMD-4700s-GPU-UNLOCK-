# PSP trusted-OS SVC `0x61` on 4700S and BC-250

Date: 2026-12-14

## Finding

The existing trusted-OS disassemblies show a direct `SVC #0x61` in all three
examined images: 4700S C0A PSP TOS 0.20.0.B, alternate 4700S PSP TOS
0.20.0.A, and BC-250 P5 PSP TOS 0.1C.0.3. This does not contradict the
C0A/BC P5 ABL1 inventory, which contains no direct `0x61`: these are different
firmware components and service contexts. It does mean the numerical SVC ID
exists in 4700S PSP TOS and should not be described as absent everywhere on
that platform.

## Call-site context

- 4700S TOS 0.20.0.B: function at `0xf4fc`, call at `0xf61e`.
- 4700S TOS 0.20.0.A: call at `0xf9c6` in the corresponding routine.
- BC-250 TOS 0.1C.0.3: function at `0xf8ec`, call at `0xfa06`.

The 4700S C0A and BC call sequences are structurally similar. The code-derived root structure addresses are `0x204010` for the C0A image and `0x205068` for the BC P5 image; each path loads the pointer field at root offset `0x74` and writes at target offset `0x718`. Those pointer fields are runtime state, so the final target is not recoverable from this caller listing alone. The caller first
scans up to 32 entries in a table, filters records by the little-endian tag
`0x5244` (bytes `DR`), and invokes SVC `0xf2` to process matching entries. On
the nonzero-return/error path, it sets a byte field to zero, calls SVC `0x61`
with `r0 = 1` and `r1 = 0x3e8` (1000), then invokes SVC `0x5f` for cleanup.
The 4700S alternate TOS build has the corresponding call pattern. The nearby
`amd.dr.driverID` string in the TOS image is consistent with driver-record
handling, but no symbol or direct data cross-reference proves the routine's
name or complete semantics.

No known GC/GFX register address is materialized in this call path, and the
BC wake-sequence operands do not appear in the visible instructions. However,
the preceding error path performs an indirect write of `0x40000000` to
`[ *(state+0x74) + 0x718 ]` (and another branch writes `0x80000000` to the
same computed offset). The base pointer and target are not identified here, so
these writes cannot be classified as ordinary RAM or MMIO. The TOS SVC
dispatcher/service implementation is also unresolved. Thus the SVC context is
not evidence of a GPU wake, but its possible indirect side effects remain an
open question.

## Relation to Cezanne

Cezanne's likely iGPU-disabled setter is also numbered SVC `0x61`, but it is
called from a CZN AGESA bootloader and routed by a CZN PSP Stage 2 service
handler that stores the packed first argument. The 4700S/BC callsites above
are inside their PSP trusted-OS images and use a different local call context
and arguments. A matching immediate alone does not establish a shared ABI or
meaning. Do not equate this TOS call with Cezanne's iGPU-disabled setter.

The inspected 4700S C0A ABL1 still has no direct SVC `0x61` instruction; its
explicit direct SVC inventory is a component-scoped fact. A generic ABL
service or another component could still provide equivalent behavior, but
this TOS call does not demonstrate it.

## Reproduction artifacts

- `disassembly/psp-trusted-os-4700s/4700s-psptos.instructions.tsv`
- `disassembly/psp-trusted-os-4700s/4700s-psptos-a.instructions.tsv`
- `disassembly/psp-trusted-os-bc250/bc250-psptos.instructions.tsv`
- TOS module originals are preserved under `extracted/psp/` and their body
  disassemblies are under the corresponding `disassembly/psp-trusted-os-*`
  directories. All source and disassembly files are covered by
  `logs/SHA256SUMS`.

Static inspection only; no service was invoked and no hardware or firmware
was changed.

## Follow-up: classify a nearby `0xd007be11` write (2026-12-14)

The C0A TOS routine at `0x10574` loads the pointer field at root offset
`+0x74`, stores `0xd007be11` at pointer offset `+0xa24`, and then invokes SVC
`0x59`. This is a separate nearby TOS path; it does not identify the runtime
pointer or resolve the indirect `+0x718` write in the SVC `0x61` error path.

Cross-checking public Linux AMD XDNA code found the same literal named
`PSP_NOTIFY_INTR`; the NPU5/NPU6 register tables map `PSP_INTR_REG` to
`MP0_C2PMSG_73` at offset `0x3810a24`. This makes a PSP interrupt/doorbell
interpretation plausible for the TOS `+0xa24` store. It is cross-generation
analogy only: no 4700S/BC-250 source or runtime pointer map establishes that
the pointer addresses the same register. The write is not evidence of a GFX
wake, and does not change the prior finding that the BC-specific B00C/B034,
credit and GTS setup sequence is absent from audited 4700S SMUs.

Sources: Linux kernel `drivers/accel/amdxdna/aie4_pci.c` defines
`PSP_NOTIFY_INTR 0xD007BE11`; `npu5_regs.c` maps `PSP_INTR_REG` to
`MP0_C2PMSG_73` (`0x3810A24`). Static analysis only; no hardware or firmware
was changed.

## Control-flow check on the indirect `+0x718` store

The caller listing itself resolves an important part of the earlier open
question. In both C0A and BC P5, the store is reached inside the same
`DR`-tagged record-processing routine. A nonzero result from the per-record
SVC `0xf2` path writes `0x40000000` to the pointer at state offset `+0x74`,
then performs the SVC `0x61` error/cleanup path. When no record-processing
error remains, the routine runs the success-side helpers and writes
`0x80000000` to the same `+0x718` field before returning. The matching
error-versus-success constants and control-flow placement on both platforms
make a driver-processing status/completion marker the leading interpretation
of this store. The field's exact ABI and whether its pointer is RAM or MMIO
remain unproven; it is no longer a useful candidate for a standalone GPU-wake
register based on its caller context.

This does not identify the SVC `0x61` implementation, nor rule out hidden
effects inside SVC `0xf2`/helpers. It does mean the visible `+0x718` store
should not be presented as evidence for the missing B00C/B034 sequence.
