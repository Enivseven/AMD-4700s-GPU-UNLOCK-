"""Check the cyan_compute v1.2 program ioctl using a diagnostic render node."""
import errno, fcntl, operator, random, sys, time
from cyan_compute import Device, OPS, Program, request

def check(node, after_job=None):
    rng=random.Random(143)
    funcs=(operator.add,operator.sub,operator.mul,operator.xor,operator.and_,operator.or_,min,max)
    cases=[[0],[1],[0],[2,8,11,7],[2]*16,[18,8,4,13],[16,3,14,7],
           [3,0,9,2,7,6,5,4],[1],[0],list(range(16)),list(range(8,24))]
    with Device(node) as d:
        if d.minor<2:
            raise RuntimeError('Need cyan_compute 1.2')
        for length,bad in [(0,0),(17,0),(1,24),(16,0xffffffff)]:
            p=Program(version=1,count=512,length=length)
            p.steps[min(15,max(0,length-1))]=bad
            try:
                fcntl.ioctl(d.fd,request(0x42,p),p,True)
            except OSError as exc:
                if exc.errno!=errno.EINVAL:
                    raise
            else:
                raise RuntimeError('Invalid program accepted')
        x=[0,1,7,0xffffffff,0x80000000]+[rng.getrandbits(32) for _ in range(507)]
        y=[1,2,3,0x80000000,0xffffffff]+[rng.getrandbits(32) for _ in range(507)]
        for idx,words in enumerate(cases):
            steps=[(OPS[w%8],('y','x','acc')[w//8]) for w in words]
            ref=x.copy()
            for word in words:
                rhs=(y,x,ref)[word//8]
                ref=[funcs[word%8](a,b)&0xffffffff for a,b in zip(ref,rhs)]
            if d.program(steps,x,y)!=ref:
                raise ArithmeticError(idx)
            print(idx,len(words),512,flush=True)
            time.sleep(.4)
            if after_job:
                after_job(idx+1)

if __name__=='__main__':
    check(sys.argv[1])
