#!/usr/bin/env python3
"""Compare Ghidra-exported function instruction-mnemonic sequences at two Xtensa addresses."""
import argparse
from pathlib import Path

def load_function(func_file, entry):
    for line in Path(func_file).read_text().splitlines()[1:]:
        addr, name, size = line.split('\t')
        if int(addr, 16) == entry:
            return name, int(size)
    raise ValueError(f'{func_file}: no function begins at {entry:#x}')

def shape(ins_file, entry, size):
    result=[]
    for line in Path(ins_file).read_text().splitlines()[1:]:
        addr, _, operation = line.split('\t', 2)
        addr=int(addr,16)
        if entry <= addr < entry+size:
            result.append(operation.split()[0])
    if not result or result[0] != 'entry':
        raise ValueError(f'{ins_file}: no decoded entry instruction at {entry:#x}')
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for side in ('left','right'):
        ap.add_argument(f'--{side}-functions',required=True,type=Path)
        ap.add_argument(f'--{side}-instructions',required=True,type=Path)
        ap.add_argument(f'--{side}-entry',required=True,type=lambda s:int(s,0))
    a=ap.parse_args()
    ln,ls=load_function(a.left_functions,a.left_entry); rn,rs=load_function(a.right_functions,a.right_entry)
    l=shape(a.left_instructions,a.left_entry,ls); r=shape(a.right_instructions,a.right_entry,rs)
    print(f'left={a.left_entry:#x} {ln} bytes={ls} instructions={len(l)}')
    print(f'right={a.right_entry:#x} {rn} bytes={rs} instructions={len(r)}')
    print(f'mnemonic_sequence_identical={l==r}')
    if l!=r:
        for i in range(max(len(l),len(r))):
            x=l[i] if i<len(l) else '<end>'; y=r[i] if i<len(r) else '<end>'
            if x!=y: print(f'first_mismatch_index={i} left={x} right={y}'); break
if __name__=='__main__': main()
