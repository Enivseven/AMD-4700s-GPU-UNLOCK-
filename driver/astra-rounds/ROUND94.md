# Round 94 · First verified compute shader

[Hardware capture](round94-run.log) · [Key lines](round94-check.txt) · [Patch](round94.patch) · [LLVM assembly](round94-asm.py) · [Mock tests](round94-tests.txt)

On boot [REDACTED_UUID], KIQ and KCQ passed again. A wave32 dispatch on compute queue 1.0.0 ran four instructions assembled and independently disassembled with the local LLVM 22 gfx1010 backend. Each lane calculated its byte offset and added its local index to 0x47009400, then stored the result to a dedicated GTT output page. The CPU initialized that page to 0xcafedead. The separate completion fence targeted a different writeback allocation.

All 32 results matched, including endpoints 0x47009400 and 0x4700941f. The remaining 992 words stayed unchanged. Fence 0x9400cafe arrived after seven polls. Both queue pointers reached 0x300. The queue and VM reported no error. KCQ unmap and KIQ dequeue were confirmed, both MECs halted and TCC restored. The intentional -125 probe stop leaves the driver unbound.

This proves actual shader execution and writes to system memory. A single wave does not establish how many CUs work. No display, graphics, API or sustained-load result follows from this test.
