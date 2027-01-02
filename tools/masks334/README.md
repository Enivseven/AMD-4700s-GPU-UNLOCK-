# Reference driver diagnostics

These incremental diffs target the private Mesa 26.0.3 research tree. They do not form an installable driver.

Compile preamble.c against the same Mesa AMD common headers and archive used by the private driver. The baseline uses the original archive. For the reference copy, apply match.patch to the existing custom compute preamble, rebuild the archive and compile the harness with -DMIRROR=1. Both runs must report 3,060 passing cases. The program builds command packets in host memory and does not submit them. Its synthetic inputs exercise packet encoding, including masks that normal validation may reject.

The mask comparison applies to the two shader engines modeled here. The physical occupancy of a running shader cannot be inferred from these packets.

The separate byte.patch applies on top of the earlier aligned RGBA8 vertex lowering. It changes compilation for the whole private build. Use a separate ICD and disable shader caching for comparisons. It covers selected normalized array formats, uses the existing index and byte offsets, and clamps signed -128 to -1. It has only been exercised on the reference GPU. A capture match does not establish general format conformance.
