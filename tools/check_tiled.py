"""32x32 FP32 multiplication via four paired matrix jobs and two vector additions."""
import random,struct,sys,time
from cyan_compute import Device
from check_matrix import f32

def tile(a,row,col):
    return [a[(row*16+i)*32+col*16+j] for i in range(16) for j in range(16)]

def product(gpu,a,b,after_job=None):
    if len(a)!=1024 or len(b)!=1024:
        raise ValueError('Expected two 32x32 matrices')
    result=[]
    jobs=0
    for row in range(2):
        partial=[]
        for k in range(2):
            left=tile(a,row,k)*2
            right=tile(b,k,0)+tile(b,k,1)
            partial.append(gpu.matrix_pair(left,right))
            jobs+=1
            if after_job:after_job(jobs)
        merged=gpu.fp32([('add','y')],*partial)
        jobs+=1
        if after_job:after_job(jobs)
        for i in range(16):
            for col in range(2):
                start=col*256+i*16
                result.extend(merged[start:start+16])
    return result

def check(node,after_job=None):
    rng=random.Random(150)
    a,b=([f32(rng.uniform(-1,1)) for _ in range(1024)] for _ in range(2))
    with Device(node) as gpu:
        out=product(gpu,a,b,after_job)
    expected=[]
    for row in range(32):
        for col in range(32):
            halves=[]
            for base in (0,16):
                acc=0.0
                for k in range(base,base+16):
                    acc=f32(acc+f32(a[row*32+k]*b[k*32+col]))
                halves.append(acc)
            expected.append(f32(sum(halves)))
    if struct.pack('<1024f',*out)!=struct.pack('<1024f',*expected):
        raise ArithmeticError('matrix mismatch')
    print('Verified 32x32 product, 1024 outputs')

if __name__=='__main__':
    check(sys.argv[1])
