"""Follow literal-derived pointers through forward branches, copies and immediate adds."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(p.read_text());d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(x):return struct.unpack_from('<I',d,x)[0]
 def lit(pc):
  x=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  assert d[pc]&15==1 and int(ops[pc].split()[-1],16)==x
  return word(x)
 sizes={int(a,16):int(n) for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 names={0x1128000+4*int(v,16):name for line in Path('sources/gc_10_1_0_offset.h').read_text().splitlines() if line.startswith(('#define mmRLC_SMU_', '#define mmSMU_RLC_', '#define mmRLC_PG_CNTL ', '#define mmRLC_MAX_PG_WGP ')) and 'BASE_IDX' not in line for _,name,v in [line.split()]}
 from smu_literal_paths import trace
 hits=trace(names,ops,sizes,lit)
 print(p.name)
 for t,pc,origin,s in sorted(hits):print(names[t],hex(t),hex(pc),hex(origin),s)
 if p.name.startswith('bc'):
  assert {names[t] for t,pc,_,_ in hits if 0x2c404<=pc<0x2c44c}=={'mmRLC_SMU_COMMAND','mmSMU_RLC_RESPONSE',*(f'mmRLC_SMU_ARGUMENT_{i}' for i in range(1,4))}
 if p.name.startswith('bc'):
  for target in (0x2c3ac,0x2c404):
   direct=[i for i in range(len(d)-2) if d[i]&15==5 and (i&~3)+4+4*(int.from_bytes(d[i:i+3],'little',signed=True)>>6)==target]
   decoded=[i for i,s in ops.items() if s==f'call8 0x{target:08x}']
   print('target',hex(target),'raw calls',*[hex(i) for i in direct],'literal count',d.count(struct.pack('<I',target)))
   assert sorted(decoded)==direct
  for call,arg,lo,hi in [(0x2cb07,0x19f,0x98,0x9c),(0x2cb5c,0x249,0x9a,0x9e)]:
   assert ops[call]=='call8 0x0002c404'
   before=[s for a,s in ops.items() if call-16<=a<call]
   assert 'movi.n a10, 0x18' in before and f'movi a11, {hex(arg)}' in before
   for off,reg,shift in [(lo,'a13',0),(hi,'a12',16)]:
    at,=[a for a,s in ops.items() if call<a<call+50 and s==f's16i {reg}, a5, {hex(off)}']
    assert ops[at-3]==f'extui {reg}, {reg}, {hex(shift)}, 0xa'
    assert any(pc==at-6 and names[t]=='mmRLC_SMU_MESSAGE' for t,pc,_,_ in hits)
   print('command 0x18',arg,'10-bit fields',hex(lit(0x2cb12)+lo),hex(lit(0x2cb12)+hi))
  for pc,s in {0x2b523:'bgeu a8, a10, 0x0002b530',0x2b521:'movi.n a8, 0x12',0x2b533:'call8 0x0002b564',0x2b573:'beq a8, a2, 0x0002b5ca',0x2b576:'call8 0x0002c5e4',0x2b579:'beqz a10, 0x0002b5ca',0x2b596:'bnei a12, 0x2, 0x0002b590',0x2b599:'movi.n a10, 0x8',0x2b5aa:'movi a15, -0x100',0x2b5c7:'s8i a2, a3, 0x7f',0x2c454:'movi.n a10, 0x1',0x2c456:'call8 0x0002c710',0x2c45d:'call8 0x00000fa8',0x2c484:'call8 0x0002b564',0x2c71e:'s32i.n a2, a3, 0x0'}.items():assert ops[pc]==s
  assert lit(0x2c713)==lit(0x2c5e7)
  assert lit(0x2b56d)==lit(0x2b536)
  print('WGP latch',hex(lit(0x2c713)),'cache',hex(lit(0x2b56d)+127),'table',hex(lit(0x2c469)+65),'stride',100)
  print('WGP callers',*[hex(i) for i,s in ops.items() if s=='call8 0x0002b564'])
