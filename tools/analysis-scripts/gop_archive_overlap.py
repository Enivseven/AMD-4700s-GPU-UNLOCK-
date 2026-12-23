"""Model only addresses observed all ones, pooling independent C03 captures."""
from gop_compare_commands import run,Path
import json,io,contextlib
p=Path('logs/ssd-evidence')
paired=json.loads((p/'paired-mmhub-gfxhub-fb-readonly.json').read_text())
runs=[e['values'] for e in map(json.loads,(p/'combined-c03-gate-run.jsonl').read_text().splitlines()) if 'values' in e]
stuck={int(k,16) for row in runs+[paired['0x13fd']] for k,v in row.items() if v=='0xffffffff'}
assert stuck=={0x8008,0x801c,0xa5ac,0xa600,0xa604}
for board in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
    for s in [set(),stuck,*[{r} for r in sorted(stuck)]]:
        with contextlib.redirect_stdout(io.StringIO()):
            _,events,flag,status=run(*board,-2,0,initial_regs={0x6a15c:0x460},stuck=s)
        if not s:
            ref=events
            print(board[0],[(i,w,hex(r),hex(v)) for i,(w,r,v) in enumerate(ref) if r in stuck])
        assert [(w,r) for w,r,v in events]==[(w,r) for w,r,v in ref]
        print(sorted(map(hex,s)),flag,status,[(i,hex(r),hex(b[2]),hex(v)) for i,(b,(w,r,v)) in enumerate(zip(ref,events)) if w and b[2]!=v])
