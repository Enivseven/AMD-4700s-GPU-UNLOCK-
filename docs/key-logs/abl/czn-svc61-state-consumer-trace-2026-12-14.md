# Cezanne SVC 0x61 state consumer trace

Date: 2026-12-14. Offline disassembly of the publicly archived Cezanne TypeId
0x73 PSP A/B Stage 2 image. No device or firmware was accessed or changed.

## Result

The unsymbolized global written by the SVC `0x61` handler is not only written:
the same image has a PC-relative reference to the same global from another
routine. In the archived TypeId 0x73 image, the address is `0x101a8`. The SVC
handler at `0x7abc` stores the first SVC argument through the pointer literal
at body offset `0x7a48` (file offset `0x7b48`). A second code reference at
`0x4b6e` loads that global and reads its 32-bit value.

The consumer checks the loaded value for zero. If nonzero, it calls `0xa75c`
with argument 1, retains that helper's result, extracts bits 0–15 and bits
16–23 from the global value, and passes those fields plus the helper result to
`0xe3d0`. If the global is zero, it instead reports status 1 / message 0x93
through the local logging helper.

## Caller-side argument construction

The TypeId 0x30 module's function at offset `0x718` is the caller containing
SVC `0x61` at `0x930`. Its arguments are copied into `r8` and `fp`; the
corresponding local bytes at `[sp+0x20]` and `[sp+0x34]` are initialized from
those values. At the SVC site, the firmware packs that first local byte into
bits 0–15 and the second into bits 16–23. Thus, for the special cases below,
the recorded low 16-bit selector is `0x0068`, followed by one parameter byte;
this is not a one-bit “disabled” boolean.

The caller reads a byte at context offset `0xfc`. If it is nonzero and the
record key in `r8` is `0x60`, it overrides the two locals to `0x68` and
`fp+8`, then continues toward SVC `0x61`. Later in the same function, a
nonzero context byte at `+0xfc` or a record key `r8 == 0x68` reaches the SVC
site. On the alternate branch, code at `0x8f2–0x8f4` sets the context byte
before continuing through a separate helper/SVC-5 path; it does not jump
directly to the SVC-0x61 site. These exact values and conditions are directly visible in
`logs/abl/czn-svc61-call-context.instructions.txt`.

This makes the service invocation more structured than the release-note
phrase suggests, but it does not name selector `0x68`, explain the context
flag, or prove that this path enables/disables graphics. The generic record
handler and the separate recovery-mode consumer remain plausible contexts.

At `0xe3d0`, the nearby string resolves to **“Managing Recovery Mode”**.
That routine logs, calls `0xcde0` with the extracted values, sets bit 1 in a
separate global, and continues. `0xcde0` calls a state/gating helper at
`0xa700`, then obtains a slot through the `0x50a8` allocator path and packs
the values into a record at offset `0x78`. It branches to `0x7bfc`, whose
code validates the slot, decrements its reference count, and clears the slot
when the count reaches zero. This is a PSP-internal state/record path. The
disassembly does **not** show a direct SMU mailbox or GPU register write.

## What this changes

This is new static data-flow evidence that the SVC `0x61` stored word has a
downstream consumer in the same Stage 2 image and can feed recovery-mode
record handling. It makes the setter more than a dead state write. The consumer's
“Managing Recovery Mode” diagnostic points to a mode-management role, but
does not identify the variable or establish that the Cezanne SVC is the
release-note “iGPU is disabled” setter. The release-note association remains
a strong but non-symbol-proven candidate.

This does **not** show that Cezanne's state variable, recovery-mode request,
or SVC `0x61` exists in the 4700S PSP; that it wakes a GPU; or that it maps to
the BC-250 `0x0100b00c`/`0x0100b034` handshake. It supplies no safe 4700S
patch target.

## Reproducible anchors

- Input: `originals/public-cezanne-psp/TypeId0x73_PspBootLoader_AB_CZN.sbin`
- Input SHA-256: recorded in `SOURCES.md` and `logs/SHA256SUMS`.
- State pointer literal: file offset `0x4c20` -> `0x101a8`; second literal at
  file offset `0x7b48` -> `0x101a8`.
- Consumer: body VA `0x4b6e` onward; diagnostic helper `0xe3d0`; internal
  record packer `0xcde0`; reference-counted slot release `0x7bfc`.
- Setter: SVC `0x61` handler beginning at VA `0x7abc`, with the store at
  `0x7ace`.
- Caller: TypeId 0x30 module offset `0x718`, call at `0x930`; reproduce with
  `./.venv-research/bin/python scripts/disassemble_czn_svc61_call_context.py`.
- Reproduce literal references and local Thumb disassembly with
  `./.venv-research/bin/python scripts/trace_czn_svc61_consumer.py` from the
  research directory. The script confirms two literal references, not
  semantic symbols or runtime control flow.
- The saved progress entry records the independent local disassembly and
  reproduction output. The source image is preserved.

All offsets are for this TypeId 0x73 artifact and must not be transplanted to
other Cezanne or 4700S firmware builds.
