#!/usr/bin/env python3
"""Read named GC10.1 registers through amdgpu debugfs on the BC-250 only."""
from pathlib import Path
import os, re, struct, sys
BASE = (0x1260, 0xa000)
# Segment, DWORD, name, 4700S round-15 sample
REGS = [
 (0,0x151a,'GCEA_SDP_ENABLE',0),(1,0x2c4a,'GUS_SDP_ENABLE',0),
 (0,0x189a,'GCEA_SDP_CREDITS',0x101bf),(1,0x2c34,'GUS_SDP_CREDITS',0x100ff),
 (0,0x189b,'GCEA_SDP_TAG_RESERVE0',0),(0,0x189c,'GCEA_SDP_TAG_RESERVE1',0),
 (0,0x189d,'GCEA_SDP_VCC_RESERVE0',0),(0,0x189e,'GCEA_SDP_VCC_RESERVE1',0),
 (0,0x189f,'GCEA_SDP_VCD_RESERVE0',0),(0,0x14a0,'GCEA_SDP_VCD_RESERVE1',0),
 (0,0x14a1,'GCEA_SDP_REQ_CNTL',0x3f),(0,0x14ba,'GCEA_GL2C_XBR_CREDITS',0x637f637f),
 (0,0x17a0,'GCEA_DRAM_RD_CLI2GRP_MAP0',0xa9503aaa),(0,0x17a4,'GCEA_DRAM_RD_GRP2VC_MAP',0x924),
 (0,0x14be,'GCEA_ERR_STATUS',0x300),(0,0x15e3,'GCVM_L2_STATUS',1),
 (0,0x0da2,'GRBM_STATUS2',0x118008),(0,0x0da7,'GRBM_STATUS3',0x30000000),
 (1,0x2dc1,'CHC_STATUS',0)]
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
        extra=[(1,0x2c32,'GUS_SDP_ARB_FINAL'),(1,0x2c33,'GUS_SDP_QOS_VC_PRIORITY'),
               (1,0x2c35,'GUS_SDP_TAG_RESERVE0'),(1,0x2c36,'GUS_SDP_TAG_RESERVE1'),
               (1,0x2c37,'GUS_SDP_VCC_RESERVE0'),(1,0x2c38,'GUS_SDP_VCC_RESERVE1'),
               (1,0x2c39,'GUS_SDP_VCD_RESERVE0'),(1,0x2c3a,'GUS_SDP_VCD_RESERVE1'),
               (1,0x2c3b,'GUS_SDP_REQ_CNTL'),(1,0x2c3c,'GUS_MISC'),
               (1,0x2c43,'GUS_ERR_STATUS'),(1,0x2c44,'GUS_MISC2')]
        for seg,r,name in [x[:3] for x in REGS]+extra:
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
