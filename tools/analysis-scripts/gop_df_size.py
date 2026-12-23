"""Cross-check DF data and advertised memory size independently in native GOPs."""
import contextlib, io
from gop_compare_commands import run
boards=[('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]
targets=(0xa8d0,0xa8d4,0x684d0,0x684d4)
for first in (0,1,0xffffffff):
    baseline=None
    for size in (32,256,512,1024,2048):
        traces=[]
        for board in boards:
            with contextlib.redirect_stdout(io.StringIO()):
                events=run(*board,-1,0,mib=size,override=(144,0x1d098,first))[1]
            traces.append(events)
        assert traces[0]==traces[1]
        assert events[143]==(1,0x1d05c,0x100111)
        writes=[(r,v) for w,r,v in events if w and r in targets]
        assert writes==(list(zip(targets,[first,0,first,0])) if first&1 else [])
        if baseline is None: baseline=events
        assert [(w,r) for w,r,v in baseline]==[(w,r) for w,r,v in events]
        print(hex(first),size,len(events),len(writes),'changed vs 32 MiB',sorted({hex(r) for (w,r,v),b in zip(events,baseline) if v!=b[2]}))
