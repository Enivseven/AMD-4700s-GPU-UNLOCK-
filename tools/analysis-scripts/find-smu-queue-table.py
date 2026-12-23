#!/usr/bin/env python3
"""Heuristically locate the eight-pointer SMU queue array in a stripped $PS1 body."""
import argparse,struct
from pathlib import Path

def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def valid_entry(b,fn):
    if fn < 0 or fn+4 > len(b): return False
    op=u32(b,fn)
    return (op & 0xff)==0x36 and (op & 0xff0000)==0

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('body',type=Path); ap.add_argument('--count',type=int,default=8); ap.add_argument('--min-pointer',type=lambda x:int(x,0),default=0x6000); ap.add_argument('--max-pointer',type=lambda x:int(x,0),default=0x9000); a=ap.parse_args()
    b=a.body.read_bytes(); found=[]
    for off in range(0,len(b)-a.count*4+1,4):
        p=[u32(b,off+4*i) for i in range(a.count)]
        if any(not a.min_pointer<=x<a.max_pointer or x>=len(b) for x in p): continue
        if p!=sorted(p): continue
        start=p[0]
        # First two slots should be the basic entry handlers; repeated pointers are allowed.
        e1=start+8; e2=start+16
        f1,f2=u32(b,e1),u32(b,e2)
        if valid_entry(b,f1) and valid_entry(b,f2): found.append((off,p,f1,f2))
    for off,p,f1,f2 in found:
        print(f'table=0x{off:x} first_queue=0x{p[0]:x} first_handlers=0x{f1:x},0x{f2:x} pointers='+','.join(hex(x) for x in p))
    if not found: raise SystemExit('no candidates met the heuristic')
if __name__=='__main__': main()
