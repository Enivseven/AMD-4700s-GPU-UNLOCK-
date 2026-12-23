"""Inject protocol errors instead of successful PCI reads returning all ones."""
import contextlib,io
from gop_compare_commands import run
for board in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
    for mode in ('control','ones','read','write','both'):
        def fail(w,r):
            return 0xa000<=r<0xb000 and mode in ('both','write' if w else 'read')
        with contextlib.redirect_stdout(io.StringIO()):
            tables,events,flag,status=run(*board,-3 if mode=='ones' else -2,0,fail_io=fail)
        if mode=='control': base=events
        same=[x[:2] for x in base]==[x[:2] for x in events]
        changes=[hex(r) for (w,r,v),b in zip(events,base) if w and v!=b[2]] if same else None
        print(board[0],mode,'failures',sum(fail(w,r) for w,r,v in events),'flag/AL',flag,status,'events',len(events),'changed writes',changes)
