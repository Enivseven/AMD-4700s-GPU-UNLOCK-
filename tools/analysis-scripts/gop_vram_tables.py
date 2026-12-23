"""Model BC VFCT-derived inputs, without assuming these bytes came from VRAM."""
from gop_compare_commands import run,rom,Path
live=Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:104+len(rom)]
offsets=(0x992e,0x9dce)
def pair(d):return b''.join(d[p:p+1024] for p in offsets)
assert len(live)==len(rom) and pair(live)[1024:]==bytes(1024)
for mib in (256,512):
 for driver in [('4700s-c03',0x7cd4,0xe768,0xb998,0xba22),('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655)]:
  for case,data in [('bad',bytes(4)+pair(live)[4:]),('live',pair(live))]:
   io,d=run(*driver,-3,0,data,mib)
   reads=[r for w,r,v in io if not w and r>=0x80000000]
   addr=0x80000000+(mib<<20)-2048
   print(case,mib,len(reads),hex(reads[0]),pair(d)==data,'diff live',[(hex(i),x,y) for i,(x,y) in enumerate(zip(d,live)) if x!=y][:30])
   assert reads==[addr]+(list(range(addr,addr+2048,4)) if case=='live' else [])
   assert pair(d)==(data if case=='live' else pair(rom))
   writes=[(r,v) for w,r,v in io if w and r!=0]
   if case=='bad':baseline=writes
   else:
    assert writes==baseline
    assert {i for i,(x,y) in enumerate(zip(d,live)) if x!=y}<={0x21,*range(0x9926,0x992c)}
    assert int.from_bytes(d[0x9926:0x992a],'little')==mib*1024-32
    assert d[0x992a:0x992c]==b'\x20\0'
