"""Decode address/size candidates from the two linked AMI variable chains."""
from pathlib import Path
import struct
M=1<<20
def chain(d,name,fmt):
    start=d.index(name+b'\0',0x7f00,0x8800)-11
    i=start
    while True:
        assert d[i:i+4]==b'NVAR'
        length,=struct.unpack_from('<H',d,i+4)
        head=12+len(name) if i==start else 10
        assert d[i+9]==(0x82 if i==start else 0x88)
        yield i,struct.unpack(fmt,d[i+head:i+length])
        delta=int.from_bytes(d[i+6:i+9],'little')
        if delta==0xffffff:break
        assert delta>=length
        i+=delta
hist=[]
for f in ['read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM']:
    d=(Path('recovery-dec06')/f).read_bytes()[:131072]
    rows=list(zip(chain(d,b'NBMemoryLength','<QQ'),chain(d,b'AmiMemInfo','<IIQQQQ'),strict=True))
    hist.append(rows)
    print(f,len(rows))
    for (i,(lo,hi)),(j,vals) in rows:
        assert j==i+(42 if i==0x8152 else 26)
        print(hex(i),hex(j),'NB MiB',lo//M,hi//M,'AMI',*map(hex,vals))
assert hist[0]==hist[1]==hist[2][:-1] and hist[2]==hist[3]
(_, (lo,hi)),(_, (a,b,c,e,g,h))=hist[2][-1]
assert lo+M==0xd000000 and c==1<<32 and e==hi==0x37f300*4096
assert a+b==0x80000000 and b==224*M and g+h+16*M==a
for row in hist[2][-4:]:
    (_, (x,y)),(_,vals)=row
    print('NB sum MiB',(x+y)//M,'UMA candidate',hex(vals[-2]),vals[-1]//M)
