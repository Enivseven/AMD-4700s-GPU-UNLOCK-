"""Rotating tetrahedron. GPU transforms and rasterization, CPU depth compositing."""
import itertools
import math
import sys
import time
from PIL import Image
from check_triangle import Device, edge, reference

VERTICES=((1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1))
BG=bytes((10,15,30,255))
N=128*96

def transform(i):
    a=math.tau*(i+.5)/24
    b=.36+.23*math.sin(2*a)
    c,s=math.cos(a),math.sin(a)
    h,t=math.cos(b),math.sin(b)
    return [[round(4096*x) for x in row] for row in
            ((c,0,s),(t*s,h,-t*c),(-h*s,t,h*c))]

def poses(gpu,done):
    for start in range(0,24,8):
        a,b,expected=([0]*512 for _ in range(3))
        for k in range(8):
            base=(k//4)*256+(k%4)*68
            for r,row in enumerate(transform(start+k)):
                for j,v in enumerate(row):
                    a[base+16*r+j]=v
                for col,vertex in enumerate(VERTICES):
                    expected[base+16*r+col]=sum(x*y for x,y in zip(row,vertex))
                    b[base+16*r+col]=vertex[r]
        result=gpu.matrix_pair(a,b)
        if result!=expected:
            raise ArithmeticError('Transform mismatch')
        done()
        for k in range(8):
            base=(k//4)*256+(k%4)*68
            yield [(128+round(result[j]*52/4096),96+round(result[j+16]*52/4096),
                    int(result[j+32])) for j in range(base,base+4)]

def faces(points):
    for indices in itertools.combinations(range(4),3):
        a,b,c=(points[i] for i in indices)
        if edge(a,b,c)<0:
            b,c=c,b
        if edge(a,b,c)<256:
            raise ValueError('Projected face too narrow')
        yield (a,b,c),points[6-sum(indices)]

def znum(face,p):
    a,b,c=face
    return a[2]*edge(b,c,p)+b[2]*edge(c,a,p)+c[2]*edge(a,b,p)

def render(gpu,points,done):
    out=bytearray(BG*N)
    z=[None]*N
    visible=bytearray(BG*N)
    hits=0
    for face,other in faces(points):
        xy=[p[:2] for p in face]
        buf=gpu.triangle(xy)
        if buf!=reference(xy):
            raise ArithmeticError('Face mismatch')
        done()
        area=edge(*face)
        front=znum(face,other)>other[2]*area
        for i in range(N):
            j=4*i
            rgba=buf[j:j+4]
            if rgba==BG:
                continue
            if front and visible[j:j+4]==BG:
                visible[j:j+4]=rgba
            num=znum(face,(2*(i%128)+1,2*(i//128)+1))
            if z[i] is not None:
                hits+=1
                n,d,_=z[i]
                if num*d<n*area or (num*d==n*area and (not front or z[i][2])):
                    continue
            z[i]=(num,area,front)
            out[j:j+4]=rgba
    if not hits or out!=visible:
        raise ArithmeticError('Depth disagrees with convex face visibility')
    return Image.frombytes('RGBA',(128,96),bytes(out)),hits

def record(node,path,after_job=None):
    count=0
    def done():
        nonlocal count
        count+=1
        time.sleep(.38)
        if after_job:
            after_job(count)
    frames=[]
    with Device(node) as gpu:
        for i,points in enumerate(poses(gpu,done)):
            frame,hits=render(gpu,points,done)
            print('pose',i,'jobs',count,'overlaps',hits,flush=True)
            frames.append(frame)
    if len({im.tobytes() for im in frames})!=24:
        raise ArithmeticError('Duplicate pose')
    frames[0].save(path,format='PNG',save_all=True,append_images=frames[1:],duration=100,loop=0)
    with Image.open(path) as saved:
        if saved.n_frames!=24:
            raise ArithmeticError('Frame count')
        for i,frame in enumerate(frames):
            saved.seek(i)
            if frame.tobytes()!=saved.convert('RGBA').tobytes():
                raise ArithmeticError('Encoding mismatch')

if __name__=='__main__':
    record(sys.argv[1],sys.argv[2])
