# Round 64 · PCI power and the ACPI graphics device

[State](round64-acpi/state.txt) · [Raw AML comparison](round64-acpi/check.py) · [Checksums](round64-acpi/check.txt) · [Live DSDT listing](round64-acpi/DSDT.dsl)

The GPU and its GP17 parent bridge are active in PCI D0 on boot afdcb1f3. The GPU already has runtime power control set to on. The live DSDT at lines 5264–5384 exposes GP17.VGA with a fixed return of 0x0f from _STA. This reports presence independently of the graphics core's readiness. GP17._PRW describes system wake. The VGA methods provide display enumeration, output control and LCD brightness.

After combined disassembly encountered duplicate namespace objects, each live table was disassembled independently. The raw comparison validates table lengths and checksums, then compares the complete 274-byte VGA device by its AML package length. It matches the archived BC-250 P5 device exactly. No live SSDT contains GP17 or VGA_ and the dynamic table directory was empty. No standard GPU-specific ACPI power-on method was identified. The reference here is archived P5, not a live P3 capture. This does not exclude internal firmware power sequencing.

The latest probe is still the Round 58 discovery failure. The only render device belongs to 03:00.0. No new powered register capture was present. A shared bridge reset would affect sibling USB controllers and is not justified by these observations. No power changes or resets were performed.

The remaining dependency is a powered 13fd measurement with valid GC control reads using the [Round 62 reader](round62-read.py), or a matching native board firmware package with graphics initialization and IP discovery data. The previous all-ones readings cannot resolve the link hypothesis.
