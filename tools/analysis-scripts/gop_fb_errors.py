"""Simulate graphics failures and incomplete firmware framebuffer reads."""
import io, contextlib
from gop_compare_commands import run,rom,Path
live=Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:104+len(rom)]
def pair(d):return b''.join(d[p:p+1024] for p in (0x992e,0x9dce))
data=pair(live)
base=0x90000000-2048
for board in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
    for limit in (513,0,1,2,17,257):
        reads=[]
        def fail(w,r):
            if 0xa000<=r<0xb000:return True
            if base<=r<base+2048 and not w:
                reads.append(r)
                return len(reads)>limit
            return False
        with contextlib.redirect_stdout(io.StringIO()):
            events,d=run(*board,-2,0,data,fail_io=fail)
        out=pair(d)
        writes=[e for e in events if e[0] and e[1]]
        if limit==513:
            assert out==data
            ref=writes
        good=max(0,limit-1)*4
        expected=pair(rom) if not limit else data[:good]+data[max(0,good-4):max(4,good)]*((2048-good)//4)
        assert out==expected and writes==ref and len(reads)==(513 if limit else 1)
        print(board[0],limit,len(reads),out==pair(rom),out==data,sum(a!=b for a,b in zip(out,data)),writes==ref,out[:16].hex())
