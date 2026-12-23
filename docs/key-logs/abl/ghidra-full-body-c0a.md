# Ghidra pass on complete 4700S C0A ABL1 body

Date: 2026-11-27

This records the initial base-zero pass; it has been superseded for the relevant entry/helper path by a correctly rebased, Thumb-seeded pass. Imported `extracted/psp/abl-full/4700s-c0a.bin` (91,120 bytes) as raw `ARM:LE:32:v7`, image base zero, with Ghidra 12.2 headless. Exported listing and function tables to `disassembly/abl-c0a-full/abl-c0a-full.{instructions,functions}.tsv`. Auto-analysis reports success and the listing contains 8,242 decoded instruction records across 81 functions; the highest decoded address is `0x10fc4`, while the body ends at `0x163f0`.

This is a larger and correctly sized input than the first-pass `disassembly/abl-c0a-vectors/` analysis, which consumed only 47,248 bytes. However, Ghidra still did not decode the known ABL1 GFX helper around `0x58a8` / SVC `0x28` at `0x58cc`, despite those bytes being independently confirmed by the full-body Capstone disassembly and adjacent function/message strings. The export therefore demonstrates analysis coverage limits: decoded function listings do not span every valid function in this firmware. Do not use missing Ghidra instructions in its unvisited ranges as evidence that an SVC, setup routine, or handler is absent.

The Ghidra script was run with the project-local Java 25 runtime. Reproduction command from the research root:

```sh
JAVA_HOME="$PWD/tools/jdk25" PATH="$PWD/tools/jdk25/bin:$PATH" \
  tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless \
  tools/ghidra-projects abl-full-c0a \
  -import extracted/psp/abl-full/4700s-c0a.bin \
  -processor ARM:LE:32:v7 -scriptPath scripts \
  -postScript ExportArmListing.java disassembly/abl-c0a-full/abl-c0a-full \
  -deleteProject
```

This import used base zero for raw-body inspection, not a verified PSP runtime load address. A later pass used ABL0-derived mapping `0x57100` for the stage and seeded its Thumb entry explicitly; it decodes the known helper and caller. See `logs/abl/runtime-load-map-and-svc-context.md`. This does not amount to whole-image coverage; unvisited regions still cannot support negative claims. Static only; no hardware/firmware was changed.
