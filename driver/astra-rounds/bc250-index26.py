#!/usr/bin/env python3
"""Read named GC10.1 registers through amdgpu debugfs on the BC-250 only."""
from pathlib import Path
import os, re, struct, sys
BASE = (0x1260, 0xa000)
# Segment, DWORD, name, 4700S round-15 sample
REGS = [(0,0x17d4,'base'),(0,0x17d5,'limit'),(0,0x17e3,'hole'),(0,0x17e9,'bank0'),(0,0x189a,'credits'),(0,0x151a,'enable'),(0,0x13de,'gb'),(1,0x500a,'tcc')]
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
                v=struct.unpack('<I',os.pread(fd,4,offset(seg,r,idx)))[0]
                if v==0xffffffff: raise SystemExit('Unavailable '+name)
                vals.append(f'{name}={v:#x}')
            print(f'view={idx}', *vals)
    finally:
        os.close(fd)
if __name__=='__main__': main()
