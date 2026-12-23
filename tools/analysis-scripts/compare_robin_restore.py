"""Check P5 instruction boundaries and relocated calls/literals against public P3."""
from pathlib import Path
from hashlib import sha256
p=Path('logs/xtensa')
def body(v):
    f,=Path('extracted/psp').glob(f'Robin{v}.*/SMU_OFFCHIP_FW*')
    b=f.read_bytes()[256:-256]
    assert len(b)==262144
    print(f,sha256(b).hexdigest())
    return b
old,new=map(body,(3,5))
def word(b,i):
    assert 0<=i<=len(b)-4
    return int.from_bytes(b[i:i+4],'little')
def call(b,i):
    n=word(b,i)
    assert n&63==37
    return (i&~3)+4+4*((((n>>6)&262143)^131072)-131072)
def literal(b,i):
    return word(b,((i+3)&~3)+4*(((word(b,i)>>8)&65535)-65536))
def wrapper(b):
    d=word(b,word(b,0xb88)+0x208)+27*8
    assert b[d+5]==0
    return word(b,d)
ins={}
for line in (p/'bc250-smu0587-body.instructions.tsv').read_text().splitlines():
    a,n,s=line.split('\t')
    if a.startswith('0'):ins[int(a,16)]=int(n),s
def check(i,j,size):
    end=i+size
    counts=[0,0,0,0]
    while i<end:
        n,s=ins[i]
        if s.startswith('call8 '):
            assert call(new,i)==int(s.split()[1],16)
            print(f'call {i:x}->{call(new,i):x} / {j:x}->{call(old,j):x}')
            counts[1]+=1
        elif s.startswith('l32r ') and new[i]==old[j]:
            x,y=literal(new,i),literal(old,j)
            assert x==word(new,int(s.split()[-1],16))
            if x!=y:print(f'literal {i:x}: {x:x} / {j:x}: {y:x}')
            counts[2]+=1
        elif new[i:i+n]==old[j:j+n]:counts[0]+=1
        else:
            print('DIFF',hex(i),s,old[j:j+n].hex())
            counts[3]+=1
        i+=n
        j+=n
    assert i==end
    print('exact, calls, literals, other differences',counts)
h,k=wrapper(new),wrapper(old)
print('wrappers P5 P3',hex(h),hex(k))
check(h,k,15)
a,b=call(new,h+3),call(old,k+3)
check(a,b,335)
for offset,size in [(0x2a268,77),(0x2a29e,42),(0x2a2a1,840)]:
    check(call(new,offset),call(old,b+offset-a),size)
