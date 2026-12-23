"""Literal screen of archived companion images, plus sender-side access tracing."""
from pathlib import Path
from collections import Counter
import hashlib,struct,json
from smu_literal_paths import trace
seen=set();counts=Counter()
for p in sorted(Path('extracted/psp').rglob('*')):
 if not p.is_file() or p.suffix in ('.md','.json','.txt','.tsv','.csv'):continue
 d=p.read_bytes()
 digest=hashlib.sha256(d).hexdigest()
 if digest in seen:continue
 seen.add(digest)
 kind=p.name.split('~')[0] if '~' in p.name else ('ABL-derived' if 'abl-' in str(p) else 'other')
 counts[kind]+=1
 if kind=='SMU_OFF_CHIP_FW_2':
  body=d[256:-256]
  print('secondary',p,len(body),hex(int.from_bytes(body[:4],'little')),sum(x!=0 for x in body[8:-4]),body[-4:].hex())
 for a in [0x1210600,0x1210700,0x1210704,0x1210718]:
  marker=struct.pack('<I',a)
  if marker in d:print('literal',hex(a),p,hex(d.index(marker)),d.count(marker))
print('unique files',len(seen),counts)
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 rows=[l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]]
 ops={int(a,16):s for a,n,s in rows};sizes={int(a,16):int(n) for a,n,s in rows}
 def lit(i):return struct.unpack_from('<I',d,int(ops[i].split()[-1],16))[0]
 hits=trace([0x1210700,0x1210704,0x1210718],ops,sizes,lit)
 print(p.stem,len(hits))
 for addr,pc,origin,s in sorted(hits):print(hex(addr),hex(pc),hex(origin),s)
 site,=[k for k,s in ops.items() if s=='call8 0x00001070']
 assert ops[site-10]=='movi a10, 0xfe' and ops[site-2]=='s32i.n a8, a1, 0x0'
 print('nonwaiting FE',hex(site),hex(lit(site-5)))
 stores={k for addr,k,_,s in hits if addr==0x1210718 and s.startswith('s32i')}
 assert stores=={0x10a1,0x1101,0x1b459,0x1b4b3}
