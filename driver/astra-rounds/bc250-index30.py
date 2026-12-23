#!/usr/bin/env python3
"""Read named GC10.1 registers through amdgpu debugfs on the BC-250 only."""
from pathlib import Path
import os, re, struct, sys
BASE = (0x1260, 0xa000)
# Segment, DWORD, name, 4700S round-15 sample
REGS = [(0, 6119, 'GCEA_ADDRDEC_BANK_CFG'), (0, 6120, 'GCEA_ADDRDEC_MISC_CFG'), (0, 6121, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK0'), (0, 6122, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK1'), (0, 6123, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK2'), (0, 6124, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK3'), (0, 6125, 'GCEA_ADDRDECDRAM_ADDR_HASH_BANK4'), (0, 6126, 'GCEA_ADDRDECDRAM_ADDR_HASH_PC'), (0, 6149, 'GCEA_ADDRDEC0_BASE_ADDR_CS0'), (0, 6150, 'GCEA_ADDRDEC0_BASE_ADDR_CS1'), (0, 6151, 'GCEA_ADDRDEC0_BASE_ADDR_CS2'), (0, 6152, 'GCEA_ADDRDEC0_BASE_ADDR_CS3'), (0, 6153, 'GCEA_ADDRDEC0_BASE_ADDR_SECCS0'), (0, 6154, 'GCEA_ADDRDEC0_BASE_ADDR_SECCS1'), (0, 6155, 'GCEA_ADDRDEC0_BASE_ADDR_SECCS2'), (0, 6156, 'GCEA_ADDRDEC0_BASE_ADDR_SECCS3'), (0, 6157, 'GCEA_ADDRDEC0_ADDR_MASK_CS01'), (0, 6158, 'GCEA_ADDRDEC0_ADDR_MASK_CS23'), (0, 6159, 'GCEA_ADDRDEC0_ADDR_MASK_SECCS01'), (0, 6160, 'GCEA_ADDRDEC0_ADDR_MASK_SECCS23'), (0, 6161, 'GCEA_ADDRDEC0_ADDR_CFG_CS01'), (0, 6162, 'GCEA_ADDRDEC0_ADDR_CFG_CS23'), (0, 6163, 'GCEA_ADDRDEC0_ADDR_SEL_CS01'), (0, 6164, 'GCEA_ADDRDEC0_ADDR_SEL_CS23'), (0, 6165, 'GCEA_ADDRDEC0_COL_SEL_LO_CS01'), (0, 6166, 'GCEA_ADDRDEC0_COL_SEL_LO_CS23'), (0, 6167, 'GCEA_ADDRDEC0_COL_SEL_HI_CS01'), (0, 6168, 'GCEA_ADDRDEC0_COL_SEL_HI_CS23'), (0, 6169, 'GCEA_ADDRDEC0_RM_SEL_CS01'), (0, 6170, 'GCEA_ADDRDEC0_RM_SEL_CS23'), (0, 6171, 'GCEA_ADDRDEC0_RM_SEL_SECCS01'), (0, 6172, 'GCEA_ADDRDEC0_RM_SEL_SECCS23'), (0, 6173, 'GCEA_ADDRDEC1_BASE_ADDR_CS0'), (0, 6174, 'GCEA_ADDRDEC1_BASE_ADDR_CS1'), (0, 6175, 'GCEA_ADDRDEC1_BASE_ADDR_CS2'), (0, 6176, 'GCEA_ADDRDEC1_BASE_ADDR_CS3'), (0, 6177, 'GCEA_ADDRDEC1_BASE_ADDR_SECCS0'), (0, 6178, 'GCEA_ADDRDEC1_BASE_ADDR_SECCS1'), (0, 6179, 'GCEA_ADDRDEC1_BASE_ADDR_SECCS2'), (0, 6180, 'GCEA_ADDRDEC1_BASE_ADDR_SECCS3'), (0, 6181, 'GCEA_ADDRDEC1_ADDR_MASK_CS01'), (0, 6182, 'GCEA_ADDRDEC1_ADDR_MASK_CS23'), (0, 6183, 'GCEA_ADDRDEC1_ADDR_MASK_SECCS01'), (0, 6184, 'GCEA_ADDRDEC1_ADDR_MASK_SECCS23'), (0, 6185, 'GCEA_ADDRDEC1_ADDR_CFG_CS01'), (0, 6186, 'GCEA_ADDRDEC1_ADDR_CFG_CS23'), (0, 6187, 'GCEA_ADDRDEC1_ADDR_SEL_CS01'), (0, 6188, 'GCEA_ADDRDEC1_ADDR_SEL_CS23'), (0, 6189, 'GCEA_ADDRDEC1_COL_SEL_LO_CS01'), (0, 6190, 'GCEA_ADDRDEC1_COL_SEL_LO_CS23'), (0, 6191, 'GCEA_ADDRDEC1_COL_SEL_HI_CS01'), (0, 6192, 'GCEA_ADDRDEC1_COL_SEL_HI_CS23'), (0, 6193, 'GCEA_ADDRDEC1_RM_SEL_CS01'), (0, 6194, 'GCEA_ADDRDEC1_RM_SEL_CS23'), (0, 6195, 'GCEA_ADDRDEC1_RM_SEL_SECCS01'), (0, 6196, 'GCEA_ADDRDEC1_RM_SEL_SECCS23')]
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
