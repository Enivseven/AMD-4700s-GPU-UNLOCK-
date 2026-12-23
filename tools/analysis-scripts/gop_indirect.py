"""Robin5 static classification, no hardware operations."""
from pathlib import Path
from collections import Counter
import re,subprocess,sys
asm=Path('disassembly/rom-dispatch/Robin5.asm').read_text().splitlines()
idx={int(m[1],16):i for i,l in enumerate(asm) if (m:=re.match(r'\s*([a-f0-9]+):',l))}
counts=Counter()
for row in Path('logs/xtensa/gop-late-paths.txt').read_text().splitlines():
 if not row.startswith('indirect'):continue
 pc=int(row.split()[1],16);i=idx[pc];op=asm[i].split('\t')[-1]
 assert 'call' in op or 'jmp' in op
 r=op.split('[')[1].split(']')[0].split('+')[0]
 prev=next((l for l in reversed(asm[i-32:i]) if re.search(r'\bmov +'+r+',',l)),'')
 if 0x6ab8<=pc<0x6e00:kind='PCI-memory'
 elif '# 0xe1b8' in prev:kind='BootServices'
 elif '# 0xe1c8' in prev:kind='RuntimeServices'
 else:kind='protocol-candidate'
 counts[kind]+=1
 print(hex(pc),kind,op,prev.strip())
print(counts)
assert sum(counts.values())==59
for row in Path('logs/xtensa/gop-late-paths.txt').read_text().splitlines():
 if not row.startswith('ATOM '):continue
 t=row.split()[1]
 for line in subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',t],text=True).splitlines():
  pc,op,arg,raw,_=line.split()
  if arg=='ATOM_ARG_WS' and raw[4:6]=='48' or op=='setregblock':print('BASE',t,pc,op,raw)
