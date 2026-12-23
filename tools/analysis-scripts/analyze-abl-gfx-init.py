#!/usr/bin/env python3
"""Trace the ABL1 GFX-mode SMU helper and candidate Thumb BL callers.

Inputs are the raw $PS1 signed bodies after PSPTool decompression, with the
0x100-byte wrapper and trailing signature excluded.  The observed helper
entry is 0x44 bytes before its Entry log string in these ABL1 22.4.6.0 bodies;
this invariant is checked by decoding its Thumb prologue and ADR-to-string.
"""
import argparse
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
from capstone.arm import ARM_OP_IMM

LABELS = [b"GnbSmuRequestChangeGfxModeCAR Entry", b"GnbSmuRequestModeSwitchCAR Entry"]

def disasm_window(md, body, start, before=0x20, after=0x38):
    lo=max(0,start-before); hi=min(len(body),start+after)
    for i in md.disasm(body[lo:hi],lo):
        mark="=>" if i.address==start else "  "
        print(f"{mark} {i.address:06x}: {i.mnemonic:8} {i.op_str}")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("images",nargs="+",type=Path)
    a=ap.parse_args()
    md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_LITTLE_ENDIAN); md.detail=True
    for path in a.images:
        body=path.read_bytes()
        print(f"\n## {path} ({len(body)} bytes)")
        entries=[]
        for label in LABELS:
            pos=body.find(label)
            if pos<0: raise SystemExit(f"missing string {label!r} in {path}")
            entry=pos-0x44
            if entry<0: raise SystemExit("derived entry underflow")
            first=next(md.disasm(body[entry:entry+4],entry,count=1),None)
            if not first or first.mnemonic!="push":
                raise SystemExit(f"unexpected helper prologue at {entry:#x}: {first}")
            entries.append((label.decode(),pos,entry))
            print(f"STRING {label.decode()} @ {pos:#x}; helper entry @ {entry:#x}")
            disasm_window(md,body,entry,before=0,after=0x44)
        # Scan halfword-aligned Thumb candidates for direct BLs to each helper.
        for label,pos,target in entries:
            callers=[]
            for off in range(0,len(body)-4,2):
                ins=next(md.disasm(body[off:off+4],off,count=1),None)
                if ins and ins.mnemonic=="bl" and ins.operands[0].type==ARM_OP_IMM and ins.operands[0].imm==target:
                    callers.append(off)
            print(f"DIRECT_BL_CALLERS {label}: {[hex(x) for x in callers]}")
            for caller in callers:
                disasm_window(md,body,caller,before=0x20,after=0x20)

if __name__=="__main__": main()
