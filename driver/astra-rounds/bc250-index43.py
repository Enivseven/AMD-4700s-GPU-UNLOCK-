#!/usr/bin/env python3
"""Read named GC10.1 registers through amdgpu debugfs on the BC-250 only."""
from pathlib import Path
import os, re, struct, sys
BASE = (0x1260, 0xa000)
# Named GL2 and channel routing controls, no perf counter configuration.
REGS = [(1,i,f'r{i:04x}') for i in [*range(0x2e00,0x2e0d),*range(0x2e20,0x2e27),0x2d80,0x2d82,0x2d84,0x2d90,0x2d94,0x2dc1,0x500a,0x500b,0x500c,0x50ac,0x50ad,0x50ae]] + [(0,i,f'r{i:04x}') for i in (0x14a2,0x189a,0x151a,0x13de,0x170e)]
def offset(seg,reg,idx=0):
    # amdgpu_debugfs_process_reg_op: byte offset, PM lock, GRBM SE0 SA0.
    return (1<<62)|(idx<<44)|(1<<23)|((BASE[seg]+reg)*4)
def target():
    cards=[]
    for c in Path('/sys/class/drm').glob('card*'):
        if not re.fullmatch(r'card[0-9]+',c.name): continue
        d=(c/'device').resolve()
        if not (d/'vendor').is_file(): continue
        if (d/'vendor').read_text().strip()!='0x1002' or (d/'device').read_text().strip()!='0x13fe': continue
        if (d/'driver').resolve().name!='amdgpu': continue
        cards.append((c,d))
    if len(cards)!=1: raise SystemExit('Expected exactly one amdgpu-bound 1002:13fe BC-250. No reads made.')
    c,d=cards[0]
    for key in (c.name[4:],d.name):
        root=Path('/sys/kernel/debug/dri')/key
        if not (root/'amdgpu_regs').exists(): continue
        if d.name in (root/'name').read_text() and 'amdgpu' in (root/'name').read_text():
            return root/'amdgpu_regs'
    raise SystemExit('Matching amdgpu_regs debugfs node unavailable. No reads made.')
def main():
    path=target()
    print('BC-250',path,os.uname().release)
    fd=os.open(path,os.O_RDONLY)
    try:
        import time
        for idx in range(16):
            vals=[]
            for seg,r,name in REGS:
                if idx>=4 and (0x2e20<=r<=0x2e26 or 0x2d80<=r<=0x2dc1): continue
                v=struct.unpack('<I',os.pread(fd,4,offset(seg,r,idx)))[0]
                if v==0xffffffff: raise SystemExit('Unavailable '+name)
                vals.append(f'{name}={v:#x}')
            print(f'view={idx}', *vals)
    finally:
        os.close(fd)
if __name__=='__main__': main()
