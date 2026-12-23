"""Resolve callback direction by tracking the actual state word updated on success."""
from pathlib import Path
import struct,json
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(pc):return word(int(ops[pc].split(', ')[1],0))
 delta=next(k for k,v in ops.items() if v=='l32i a8, a4, 0x110')-0x1d4f4
 base=lit(0x1d452+delta)
 for pc,s in {0x1d47b:'addx4 a2, a2, a11',0x1d47e:'l32i.n a10, a2, 0x8',0x1d480:'l32i.n a15, a2, 0x0',0x1d485:'srl a10, a10',0x1d488:'srl a15, a15',0x1d48b:'extui a9, a15, 0x0, 0x1',0x1d48e:'extui a14, a10, 0x0, 0x1',0x1d497:'l32i.n a10, a4, 0x10',0x1d49c:'callx8 a10',0x1d4b5:'or a14, a9, a14',0x1d4b8:'s32i.n a14, a2, 0x8',0x1d4f7:'callx8 a8',0x1d510:'xor a15, a9, a15',0x1d515:'and a14, a14, a15',0x1d518:'s32i.n a14, a2, 0x8'}.items():
  assert ops[pc+delta]==s,(name,hex(pc),ops[pc+delta])
 for pc,branch,target in [(0x1d491,'bbci a15, 0x0',0x1d4ee),(0x1d494,'bbsi a10, 0x0',0x1d4ee),(0x1d4ee,'bnez a9',0x1d4c1),(0x1d4f1,'beqz a14',0x1d4c1),(0x1d4a6,'bnei a10, 0x1',0x1d4e1),(0x1d507,'bnei a10, 0x1',0x1d51f)]:
  assert ops[pc+delta]==f'{branch}, 0x{target+delta:08x}'
 assert d[0x1d50e+delta:0x1d510+delta]==bytes.fromhex('7cff')
 print(name,hex(base),'movi',d[0x1d50e+delta:0x1d510+delta].hex(),'initial',d[base:base+16].hex())
 for bit in (1,6,7,31,34):
  print(bit,'set',hex(word(base+16+4*bit)),'clear',hex(word(base+272+4*bit)))
 assert lit(0x1d614+delta)==base and ops[0x1d617+delta]=='l32i.n a8, a8, 0x8'
 if name=='bc250':
  print('set slot',hex(lit(0x1b1e7)+4*22),hex(lit(0x2aeee)),'clear',hex(lit(0x1b1fa)))
 else:
  cb=word(base+16+4*34)
  assert ops[cb+0x96]=='movi.n a10, 0x10'
  print('34 set target',hex(lit(cb+0x98)))
 # Follow the successful path through serialization of both state words.
 if name!='bc250':
  cb=word(base+16+4*6)
  assert [ops[cb+k] for k in (0,3,5)]==['entry a1, 0x20','movi.n a2, 0x1','retw.n']
 p=0x1d3d7+delta+0x168
 assert lit(0x1d49f+delta)==base
 for k,s in [(3,'mov.n a4, a11'),(5,'movi.n a10, 0x2'),(7,'l32i a9, a9, 0x0'),(13,'l32i.n a10, a4, 0x8'),(15,'addi.n a9, a9, 0x4'),(20,'addi.n a4, a4, 0x4'),(40,'retw.n')]:
  assert ops[p+k]==s,(name,k,ops[p+k])
 for i,k in enumerate((17,25,31,37)):
  assert ops[p+k]==f's8i a10, a9, {hex(16+i)}'
  if i: assert ops[p+k-3]=='srli a10, a10, 0x8'
 print('status copy',hex(p),'pointer cell',hex(lit(p)),'offsets 0x14..0x1b')
 ptr=word(lit(p))
 assert ptr==0x3010f00
 getter=0x1d60c+delta
 assert ops[getter+5]=='call8 0x00001014' and ops[getter+16]=='s32i.n a8, a10, 0x0'
 print('serialized destination',hex(ptr+20),hex(ptr+27),'getter',hex(getter),'queue index/message/required mask',[(i,hex(e['message_id']),d[e['entry_offset']+9]&127) for i,t in enumerate(json.loads(q.read_text())['queue_table_raw']) for e in next(a for a in json.loads(q.read_text())['queues'] if a['queue_start']==t)['entries'] if e['handler']==getter])
 assert [ops[0x1014+k] for k in (6,9,12)]==['addx2 a2, a2, a2','addx4 a2, a2, a3','l32i.n a2, a2, 0xc']
 print('q3 argument',hex(word(lit(0x1017)+12*3+12)))
