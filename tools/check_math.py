"""Run as an ordinary user with the diagnostic render-node path as argument."""
import errno, fcntl, operator, random, sys, time
from cyan_compute import Device, Math, OPS, request

def check(node):
    rng=random.Random(140)
    functions=(operator.add,operator.sub,operator.mul,operator.xor,operator.and_,operator.or_,min,max)
    with Device(node) as d:
        if d.minor<1:
            raise RuntimeError("Need cyan_compute 1.1")
        for bad in (8,0xffffffff):
            a=Math(version=1,count=512,op=bad)
            try:
                fcntl.ioctl(d.fd,request(0x41,a),a,True)
            except OSError as exc:
                if exc.errno!=errno.EINVAL:
                    raise
            else:
                raise RuntimeError("Invalid selector accepted")
        for index in (*range(8),*reversed(range(8))):
            x=[0,0xffffffff,0x80000000,7]+[rng.getrandbits(32) for _ in range(508)]
            y=[1,2,0xffffffff,3]+[rng.getrandbits(32) for _ in range(508)]
            name=OPS[index]
            expected=[functions[index](u,v)&0xffffffff for u,v in zip(x,y)]
            if d.apply(name,x,y)!=expected:
                raise ArithmeticError(name)
            print(name,512,flush=True)
            time.sleep(.4)

if __name__=='__main__':
    check(sys.argv[1])
