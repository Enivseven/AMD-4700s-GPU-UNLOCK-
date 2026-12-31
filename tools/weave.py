"""Render two intersecting panels with a moving line of intersection."""
import math
import sys
import time
from solid import Device, Image, BG, edge, znum
from check_triangle import reference

def panels(i):
    phase=2*math.pi*i/24
    faces=[]
    for sign in (1,-1):
        angle=sign*(.39+.22*math.sin(phase))
        c,s=math.cos(angle),math.sin(angle)
        corners=[(128+round(c*x-s*y),96+round(s*x+c*y),
                  sign*(x*32+round(1350*math.cos(phase))))
                 for x,y in ((-94,-43),(94,-43),(94,43),(-94,43))]
        a,b,d,e=corners
        faces.extend([(a,b,d),(d,e,a)] if sign==1 else [(b,d,e),(e,a,b)])
    return faces

def verify(faces,actual):
    expected=bytearray(BG*12288)
    depth={}
    for face in faces:
        colors=reference(face)
        area=edge(*face)
        for i in range(12288):
            j=4*i
            if colors[j:j+4]==BG:
                continue
            z=znum(face,(2*(i%128)+1,2*(i//128)+1))
            if i in depth:
                old,den=depth[i]
                if z*den<=old*area:
                    continue
            depth[i]=(z,area)
            expected[j:j+4]=colors[j:j+4]
    if actual!=expected:
        raise ArithmeticError('Panel mismatch')

def record(node,path,after_job=None):
    frames=[]
    with Device(node) as gpu:
        for i in range(24):
            faces=panels(i)
            pixels=gpu.scene(faces)
            time.sleep(.38)
            if after_job:
                after_job(i+1)
            verify(faces,pixels)
            frames.append(Image.frombytes('RGBA',(128,96),pixels))
            print('verified',i,flush=True)
    if len({f.tobytes() for f in frames})!=24:
        raise ArithmeticError('Duplicate frame')
    frames[0].save(path,format='PNG',save_all=True,append_images=frames[1:],duration=100,loop=0)
    with Image.open(path) as saved:
        if saved.n_frames!=24:
            raise ArithmeticError('Frame count')
        for i,f in enumerate(frames):
            saved.seek(i)
            if f.tobytes()!=saved.convert('RGBA').tobytes():
                raise ArithmeticError('Encoding mismatch')

if __name__=='__main__':
    record(*sys.argv[1:])
