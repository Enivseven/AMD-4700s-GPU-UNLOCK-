#!/usr/bin/env python3
"""Conservatively walk direct control flow and calls in a stripped IA-32 TE .text.

This is a triage aid, not a decompiler or proof of runtime reachability. Indirect
calls are reported but not followed; code reached through tables/callbacks can be
missed. The input .text bytes and entry VA must come from the same TE image.
"""
import argparse
from collections import deque
import hashlib
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_JUMP
from capstone.x86 import X86_INS_CALL, X86_INS_JMP, X86_INS_RET
from capstone.x86_const import X86_OP_IMM

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("text", type=Path, help="raw extracted .text section")
p.add_argument("--base", required=True, type=lambda x: int(x, 0), help="VA of first .text byte")
p.add_argument("--entry", required=True, type=lambda x: int(x, 0), help="PEIM entry VA")
p.add_argument("--out", required=True, type=Path, help="output report")
a = p.parse_args()
blob = a.text.read_bytes()
lo, hi = a.base, a.base + len(blob)
if not lo <= a.entry < hi:
    p.error("entry is outside supplied .text section")

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
insns = {i.address: i for i in md.disasm(blob, a.base)}
if not insns:
    p.error("no IA-32 instructions decoded")

pending = deque([a.entry])
functions = {}
while pending:
    start = pending.popleft()
    if start in functions or start not in insns:
        continue
    work = [start]
    seen = set()
    calls = set()
    indirect = set()
    while work:
        pc = work.pop()
        while pc in insns and pc not in seen:
            i = insns[pc]
            seen.add(pc)
            next_pc = i.address + i.size
            if i.id == X86_INS_CALL:
                if i.operands and i.operands[0].type == X86_OP_IMM:
                    target = i.operands[0].imm
                    calls.add(target)
                    if target in insns:
                        pending.append(target)
                else:
                    indirect.add(i.address)
                pc = next_pc
                continue
            if i.id == X86_INS_RET:
                break
            if i.group(CS_GRP_JUMP):
                if i.operands and i.operands[0].type == X86_OP_IMM:
                    target = i.operands[0].imm
                    if target in insns:
                        work.append(target)
                # Conditional branch falls through; direct JMP does not.
                if i.id == X86_INS_JMP:
                    break
            pc = next_pc
    functions[start] = (seen, calls, indirect)

all_addresses = set().union(*(v[0] for v in functions.values()))
lines = [
    f"text={a.text} bytes={len(blob)} va=[{lo:#x},{hi:#x}) entry={a.entry:#x}",
    f"sha256={hashlib.sha256(blob).hexdigest()}",
    f"direct-call functions discovered={len(functions)} decoded instructions in reachable CFGs={len(all_addresses)}",
    "CAVEAT: direct-call/branch CFG only; indirect dispatch targets are not traversed.",
    "",
    "FUNCTIONS (approximate starts; calls are direct targets inside .text)",
]
for start in sorted(functions):
    seen, calls, indirect = functions[start]
    lines.append(f"{start:#010x}\tinsns={len(seen)}\tcalls=" + ",".join(f"{x:#x}" for x in sorted(calls)) +
                 "\tindirect_call_sites=" + ",".join(f"{x:#x}" for x in sorted(indirect)))

lines += ["", "REACHABLE PRIVILEGED / PORT-IO / MMIO-LOOKING INSTRUCTIONS"]
for addr in sorted(all_addresses):
    i = insns[addr]
    m = i.mnemonic.lower()
    operands = i.op_str.lower()
    if m in {"rdmsr", "wrmsr", "in", "out", "inb", "inw", "ind", "outb", "outw", "outd"} or ("[0xe000" in operands):
        owners = [s for s, (xs, _, _) in functions.items() if addr in xs]
        lines.append(f"{addr:#010x}\towner={','.join(f'{x:#x}' for x in owners)}\t{i.mnemonic} {i.op_str}")

a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text("\n".join(lines) + "\n")
print(f"wrote {a.out}; functions={len(functions)} reachable_insns={len(all_addresses)}")
