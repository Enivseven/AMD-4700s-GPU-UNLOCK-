# Serial compute on the 4700S

Boot [REDACTED_UUID]. Four separate wave32 dispatches per run. The two numbers in the mask column are the SE0 and SE1 values in both the queue descriptor and shader command stream.

| Run | Masks | Observed SE and SIMD pairs in order | Results |
|---|---|---|---|
| [105](round105-run.log) | 1/0 | 0.0, 0.2, 0.0, 0.2 | 128/128 |
| [106](round106-run.log) | 0/1 | 1.0, 1.2, 1.0, 1.2 | 128/128 |
| [107](round107-run.log) | 1/1 | 0.0, 1.0, 0.2, 1.2 | 128/128 |

Every job reported SA0 WGP0. All twelve completion fences arrived, every guard stayed intact and all three runs ended with KCQ unmapped and KIQ idle. Probe -125 is intentional. The last two tests used the same module with prime_shader_se set to 2 then 3. No new gating writes. This demonstrates repeated execution on both engines. It does not certify individual CU placement or normal userspace availability. The 3/3 comparison was on a different boot, so the mask effect requires cold replication.
