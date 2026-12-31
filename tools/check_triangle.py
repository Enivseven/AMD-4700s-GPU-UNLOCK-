"""Verify every GPU-returned RGBA byte before saving a frame with Pillow."""
from cyan_compute import Device
from PIL import Image
import errno,fcntl,struct,sys,time

V=((124,19),(224,159),(31,169))
def edge(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

def reference(v):
    scale=(255<<16)//edge(*v)
    buf=bytearray()
    for y in range(1,192,2):
        for x in range(1,256,2):
            w=[edge(v[(k+1)%3],v[(k+2)%3],(x,y)) for k in range(3)]
            buf.extend((10,15,30) if min(w)<0 else [t*scale>>16 for t in w])
            buf.append(255)
    return bytes(buf)

def check(node,output,after_job=None):
    poses=[V,((0,0),(256,0),(0,192)),((1,1),(17,1),(1,17)),
           ((24,68),(203,21),(233,178)),((128,186),(32,30),(228,24)),V]
    with Device(node) as gpu:
        if gpu.minor<6:raise RuntimeError('Need cyan_compute 1.6')
        for args,code in [((0,0,0,0,0,0),errno.EINVAL),((0,257,0,0,0,192),errno.EINVAL),
                          ((0,0,256,0,192,0),errno.EINVAL),((0,256,0,0,0,192),errno.EFAULT)]:
            try:fcntl.ioctl(gpu.fd,0x40206447,struct.pack('<6IQ',*args,0))
            except OSError as exc:
                if exc.errno!=code:raise
            else:raise RuntimeError('Invalid request accepted')
        jobs=0
        for i,v in enumerate(poses):
            actual=gpu.triangle(v)
            expected=reference(v)
            if actual!=expected:
                k=next(j for j in range(len(actual)) if actual[j]!=expected[j])
                raise ArithmeticError((i,k//4%128,k//512,actual[k:k+8],expected[k:k+8]))
            if i==0:Image.frombytes('RGBA',(128,96),actual).save(output)
            print('frame',i,12288,flush=True)
            jobs+=1
            time.sleep(.38)
            if after_job:after_job(jobs)
            if i in (0,3):
                if gpu.apply('max',[9]*512,[42]*512)!=[42]*512:raise ArithmeticError('max')
                jobs+=1
                time.sleep(.38)
                if after_job:after_job(jobs)

if __name__=='__main__':
    check(sys.argv[1],sys.argv[2])
