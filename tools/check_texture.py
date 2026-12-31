"""Validate texture reads, depth, shared edges and upload changes on cyan_compute 1.8."""
import math
import sys
import time
from PIL import Image
from cyan_compute import Device
from solid import edge, znum, BG

def quad(a,b,c,d):
    return [(b,d,a),(d,b,c)]

def panels(i):
    phase=2*math.pi*i/24
    faces=[]
    for sign in (1,-1):
        angle=sign*(.42+.23*math.sin(phase))
        c,s=math.cos(angle),math.sin(angle)
        corners=[(128+sign*28+round(c*x-s*y),96+round(s*x+c*y),
                  sign*(x*32+round(1350*math.cos(phase))))
                 for x,y in ((-64,-58),(64,-58),(64,58),(-64,58))]
        faces.extend(quad(*corners))
    return faces

def tile(i):
    pixels=bytearray()
    for y in range(32):
        for x in range(32):
            if i<2:
                # A unique RGB address tag per texel, including both endpoints.
                color=(x*8,y*8,255*i)
            else:
                u,v=x-15.5,y-15.5
                d=max(abs(u),abs(v))
                ring=abs(u)+abs(v)
                color=(20,28,66) if (x//4+y//4)%2 else (29,39,89)
                if d>=14:color=(67,232,210)
                if d==13.5:color=(8,13,39)
                if 9<=ring<=11:color=(152,109,255)
                if ring<=7:color=(255,99,129) if v>0 else (255,187,86)
                if ring<=3:color=(255,247,189)
                if abs(u)==abs(v)==11.5:color=(245,246,255)
                if y==3 and 12<=x<=19:color=(255,187,86)
            pixels.extend((*color,(x+y+i)%256))
    return bytes(pixels)

def reference(faces,tex):
    pixels=bytearray(BG*12288)
    depth={}
    used=set()
    for k,face in enumerate(faces):
        a,b,c=face
        area=edge(a,b,c)
        scale=(1<<20)//area
        for y in range(96):
            for x in range(128):
                p=2*x+1,2*y+1
                u,v=edge(b,c,p),edge(c,a,p)
                if min(u,v,area-u-v)<0:
                    continue
                z=znum(face,p)
                j=128*y+x
                if j in depth:
                    old,den=depth[j]
                    if z*den<=old*area:
                        continue
                depth[j]=z,area
                col,row=(min(31,w*scale//32768) for w in (u,v))
                idx=row*32+col
                if k%2:idx=1023-idx
                used.add(idx)
                pixels[4*j:4*j+4]=tex[4*idx:4*idx+3]+bytes([255])
    return bytes(pixels),used

def cases():
    square=quad((64,32,8191),(192,32,8191),(192,160,8191),(64,160,8191))
    back=quad((64,32,-8192),(192,32,-8192),(192,160,-8192),(64,160,-8192))
    yield square+back,tile(0)
    yield square+back,tile(1)
    for i in range(24):
        yield panels(i),tile(i+2)

def check(gpu,path,review=None):
    frames=[]
    from check_triangle import reference as flat
    for i,(faces,tex) in enumerate(cases()):
        expected,used=reference(faces,tex)
        if i<2 and len(used)!=1024:
            raise ArithmeticError('Incomplete tag coverage')
        actual=gpu.texture(faces,tex)
        if actual!=expected:
            j=next(j for j,(a,b) in enumerate(zip(actual,expected)) if a!=b)
            raise ArithmeticError((i,j//4%128,j//512,actual[j:j+4],expected[j:j+4]))
        if i>=2:
            frames.append(Image.frombytes('RGBA',(128,96),actual))
        print('texture',i,len(used),flush=True)
        if review:
            review(i+1 if i<2 else i+3)
        if i==1:
            if gpu.apply('max',[9]*512,[42]*512)!=[42]*512:
                raise ArithmeticError('Max transition')
            if review:review(3)
            a,b=map(flat,faces[:2])
            color=b''.join(a[j:j+4] if a[j:j+4]!=BG else b[j:j+4] for j in range(0,len(a),4))
            if gpu.scene(faces)!=color:
                raise ArithmeticError('Scene transition')
            if review:review(4)
    frames[0].save(path,format='PNG',save_all=True,append_images=frames[1:],duration=120,loop=0)
    with Image.open(path) as saved:
        if saved.n_frames!=24:
            raise ArithmeticError('Frame count')
        for i,frame in enumerate(frames):
            saved.seek(i)
            if saved.convert('RGBA').tobytes()!=frame.tobytes():
                raise ArithmeticError('Recording mismatch')

if __name__=='__main__':
    with Device(sys.argv[1]) as gpu:
        check(gpu,sys.argv[2],lambda n:time.sleep(.32))
