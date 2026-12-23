"""Verify archived module relocations and ATOM command closure offline."""
import re,sys,subprocess,hashlib
from pathlib import Path
p,=Path('logs/ssd-evidence').glob('*.ko')
def obj(*args):return subprocess.check_output(['objdump',*args,str(p)],text=True)
print(p,hashlib.sha256(p.read_bytes()).hexdigest())
sec={s[1]:(int(s[3],16),int(s[5],16)) for l in obj('-h').splitlines() if (s:=l.split()) and s[0].isdigit() and s[1] in ('.text','.rodata')}
sym={s[-1]:(int(s[0],16),int(s[-2],16)) for l in obj('-t').splitlines() if (s:=l.split()) and s[-1] in ('opcode_table','atom_op_delay','atom_op_calltable')}
base,size=sym['opcode_table'];assert size==127*16
rel=obj('-r','-j','.rodata')
buf=p.read_bytes()
for op,name,arg in [(80,'atom_op_delay',1),(81,'atom_op_delay',0),(82,'atom_op_calltable',0)]:
 off=base-sec['.rodata'][0]+16*op
 add=int(re.search(rf'^{off:016x}\s+R_X86_64_64\s+\.text\+0x(\w+)',rel,re.M)[1],16)
 pos=sec['.rodata'][1]+off+8
 assert sec['.text'][0]+add==sym[name][0] and int.from_bytes(buf[pos:pos+4],'little')==arg
 print(hex(op),hex(off),name,hex(sym[name][0]),arg)
a,n=sym['atom_op_delay']
asm=obj('-dr','--start-address='+hex(a),'--stop-address='+hex(a+n))
assert all(x in asm for x in ['test   %edx,%edx','jne    45b43','movzbl %bl,%edi','__udelay-0x4'])
Path('disassembly/linux-aux-delay.asm').write_text(asm)
todo=[0];seen=set()
while todo:
 t=todo.pop()
 if t in seen:continue
 seen.add(t)
 rows=[l.split() for l in subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',str(t)],text=True).splitlines()]
 calls=[int(r[3][2:],16) for r in rows if r[1]=='calltable']
 assert not any(r[1]=='delay' for r in rows)
 print('table',t,'instructions',len(rows),'calls',calls)
 todo.extend(calls)
assert seen=={0,6,22,24,25,26,61}
def decode(path):
 s=Path(path).read_text().split('opcode_table[ATOM_OP_CNT] = {')[1].split('};')[0]
 return re.findall(r'{\s*(\w+),\s*(\w+)',s)
x=decode('sources/atom-v6.12.c')
assert x==decode('sources/linux-6.19.10/atom.c') and x[81]==('atom_op_delay','ATOM_UNIT_MICROSEC')
print('matching source dispatch entries',len(x))
