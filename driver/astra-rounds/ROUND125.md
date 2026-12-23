# Round 125 · Second selection completed a single wave without data operations

Boot [REDACTED_UUID]. The [baseline](round125-run.log) passed 43,520 sums in VMID 7. Both single-wave s_endpgm jobs completed on the persistent compute binding. [SE0 SA0 bit 0](round125-target-42.log) completed fence 11 and [bit 1](round125-target-43.log) completed fence 13. Neither wrote an output, as expected. The tests verify completion under each requested selection. They do not prove physical placement or arithmetic on a second CU.

[Bit 1 vector addition](round125-target-2.log) requested 16 wave32 groups. Hardware completed sequence 14 but not 15. All 512 lane IDs were still missing at the pre-cancellation sample. The hardware queue retained IB_VMID 7 with no reported HQD or VM error. GRBM_STATUS_SE0 0x0a000016 means SPI, TA and TCP busy plus DB and CB clean. SE1 remained at 0x6. The RLC work-pending field changed from 0 to 1. RLC LB control was zero, initial mask 0xffffffff, always-active mask 1, always-on mask 3, max_pg 10. A correlation with the stall is insufficient to identify any of these masks as a cause.

The extra TA and TCP activity distinguishes this result from the SPI-only stall in [Round 124](ROUND124.md). The dispatch count, shader length, instruction mix and memory accesses changed together. A one-wave comparison is needed before attributing the timeout to memory.

[Stop](round125-stop.log) recorded KCQ unmap -110, KIQ active 1 and CPC 0xa0000083. The PCI driver detached and enable returned to zero. Do not retry on this boot.

## Round 126

[Driver delta](round126.patch). The kernel keeps separate aligned entry points for the fixed shaders. Each diagnostic below submits one wave. Selection index is added to the first target number in each row, from 0 through 39. The first pair compares SE0 SA0 bits 0 and 1.

| Targets | Work | Evidence on a successful run |
|---|---|---|
| 42, 43 | End only | Job fence and intact sentinel |
| 82, 83 | Vector arithmetic in registers | Job fence and intact sentinel, no arithmetic readback |
| 122, 123 | Vector addition and scalar store | First lane sum 0x12600011 and HW_ID1 |
| 162, 163 | Vector load, wait and add | Job fence and intact sentinel, no output |
| 202, 203 | Vector store without a global load | 32 lane tags plus HW_ID1 |

Run each control before the alternate selection. Stop on a failure. Only stores provide placement evidence. The scalar report uses a separate store instruction and explicit cache writeback. A failure of its bit 0 control would invalidate that comparison. [Tests](round126-tests.txt) check LLVM bytes and synthetic captures. No Round 126 hardware result yet.
