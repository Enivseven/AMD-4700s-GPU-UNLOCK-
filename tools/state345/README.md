# Recorded graphics state comparison

The two incremental patches target the private Mesa 26.0.3 driver with the R336 changes. The first traces the current general command stream chunk before finalization when RADV_LAB344_TRACE is enabled. The second traces the reusable graphics initialization stream before padding when RADV_INIT345_TRACE is enabled. The register allowlists were taken from Mesa's GFX10 register table. The compute destination registers are also known as COMPUTE_STATIC_THREAD_MGMT_SE0 through SE3.

The traces cover packet headers and lengths, selected register packet destinations and index fields, allowlisted values and direct draw counts. They omit most packet bodies. Earlier chunks, chained buffers, dynamic queue setup, residency, descriptor contents, kernels and physical execution are outside this comparison. Keep full capture logs private.

The offline checker takes two existing text captures in order, first the 4700S recording and then the BC-250 reference with the longer label and batching. It expects one initial graphics chunk and one startup draw chunk per capture, along with ten BOUND241 lines. It checks ordered equality and the specific counts for this experiment. It does not authorize hardware work.
