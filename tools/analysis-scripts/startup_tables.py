"""Bounded Xtensa jx tables from the two pre-worker paths."""
import struct
def edges(name,d):
    p5=name=='bc250'
    pcs=[0x334a4,0x33df5,0x36134,0x364f5] if p5 else [0x2e944,0x2f295,0x315d4,0x31995]
    pool=[0x184ec,0x18514,0x185c0,0x185cc] if p5 else [0x18124,0x1814c,0x181fc,0x18208]
    word=lambda a:struct.unpack_from('<I',d,a)[0]
    result={}
    for pc,lit,n in zip(pcs,pool,[27,19,17,84]):
        base=word(lit)
        assert base==pc+3
        targets=[]
        for i in range(base,base+3*n,3):
            ins=word(i)
            assert ins&63==6,(hex(i),hex(ins))
            targets.append(i+4+(((ins>>6)&262143)^131072)-131072)
        result[pc]=targets
    result[0x1ba5]=[word(0xb58)]
    result[0x2561b if p5 else 0x24b37]=[word(0x1854c if p5 else 0x18180)]
    return result
if __name__=='__main__':
    import sys
    from pathlib import Path
    ver=sys.argv[1]
    d=next(Path('extracted/smu/body').glob('*0x8_0.'+ver+'.body.bin')).read_bytes()
    print(' '.join(map(hex,sorted({a for v in edges('bc250' if ver.startswith('58') else 'c03',d).values() for a in v}))))
