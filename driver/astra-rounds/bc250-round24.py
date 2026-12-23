#!/usr/bin/env python3
"""Read named GC10.1 registers through amdgpu debugfs on the BC-250 only."""
from pathlib import Path
import os, re, struct, sys
BASE = (0x1260, 0xa000)
# Segment, DWORD, name, 4700S round-15 sample
REGS = [(0, 6100, 'GCEA_ADDRNORM_BASE_ADDR0'), (0, 6101, 'GCEA_ADDRNORM_LIMIT_ADDR0'), (0, 6102, 'GCEA_ADDRNORM_BASE_ADDR1'), (0, 6103, 'GCEA_ADDRNORM_LIMIT_ADDR1'), (0, 6104, 'GCEA_ADDRNORM_OFFSET_ADDR1'), (0, 6115, 'GCEA_ADDRNORMDRAM_HOLE_CNTL'), (0, 6117, 'GCEA_ADDRNORMDRAM_NP2_CHANNEL_CFG'), (0, 6119, 'GCEA_ADDRDEC_BANK_CFG'), (0, 6120, 'GCEA_ADDRDEC_MISC_CFG'), (0, 6121, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK0'), (0, 6122, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK1'), (0, 6123, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK2'), (0, 6124, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK3'), (0, 6125, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK4'), (0, 6126, 'GCEA_ADDRDECDRAM_ADDR_HASH_PC'), (0, 6127, 'GCEA_ADDRDECDRAM_ADDR_HASH_PC2'), (0, 6128, 'GCEA_ADDRDECDRAM_ADDR_HASH_CS0'), (0, 6129, 'GCEA_ADDRDECDRAM_ADDR_HASH_CS1'), (0, 6130, 'GCEA_ADDRDECDRAM_HARVEST_ENABLE'), (0, 6131, 'GCEA_ADDRDECDRAM_HARVNA_ADDR_START0'), (0, 6132, 'GCEA_ADDRDECDRAM_HARVNA_ADDR_END0'), (0, 6133, 'GCEA_ADDRDECDRAM_HARVNA_ADDR_START1'), (0, 6134, 'GCEA_ADDRDECDRAM_HARVNA_ADDR_END1')]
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
