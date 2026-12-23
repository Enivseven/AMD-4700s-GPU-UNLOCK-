#!/usr/bin/env python3
"""Read-only audit of BC-250 (0.58.7.1), C03 (0.46.D.0), and C04 (0.46.E.0) SMU queues & register literals."""
import json, re

R = "/home/user/ai-projects/amd-4700s-research/logs/xtensa"
bc = json.load(open(f"{R}/bc250-smu0587-queues.json"))
c3 = json.load(open(f"{R}/c03-smu046d-queues.json"))
c4 = json.load(open(f"{R}/board-smu046e-queues.json"))

def qmap(d):
    out = {}
    for q in d["queues"]:
        qid = q["queue_id"]
        out[qid] = {}
        for e in q["entries"]:
            h = e.get("handler")
            if isinstance(h, str):
                h = int(h, 16)
            if h:
                out[qid][e["message_id"]] = h
    return out

mbc, mc3, mc4 = qmap(bc), qmap(c3), qmap(c4)

print("=== Queue slots present in C03 but NULL in C04 ===")
for qid in sorted(set(mc3) | set(mc4)):
    for mid in sorted(set(mc3.get(qid, {})) - set(mc4.get(qid, {}))):
        print(f"  Q{qid} msg 0x{mid:02x}: C03=0x{mc3[qid][mid]:x}  C04=NULL  BC250={hex(mbc.get(qid,{}).get(mid,0))}")

print("\n=== Queue slots present in C04 but NULL in C03 ===")
for qid in sorted(set(mc3) | set(mc4)):
    for mid in sorted(set(mc4.get(qid, {})) - set(mc3.get(qid, {}))):
        print(f"  Q{qid} msg 0x{mid:02x}: C03=NULL  C04=0x{mc4[qid][mid]:x}  BC250={hex(mbc.get(qid,{}).get(mid,0))}")

print("\n=== Queue slots present in BC250 but NULL in C03 ===")
for qid in sorted(mbc):
    diff = sorted(set(mbc[qid]) - set(mc3.get(qid, {})))
    if diff:
        print(f"  Q{qid} ({len(diff)} slots): " + ", ".join(f"0x{m:02x}" for m in diff))

print("\n=== Check Q3 0x90..0xa6 in C03, C04, BC250 ===")
for mid in range(0x90, 0xa7):
    a = mc3.get(3, {}).get(mid, 0)
    b = mc4.get(3, {}).get(mid, 0)
    c = mbc.get(3, {}).get(mid, 0)
    if a or b or c:
        print(f"  Q3 0x{mid:02x}: C03=0x{a:06x}  C04=0x{b:06x}  BC=0x{c:06x}")
