"""Two independent 16x16 matrix products. All multiply and add work runs on the GPU."""
import random,struct,sys
from cyan_compute import Device

def f32(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]

def inputs(seed):
    rng=random.Random(seed)
    return [[f32(rng.uniform(-2,2)) for i in range(512)] for _ in range(2)]

def reference(a,b):
    out=[]
    for base in (0,256):
        for row in range(16):
            for col in range(16):
                acc=0.0
                for k in range(16):
                    acc=f32(acc+f32(a[base+16*row+k]*b[base+16*k+col]))
                out.append(acc)
    return out

def staged(gpu,a,b,review=None):
    total=None
    jobs=0
    for k in range(16):
        left=[a[(i//16)*16+k] for i in range(512)]
        right=[b[(i//256)*256+k*16+i%16] for i in range(512)]
        term=gpu.fp32([('mul','y')],left,right)
        jobs+=1
        if review:review(jobs)
        if total is None:
            total=term
        else:
            total=gpu.fp32([('add','y')],total,term)
            jobs+=1
            if review:review(jobs)
    return total

def check(node,after_job=None):
    a,b=inputs(148)
    with Device(node) as gpu:
        out=staged(gpu,a,b,after_job)
    if struct.pack('<512f',*out)!=struct.pack('<512f',*reference(a,b)):
        raise ArithmeticError('matrix mismatch')
    print('Verified two 16x16 products, 512 outputs')

if __name__=='__main__':
    check(sys.argv[1])
