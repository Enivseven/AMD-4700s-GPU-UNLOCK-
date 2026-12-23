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
 from smu_literal_paths import trace
 from p5_snapshot_defaults import names as gc_names
 names={addr:','.join(labels) for addr,labels in gc_names().items() if any(k.startswith(('mmSCRATCH_REG','mmCP_','mmRLC_GPU_CLOCK','mmGRBM_STATUS','mmCC_GC_SHADER_ARRAY_CONFIG','mmGC_USER_SHADER_ARRAY_CONFIG','mmRLC_SMU_SAFE_MODE','mmRLC_GTS_OFFSET','mmRLC_HYP_SEMAPHORE_2')) for k in labels)}
 assert names[0x1130100]=='mmSCRATCH_REG0'
 hits=trace(names,ops,sizes,lit)
 print(p.name,len(names),'targets',len(hits),'paths')
 for t,pc,origin,s in sorted(hits):print(names[t],hex(t),hex(pc),hex(origin),s)
 for addr,n in names.items():
  if struct.pack('<I',addr) in d and not any(t==addr for t,*_ in hits):print('literal only',n,hex(addr))
