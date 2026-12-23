#!/usr/bin/env python3
"""Exhaustive function-level audit of ALL functions in 4700S C03 (0.46.D.0) SMU firmware."""
import json, struct, re
from collections import defaultdict

R = "/home/user/ai-projects/amd-4700s-research"
body = open(f"{R}/extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin", "rb").read()
fn_lines = open(f"{R}/logs/xtensa/c03-smu046d-body.functions.tsv").read().splitlines()
ins_lines = open(f"{R}/logs/xtensa/c03-smu046d-body.instructions.tsv").read().splitlines()
qdata = json.load(open(f"{R}/logs/xtensa/c03-smu046d-queues.json"))

# 1. Build sorted function start list
funcs = []
for l in fn_lines[1:]:
    p = l.split("\t")
    if len(p) >= 2:
        try:
            a = int(p[0], 16)
            funcs.append((a, p[1]))
        except ValueError:
            pass
funcs.sort()
fn_starts = [a for a, _ in funcs]
import bisect

def owner_fn(addr):
    i = bisect.bisect_right(fn_starts, addr) - 1
    return fn_starts[i] if i >= 0 else 0

# 2. Scan every instruction in C03 for l32r hardware literals and call8 edges
hw_refs = defaultdict(set)    # fn_addr -> set of hw literals
callers = defaultdict(set)    # callee -> set of callers
callees = defaultdict(set)    # caller -> set of callees

def is_gfx_or_smuio(v):
    return (
        (0x01000000 <= v <= 0x0100ffff) or  # RSMU / GC seg 2 (0x0900xxxx)
        (0x01130000 <= v <= 0x0114ffff) or  # GC / GFXHUB / RLC
        (0x0115a000 <= v <= 0x0115afff) or  # SMUIO
        (0x01d80000 <= v <= 0x01d8ffff) or  # prep control
        (0x02210000 <= v <= 0x0221ffff)     # prep control
    )

total_ins = 0
for l in ins_lines:
    p = l.split("\t")
    if len(p) < 3: continue
    try:
        addr = int(p[0], 16)
    except ValueError:
        continue
    total_ins += 1
    fn = owner_fn(addr)
    mnem_op = p[2].strip()
    if mnem_op.startswith("l32r "):
        m = re.search(r'0x([0-9a-fA-F]+)', mnem_op.split(",")[-1])
        if m:
            la = int(m.group(1), 16)
            if 0 <= la <= len(body) - 4:
                val = struct.unpack("<I", body[la:la+4])[0]
                if is_gfx_or_smuio(val):
                    hw_refs[fn].add(val)
    elif mnem_op.startswith("call"):
        m = re.search(r'0x([0-9a-fA-F]+)', mnem_op)
        if m:
            tgt = int(m.group(1), 16)
            callees[fn].add(tgt)
            callers[tgt].add(fn)

# 3. Map mailbox handlers -> reachable functions
mbox_map = defaultdict(list)  # handler_addr -> [(qid, mid)]
for q in qdata["queues"]:
    qid = q["queue_id"]
    for e in q["entries"]:
        h = e.get("handler", 0)
        if h:
            mbox_map[h].append((qid, e["message_id"]))

def reach_from_mbox(target_fn):
    # BFS backwards through callers up to depth 5
    vis = {target_fn}
    frontier = [target_fn]
    found = []
    for _ in range(6):
        nxt = []
        for f in frontier:
            if f in mbox_map:
                found.extend(mbox_map[f])
            for c in callers[f]:
                if c not in vis:
                    vis.add(c)
                    nxt.append(c)
        frontier = nxt
        if not frontier: break
    return sorted(set(found))

print(f"Audited {len(funcs)} functions / {total_ins} instructions in C03 (0.46.D.0)")
print(f"Functions referencing RSMU(0x0100xxxx), GC(0x0113-0x0114xxxx), SMUIO(0x0115axxx), 0x01d8xxxx, 0x0221xxxx: {len(hw_refs)}\n")

for fn in sorted(hw_refs):
    regs = sorted(hw_refs[fn])
    mb = reach_from_mbox(fn)
    mb_str = ", ".join(f"Q{q}:0x{m:02x}" for q, m in mb[:8]) + ("..." if len(mb) > 8 else "")
    if not mb_str: mb_str = "(no direct mailbox caller)"
    print(f"fn 0x{fn:06x}  [{mb_str}]")
    print(f"  regs ({len(regs)}): " + ", ".join(f"0x{r:08x}" for r in regs[:12]) + ("..." if len(regs) > 12 else ""))
