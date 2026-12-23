"""Join P5 sampler stores and metrics loads using two distinct literal bases."""
import struct,json,re,ctypes
from pathlib import Path
p=Path('logs/xtensa')
d=Path(json.loads((p/'bc250-smu0587-queues.json').read_text())['file']).read_bytes()
ops={int(a,16):s for a,n,s in (l.split('\t') for l in (p/'bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
def literal(pc):
 return struct.unpack_from('<I',d,int(ops[pc].split(', ')[1],0))[0]
def check(start,end,expected):
 got=[op for pc,op in ops.items() if start<=pc<=end]
 assert got==expected.split(';'),got
check(0x263e8,0x263fc,'addi a3, a3, 0x14;olt.s b0, f1, f4;movf.s f4, f1, b0;mul.s f3, f4, f5;addi.n a4, a4, 0x4;ssi f5, a3, 0x1e8;ssi f4, a3, 0x1ec;ssi f3, a3, 0x1f0')
check(0x29ee1,0x29f13,'loopgtz a11, 0x00029f16;addx4 a15, a9, a2;addi.n a11, a9, 0x1;addx4 a12, a9, a9;addx4 a12, a12, a13;lsi f13, a12, 0x1fc;lsi f14, a12, 0x1f8;lsi f15, a12, 0x200;mul.s f12, f15, f0;mul.s f11, f14, f0;mul.s f10, f13, f0;extui a9, a11, 0x0, 0x8;utrunc.s a14, f12, 0x0;utrunc.s a10, f11, 0x0;utrunc.s a8, f10, 0x0;s32i a10, a15, 0x50;s32i a8, a15, 0x58;s32i a14, a15, 0x60')
assert ops[0x29ec5]=='movi.n a9, 0x0' and ops[0x29ecd]=='movi.n a11, 0x2'
assert struct.unpack_from('<f',d,literal(0x29ecf))[0]==1000
linux=Path('sources/linux-6.19.10')
h=(linux/'smu11_driver_if_cyan_skillfish.h').read_text().split('typedef struct SmuMetricsTable_t {')[1].split('}')[0]
class Metrics(ctypes.Structure):
 _fields_=[(name,getattr(ctypes,'c_uint'+bits)*int(count or 1)) for bits,name,count in re.findall(r'uint(16|32)_t\s+(\w+)(?:\[(\d+)\])?;',h)]
driver=(linux/'cyan_skillfish_ppt.c').read_text()
assert 'average_gfx_power = metrics.Current.Power[1]' in driver and 'metrics->Current.Voltage[1]' in driver
for i in range(2):
 src=literal(0x2639b)+(0x210,0x20c)[i]
 assert ops[(0x263a1,0x263b4)[i]].endswith(('a8, 0x210','a8, 0x20c')[i])
 for j,name in enumerate(('Voltage','Current','Power')):
  dest=literal(0x263c2)+20*(i+1)+0x1e8+4*j
  assert dest==literal(0x29ede)+20*i+0x1f8+4*j
  offset=getattr(Metrics,name).offset+4*i
  assert offset==0x50+8*j+4*i
  print(hex(src),hex(dest),hex(offset),name,i,('VDDCR_VDD','VDDCR_GFX')[i])
