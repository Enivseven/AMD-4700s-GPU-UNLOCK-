"""Static P5 calibration-to-limit dataflow. No hardware operations."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
q=next(p.glob('bc250*queues.json'))
d=Path(json.loads(q.read_text())['file']).read_bytes()
ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
def w(k):return struct.unpack_from('<I',d,k)[0]
def lit(k):
 assert ops[k].startswith('l32r ')
 return w(int(ops[k].split()[-1],16))
def seq(k,*items):
 for s in items:
  assert ops[k]==s,(hex(k),ops[k])
  k+=2 if s.split()[0].endswith('.n') else 3
seq(0x2c463,'l8ui a8, a5, 0x4c')
seq(0x2c490,'movi.n a10, 0x1d','call8 0x0001dd34','beqz.n a10, 0x0002c49a','call8 0x0002cac0')
seq(0x2cac6,'l8ui a8, a8, 0x14','bnez a8, 0x0002cc4b')
gates=lit(0x2c460)+76,lit(0x1dd37)+8,lit(0x2cac3)+20
print('required nonzero, bit29 set, zero',[(hex(k),hex(w(k))) for k in gates])
seq(0x2cacf,'call8 0x0002b2cc','call8 0x0002b094')
assert lit(0x2cacc)==w(lit(0x2cadb))==0x3f4ccccd
seq(0x2b2d2,'wfr f0, a2','movi.n a2, 0x1','s8i a2, a3, 0x80','ssi f0, a3, 0x7c')
seq(0x2b09d,'call8 0x0002af2c','call8 0x0002aff8')
seq(0x2af32,'call8 0x0002aa20')
seq(0x2aa23,'l8ui a8, a2, 0x48','lsi f0, a2, 0x44','l8ui a9, a2, 0x4a','beqz.n a8, 0x0002aa33','ssi f0, a2, 0x40')
base=lit(0x2af2f)
assert base==0x13400 and lit(0x2b2cf)==lit(0x2b2e3)==base-0x38
assert lit(0x2af35)+0x1cc==base+64
seq(0x2af38,'l32i a10, a2, 0x1cc','call8 0x00023cb8')
seq(0x2b2eb,'s8i a3, a2, 0x80','ssi f0, a2, 0x7c')
seq(0x2cc48,'call8 0x0002b2e0')
print('override',hex(base+68),'flag',hex(base+72),'limit',hex(base+64),'float',struct.unpack_from('<f',d,0x1813c)[0])
# The local software latch precedes the reply and the secondary command.
seq(0x2c454,'movi.n a10, 0x1','call8 0x0002c710')
assert ops[0x2c45d]=='call8 0x00000fa8'
assert lit(0x2c713)==lit(0x2c5e7)==0x1886c
assert ops[0x2c71e]=='s32i.n a2, a3, 0x0'
seq(0x2c5ea,'l32i.n a4, a4, 0x0','movi.n a3, 0x0','movi.n a2, 0x1','addi.n a4, a4, -0x1','movnez a2, a3, a4')
assert {a for a,s in ops.items() if s=='call8 0x0002c710'}=={0x2b0c7,0x2c456,0x2c5b9,0x2c6fb}
for a in (0x2b0c5,0x2c5b7,0x2c6f9):seq(a,'movi.n a10, 0x0','call8 0x0002c710')
seq(0x2c407,'call8 0x0002c5e4','beqz.n a10, 0x0002c444')
assert ops[0x2c444]=='movi a2, 0xfe'
seq(0x2c567,'mov.n a11, a2','call8 0x0002c404','bnez a10, 0x0002c5b7')
assert ops[0x2c55c]=='movi.n a10, 0x11'
seq(0x2c430,'s32i a2, a8, 0xa4','memw','l32i a2, a9, 0x21c','beqz.n a2, 0x0002c447','beqi a2, 0x1, 0x0002c447','bnei a2, 0x2, 0x0002c433')
print('latch',hex(lit(0x2c713)),'command',hex(lit(0x2c412)+0xa4),'response',hex(lit(0x2c40f)+0x21c))
assert not any(s.split(' ',1)[-1].startswith(('a5,','a7,')) for a,s in ops.items() if 0x2c466<a<0x2c5c2)
seq(0x2c5c2,'l8ui a12, a5, 0x4c','beqz.n a12, 0x0002c5d1','call8 0x0002c5e4','beqz.n a10, 0x0002c5d1','movi.n a13, 0x1','s8i a13, a7, 0x64')
print('additional DFLL read',hex(lit(0x2c460)+76),'conditional marker',hex(lit(0x2c466)+100))
marker=lit(0x2c466)+100
assert marker==lit(0x2b0cd)+0x164==lit(0x2b12c)+128
seq(0x2b0e5,'addmi a11, a9, 0x100','s8i a10, a11, 0x94','s8i a10, a11, 0x95','s8i a10, a11, 0x64')
assert ops[0x2b0d3]=='movi.n a10, 0x0'
seq(0x2b132,'movi.n a8, 0x0','s8i a8, a9, 0x80')
assert lit(0x2b28a)+128!=marker and lit(0x2bf1f)+100!=marker
assert lit(0x2b329)+128==lit(0x2b364)+12==marker
seq(0x2b334,'beqz.n a8, 0x0002b343','movi.n a10, 0x1','call8 0x0002c814')
seq(0x2c81e,'bnei a2, 0x1, 0x0002c826','movi.n a11, 0x2','j 0x0002c830')
seq(0x2c830,'movi.n a10, 0x14','movi.n a12, 0x0','movi.n a13, 0x0','call8 0x0002c404')
print('marker clear sites 0x2b0ee 0x2b134; conditional command 0x14 argument 2')
def fp(k):return struct.unpack_from('<f',d,k)[0]
assert fp(lit(0x2ca5b))==0 and abs(fp(lit(0x2c924))+0.8)<1e-6
assert lit(0x2c8f1)==0x13380
seq(0x2ca93,'lsi f1, a2, 0x1a0','olt.s b3, f0, f1','lsi f2, a2, 0x1a8','bf b3, 0x0002caa8','olt.s b4, f0, f2','bf b4, 0x0002caa8','s8i a9, a4, 0x14')
for delta in (0,0x54):
 assert lit(0x2cc53+delta)==0x13200 and lit(0x2cc56+delta)==0x13380
 seq(0x2cc59+delta,'l16ui a9, a3, 0x1fc','wfr f0, a2','l8ui a8, a8, 0x14',f'beqz.n a9, 0x{0x2cc6d+delta:08x}','mov.n a2, a9','retw.n','sub a2, a10, a11','retw.n')
 assert fp(0x18144)==1024 and abs(fp(0x1809c)-1.8)<1e-6
 seq(0x2cc81+delta,'l32r a9, 0x00018144','wfr f6, a9','mul.s f5, f6, f0','l32r a11, 0x0001809c','rfr a10, f5','call8 0x0003acf8','wfr f7, a10','utrunc.s a10, f7, 0x0','l32i a11, a3, 0x1f8')
for i,t in enumerate(json.loads(q.read_text())['queues']):
 for e in t['entries']:
  if e['handler'] in (0x2b970,0x2b988,0x2ccf8):print('P5',i,hex(e['message_id']),hex(e['handler']))
print('positive slopes gate 0x13394, fallback 1024*x/1.8')
for path in sorted(p.glob('*-queues.json')):
 pair={e['message_id']:e['handler'] for e in json.loads(path.read_text())['queues'][3]['entries']}
 assert (pair[101],pair[102])==((0x2b970,0x2b988) if path==q else (None,None))
