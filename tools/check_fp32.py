"""Numerical checks for the experimental cyan_compute 1.3 render node."""
import errno,fcntl,operator,random,struct,sys,time
from cyan_compute import Device,Program,request,FP_OPS

def f32(v):
    return struct.unpack('<f',struct.pack('<f',v))[0]

def check(node,after_job=None):
    rng=random.Random(146)
    cases=[[0],[1],[2],[3],[4],[1,18],[2,8,4,11],[16,9,2],[0,1]*8,[2],[0]]
    funcs=(operator.add,operator.sub,operator.mul,min,max)
    with Device(node) as gpu:
        if gpu.minor<3:
            raise RuntimeError('Need cyan_compute 1.3')
        for length,word in [(0,0),(17,0),(1,5),(16,13),(16,23),(1,24),(1,0xffffffff)]:
            p=Program(version=1,count=512,length=length)
            p.steps[min(15,max(0,length-1))]=word
            try:
                fcntl.ioctl(gpu.fd,request(0x43,p),p,True)
            except OSError as exc:
                if exc.errno!=errno.EINVAL:
                    raise
            else:
                raise RuntimeError('Invalid FP program accepted')
        x=[0.5,-1.25,1.0,16777216.0]+[f32(rng.uniform(-12,12)) for _ in range(508)]
        y=[-0.125,2.5,2**-24,1.0]+[f32(rng.uniform(-12,12)) for _ in range(508)]
        for idx,words in enumerate(cases):
            steps=[(FP_OPS[w%8],('y','x','acc')[w//8]) for w in words]
            ref=x.copy()
            for word in words:
                rhs=(y,x,ref)[word//8]
                ref=[f32(funcs[word%8](a,b)) for a,b in zip(ref,rhs)]
            got=gpu.fp32(steps,x,y)
            if struct.pack('<512f',*got)!=struct.pack('<512f',*ref):
                raise ArithmeticError(f'FP mismatch in program {idx}')
            print(idx,len(words),512,flush=True)
            time.sleep(.4)
            if after_job:
                after_job(idx+1)

if __name__=='__main__':
    check(sys.argv[1])
