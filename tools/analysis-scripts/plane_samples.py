"""Static count of explicit samples in two-pass SMU conversion helpers."""
from pathlib import Path
import struct,json,re
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 row,=[r.split() for r in (p/'svi-window.txt').read_text().splitlines() if r.startswith(name+' 0x115a010 ')]
 start=int(row[4],16)-3
 assert ops[start]=='entry a1, 0x30'
 end=min(pc for pc in ops if pc>start and ops[pc]=='retw.n')
 block=[s for pc,s in ops.items() if start<=pc<=end]
 assert 'movi.n a2, 0x2' in block and 'mov a4, a1' in block
 assert f'loopgtz a2, 0x{end:08x}' in block
 assert 'addi.n a4, a4, 0x4' in block
 assert 'mul.s f3, f4, f5' in block
 samples=[s for s in block if 's32i' in s and ', a1,' in s]
 assert len(samples)==(2 if name=='bc250' else 1)
 assert not any(s.startswith('call') for s in block)
 ptr=struct.pack('<I',start)
 print(name,hex(start),hex(end),samples,'direct calls',sum(s==f'call8 0x{start:08x}' for s in ops.values()),'aligned pointers',[hex(i) for i in range(0,len(d)-3,4) if d[i:i+4]==ptr])
 pool,=[i for i in range(0,len(d)-3,4) if d[i:i+4]==ptr]
 site,=[pc for pc,s in ops.items() if s==f'l32r a11, 0x{pool:08x}']
 assert ops[site-2]=='movi.n a10, 0xd' and ops[site+3]=='call8 0x0001b1e4'
 assert ops[0x1b1ea]=='addx4 a4, a2, a4' and ops[0x1b1ed]=='s32i.n a3, a4, 0x0'
 print('slot 13 registration',hex(site))
