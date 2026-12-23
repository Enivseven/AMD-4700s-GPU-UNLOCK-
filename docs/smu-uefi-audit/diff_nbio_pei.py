#!/usr/bin/env python3
"""Diff hardware register immediates in BC-250 vs 4700S C03 unsigned x86 NBIO PEI modules."""
import re

R = "/home/user/ai-projects/amd-4700s-research/disassembly"

def analyze(path, code_limit_rel):
    lines = open(path).read().splitlines()
    m0 = re.search(r'base=0x([0-9a-f]+)', lines[0])
    base = int(m0.group(1), 16) if m0 else 0
    max_a = base + code_limit_rel
    imms = {}
    for l in lines[1:]:
        ma = re.match(r'\s*([0-9a-f]+):', l)
        if not ma: continue
        a = int(ma.group(1), 16)
        if a >= max_a: break
        # skip call/jmp targets
        if re.search(r'\t(call|jmp|je|jne|jg|jl|ja|jb|jbe|jae|jge|jle)\s', l):
            continue
        for m in re.finditer(r'0x([0-9a-f]{4,8})\b', l):
            v = int(m.group(1), 16)
            # exclude image-local pointers near base
            if base <= v <= base + 0x30000:
                continue
            if v in (0xffffffff, 0xfffffff8, 0xfffffff0, 0x80000000, 0x10000000):
                continue
            # keep likely SMN / PCI / MMIO / MSR / NBIO addresses
            if (0x00010000 <= v <= 0x0007ffff) or (0x03800000 <= v <= 0x03d00000) or (0x09000000 <= v <= 0x09200000) or (0x10000000 <= v <= 0x15000000) or (0xc0000000 <= v <= 0xc0020000) or (0x00003700 <= v <= 0x00003fff):
                imms.setdefault(v, []).append((a - base, l.strip()[:100]))
    return imms

for mod, bc_lim, c3_lim in [
    ("AmdNbioGfxARIPei-d0ff5e04-1d07-491d-970e-e220a3b79611-1.asm", 0x4c1a, 0x2000),
    ("AmdNbioSmuV10Pei-7307bd0f-8b7a-4ba5-9af6-3997d1e32786-1.asm", 0x556a, 0x2500),
]:
    print(f"\n================ {mod.split('-')[0]} ================")
    ibc = analyze(f"{R}/bc250-3-00-bin-67dafef3d1792186599675--BC250_3.00.bin/{mod}", bc_lim)
    ic3 = analyze(f"{R}/4700s-c03--C03/{mod}", c3_lim)
    only_bc = sorted(set(ibc) - set(ic3))
    only_c3 = sorted(set(ic3) - set(ibc))
    both = sorted(set(ibc) & set(ic3))
    print(f"BC-only: {len(only_bc)} | C03-only: {len(only_c3)} | Both: {len(both)}")
    print("  -- BC-250 ONLY --")
    for v in only_bc[:50]:
        rel, ln = ibc[v][0]
        print(f"    0x{v:08x} (x{len(ibc[v]):2}) @+0x{rel:04x}: {ln}")
    if only_c3:
        print("  -- C03 ONLY --")
        for v in only_c3[:20]:
            rel, ln = ic3[v][0]
            print(f"    0x{v:08x} (x{len(ic3[v]):2}) @+0x{rel:04x}: {ln}")
