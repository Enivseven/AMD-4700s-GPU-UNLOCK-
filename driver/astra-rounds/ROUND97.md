# Round 96 result and Round 97 queue mask

[Round 96 capture](round96-run.log) on boot [REDACTED_UUID], 448.437–448.962 seconds.

The KIQ scratch test and KCQ fence passed. With four groups, 32 of 128 output words validated. The other 96 remained untouched. No inconsistent words or guard writes appeared. Only SE0 SA0 WGP0 SIMD0 was observed. Both queue pointers reached 0x300. The dispatch fence remained at 0x69ff3501, its initial value. KCQ unmap failed, KIQ remained active and the probe returned -5. Deferred cleanup ran without a GTT warning in this capture. Stop until a cold boot.

## Next experiment

[Round 97 patch](round97.patch) changes the diagnostic KCQ descriptor before MAP_QUEUES. Both SE masks request 0x00030003, the first CU pair per shader array. The same four groups, buffer layout and shader are used. The prior 1,024-group run returned WGP0 IDs only, which motivates this restriction. Neither run establishes why other WGPs gave no valid output.

The GC10.1 COMPUTE_STATIC_THREAD_MGMT_SE0/1 field masks place SA0 in the lower half and SA1 in the upper half. See amdkfd/kfd_mqd_manager.c lines 105–107 and 136–155 for paired allocation and amdkfd/kfd_mqd_manager_v10.c lines 58–61 for queue descriptor fields. The descriptor readback verifies storage only. Hardware can remap logical CUs. The test conservatively rejects IDs outside WGP0.

- Expect two 0x30003 readbacks, 128 valid results, intact guards, fence 0x9700cafe, successful unmap and idle KIQ. If successful, scale the same masked workload before expanding the mask.
- If the fence passes with missing or rejected words, inspect raw IDs and indexing before drawing conclusions about WGP health.
- If the dispatch stalls again, isolate a single group with the same HW_ID shader to separate shader changes from scheduling. The earlier successful single group used different shader code.
- If either queue remains active, stop until a cold power cycle.
