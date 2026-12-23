#!/usr/bin/env python3
"""Read named GC10.1 registers through amdgpu debugfs on the BC-250 only."""
from pathlib import Path
import os, re, struct, sys
BASE = (0x1260, 0xa000)
# Segment, DWORD, name, 4700S round-15 sample
REGS = [(1,0x500a,'CGTS_TCC_DISABLE'),(1,0x500b,'CGTS_USER_TCC_DISABLE'),
 (0,0x13de,'GB_ADDR_CONFIG'),(0,0x14a2,'GCEA_MISC'),(0,0x14bf,'GCEA_MISC2'),
 (1,0x2e25,'GL2_PIPE_STEER_0'),(1,0x2e26,'GL2_PIPE_STEER_1'),
 (1,0x2e24,'GL2A_CTRL'),(1,0x2d90,'CH_PIPE_STEER'),(1,0x2d94,'CH_VC5_ENABLE'),
 (0,0x0da2,'GRBM_STATUS2'),(0,0x0da7,'GRBM_STATUS3')]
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
        for seg,r,name in REGS:
            vals=[]
            for sample in range(3):
                data=os.pread(fd,4,offset(seg,r))
                if len(data)!=4: raise SystemExit('Short read at '+name)
                v=struct.unpack('<I',data)[0]
                if v==0xffffffff: raise SystemExit('All ones at '+name)
                vals.append(f'{v:08x}')
                time.sleep(0.01)
            print(f'{name} seg{seg} {r:04x}', *vals)
    finally:
        os.close(fd)
if __name__=='__main__': main()
