"""Find post-training handoff across decompressed ABL stages."""
from pathlib import Path
import zlib,struct,hashlib
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
sel=(0x1f4,0x235,0x227,0x20c)
def imm(i):
 return (0xF240|((i>>1)&0x400)|(i>>12),((i>>8&7)<<12)|0x100|(i&255))
keys=[struct.pack('<HH',*imm(i)) for i in sel]
seen=set()
for p in sorted(Path('extracted/psp').glob('*/ABL?~*')):
 d=p.read_bytes()
 if d[0x48:0x4c]!=b'\1\0\0\0':
  print('skipped',p);continue
 b=zlib.decompress(d[256:])
 assert len(b)==struct.unpack_from('<I',d,0x50)[0]
 key=(p.name[:4],hashlib.sha256(b).hexdigest())
 if key in seen:continue
 seen.add(key)
 hits=[a for a in range(0,len(b)-4,2) if b[a:a+4] in keys]
 clusters=[a for a in hits if all(k in b[a:a+256] for k in keys)]
 print(p.parent.name,key[0],key[1][:10],len(hits),list(map(hex,clusters)))
 if key[0]!='ABL4':continue
 dst=b.index(b'Mission Mode Config')-1
 adr,=[i for i in range(dst-1024,dst,2) if b[i+1]==0xa2 and ((i+4)&~3)+4*b[i]==dst]
 loop=b.rfind(bytes.fromhex('95f84b00'),adr-140,adr)
 if loop<0:loop=b.rfind(bytes.fromhex('94f84b00'),adr-140,adr)
 assert loop>0
 ops=list(md.disasm(b[loop:adr],loop))
 print('path',hex(loop),hex(adr),[x.op_str for x in ops if x.mnemonic=='bl'])
 print([(x.mnemonic,x.op_str) for x in ops[:5]])
 assert ops[0].op_str=='r0, [r4, #0x4b]' and ops[2].mnemonic in ('bhi','bhi.w')
 assert ops[-2].op_str=='r0, #4' and ops[-1].op_str=='r1, #0'
 if p.parent.name.startswith('4700s'):
  assert len(ops)==5 and not clusters
 else:
  assert len(clusters)==1
  calls=[i.op_str for i in ops if i.mnemonic=='bl']
  assert len(calls)==6 and len(set(calls[1:5]))==1
  assert [int(i.op_str.split('#')[1],0) for i in ops if i.mnemonic=='movw' and i.op_str.startswith('r1,')]==list(sel)
  assert any(i.mnemonic=='lsrs' and i.op_str=='r0, r0, #2' for i in ops)
import runpy
parse=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse']
ipd=parse(Path('logs/ssd-evidence/bc250-reference-ipd.bin'))
assert ipd['binary']['checksum_ok'] and ipd['binary']['tables'][0]['checksum_ok']
for name,index in [('CLKB',0x17e72),('GC',0x2770)]:
 record,=[x for x in ipd['ips'] if x['name']==name and x['instance']==0]
 off=index-int(record['bases'][0],16)
 print(name,record['version'],record['bases'],hex(index*4),hex(off))
 assert off=={'GC':0x1510,'CLKB':0x72}[name]
