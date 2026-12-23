#!/usr/bin/env python3
"""Track simple Xtensa constants through immediate arithmetic and report exact wake-address accesses.

Offline analysis only. Path-insensitive; does not resolve indirect addressing, arbitrary arithmetic,
register-window ABI across calls, indexed loads, or aliases.
"""
from pathlib import Path
import re, struct
ROOT=Path(__file__).resolve().parents[1]
TARGETS={
 0x0100b00c:'BC timing word',0x0100b034:'BC request/ack word',
 0x0100b004:'BC post-ack config A',0x0100b008:'BC post-ack config B',
 0x0100b2e0:'BC post-ack config C',
 0x0115ac1c:'BC GTS source high',0x0115ac20:'BC GTS source low',
 0x0113ede4:'RLC GTS destination low',0x0113ede8:'RLC GTS destination high',
}
PLATFORMS={
 'BC250-P5':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin','logs/xtensa/bc250-smu0587-body.instructions.tsv'),
 '4700S-C03':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin','logs/xtensa/c03-smu046d-body.instructions.tsv'),
 '4700S-C06':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin','logs/xtensa/c06-smu04610-body.instructions.tsv'),
 '4700S-C07/C08/C09':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin','logs/xtensa/c07-smu04611-body.instructions.tsv'),
 '4700S-C0A':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin','logs/xtensa/c0a-smu04612-body.instructions.tsv'),
 '4700S-board-046E':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin','logs/xtensa/board-smu046e-body.instructions.tsv'),
 '4800S-04DD':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.4D.D.0.body.bin','logs/xtensa/4800s-smu04d0-body.instructions.tsv'),
}
OUT=ROOT/'logs/xtensa/exact-wake-address-dataflow.tsv'
REG=r'a(?:[0-9]|1[0-5])'
def val(s): return int(s,0)&0xffffffff
def scan(body,listing):
 regs={}; rows=[]
 for line in listing.read_text().splitlines()[1:]:
  pc_s,_n,ins=line.split('\t',2); pc=int(pc_s,16); ins=ins.strip()
  if ins.startswith('entry '): regs={}; continue
  m=re.fullmatch(r'l32r\s+('+REG+r'),\s*(0x[0-9a-fA-F]+)',ins)
  if m:
   dst,lit=m.groups(); off=int(lit,16); regs[dst]=struct.unpack_from('<I',body,off)[0] if off+4<=len(body) else None; continue
  m=re.fullmatch(r'mov(?:\.n)?\s+('+REG+r'),\s*('+REG+r')',ins)
  if m: regs[m.group(1)]=regs.get(m.group(2)); continue
  m=re.fullmatch(r'movi(?:\.n)?\s+('+REG+r'),\s*(-?0x[0-9a-fA-F]+|-?\d+)',ins)
  if m: regs[m.group(1)]=val(m.group(2)); continue
  m=re.fullmatch(r'(?:addi(?:\.n)?|addmi)\s+('+REG+r'),\s*('+REG+r'),\s*(-?0x[0-9a-fA-F]+|-?\d+)',ins)
  if m:
   d,s,i=m.groups(); x=regs.get(s); regs[d]=((x+int(i,0))&0xffffffff) if x is not None else None; continue
  m=re.fullmatch(r'slli(?:\.n)?\s+('+REG+r'),\s*('+REG+r'),\s*(0x[0-9a-fA-F]+|\d+)',ins)
  if m:
   d,s,n=m.groups(); x=regs.get(s); regs[d]=((x<<int(n,0))&0xffffffff) if x is not None else None; continue
  m=re.fullmatch(r'(?:or|and|xor|add|sub)(?:\.n)?\s+('+REG+r'),\s*('+REG+r'),\s*('+REG+r')',ins)
  if m:
   d,s,t=m.groups(); x,y=regs.get(s),regs.get(t)
   if x is None or y is None: regs[d]=None
   elif ins.startswith('or'): regs[d]=(x|y)&0xffffffff
   elif ins.startswith('and'): regs[d]=(x&y)&0xffffffff
   elif ins.startswith('xor'): regs[d]=(x^y)&0xffffffff
   elif ins.startswith('add'): regs[d]=(x+y)&0xffffffff
   else: regs[d]=(x-y)&0xffffffff
   continue
  m=re.fullmatch(r'(l32i|l16ui|l8ui|s32i|s16i|s8i)\s+('+REG+r'),\s*('+REG+r'),\s*(0x[0-9a-fA-F]+|\d+)',ins)
  if m:
   op,d,base,offs=m.groups(); b=regs.get(base)
   if b is not None:
    ea=(b+int(offs,0))&0xffffffff
    if ea in TARGETS: rows.append((pc,op,ea,ins))
   if op.startswith('l'): regs[d]=None
   continue
  # Calls change register windows; don't carry guessed values across them.
  if ins.startswith(('call','retw')): regs={}; continue
  # Kill the destination of unmodeled instructions that write a general register.
  first=ins.split(None,1)[0].split('.')[0] if ins else ''
  operands=ins.split(None,1)[1] if len(ins.split(None,1))>1 else ''
  mm=re.match(r'('+REG+r')\s*,',operands)
  if mm and first not in {'s32i','s16i','s8i','beq','bne','blt','bge','bltu','bgeu','bbci','bbsi','beqi','bnei','j','jx','ret','memw','isync','waiti','nop'}:
   regs[mm.group(1)]=None
 return rows

def main():
 out=['platform\tpc\toperation\teffective_address\tmeaning\tinstruction']; n=0
 for platform,(bodyrel,listingrel) in PLATFORMS.items():
  rows=scan((ROOT/bodyrel).read_bytes(),ROOT/listingrel); n+=len(rows)
  for pc,op,ea,ins in rows: out.append(f'{platform}\t0x{pc:05x}\t{op}\t0x{ea:08x}\t{TARGETS[ea]}\t{ins}')
 OUT.write_text('\n'.join(out)+'\n')
 print(f'{len(PLATFORMS)} firmware bodies; {n} exact target accesses; output {OUT.relative_to(ROOT)}')
 for p in PLATFORMS:
  rows=[r for r in out[1:] if r.startswith(p+'\t')]
  print(f'{p}: {len(rows)}')
  for r in rows: print('  '+r)
 print('Limit: simple, path-insensitive Xtensa constant propagation only; no indexed/arbitrary arithmetic, indirect pointers, or proof of runtime execution.')
if __name__=='__main__': main()
