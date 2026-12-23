"""Model the condition of a single poll iteration. Never accesses hardware."""
from pathlib import Path
import re,json
p=Path('logs/xtensa')
capture=[json.loads(line) for line in Path('logs/ssd-evidence/combined-c03-gate-run.jsonl').read_text().splitlines()]
snaps=[j['values'] for j in capture if 'values' in j]
assert len(snaps)==4
assert all(int(s[k],16)==0xffffffff for s in snaps for k in ('0x8008','0x801c','0xa5ac','0xa600'))
print('build site guard bit zero ones only_bit all_except_bit')
for name,checks in [('bc250-smu0587',[(0x23947,'clock25'),(0x2a32d,'request'),(0x2be75,'command')]),('c03-smu046d',[(0x282d0,'command')])]:
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in (p/(name+'-body.instructions.tsv')).read_text().splitlines()[1:])}
    for pc,label in checks:
        cond,reg,bit,target=re.fullmatch(r'bb([cs])i (a\d+), (0x\w+), (0x\w+)',ops[pc]).groups()
        assert int(target,16)==pc-6 and ops[pc-6]=='memw' and ops[pc-3].startswith('l32i '+reg+',')
        bit=int(bit,16)
        mask=1<<bit
        def step(value):
            loop=bool(value&mask)==(cond=='s')
            return 'repeat' if loop else 'advance'
        print(name,hex(pc),label,bit,*(step(x) for x in (0,0xffffffff,mask,0xffffffff^mask)))
        assert step(0)!=step(0xffffffff) and step(mask)==step(0xffffffff)
