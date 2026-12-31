"""Save 16 independently verified GPU frames as a lossless animated PNG."""
import math
import sys
import time
from PIL import Image
from check_triangle import Device, reference

def vertices(i):
    angles=[math.tau*(i/16+k/3)-math.pi/2 for k in range(3)]
    return tuple((128+round(84*math.cos(a)),96+round(84*math.sin(a))) for a in angles)

def rotate(node,output,after_job=None):
    frames=[]
    with Device(node) as gpu:
        for i in range(16):
            v=vertices(i)
            pixels=gpu.triangle(v)
            if pixels!=reference(v):
                raise ArithmeticError(f'Pixel mismatch in frame {i}')
            frames.append(Image.frombytes('RGBA',(128,96),pixels))
            time.sleep(.38)
            if after_job:after_job(i+1)
    if len({im.tobytes() for im in frames})!=16:
        raise ArithmeticError('Duplicate frame')
    frames[0].save(output,format='PNG',save_all=True,append_images=frames[1:],duration=125,loop=0)
    with Image.open(output) as saved:
        if saved.n_frames!=len(frames):raise ArithmeticError('Missing frame')
        for i,frame in enumerate(frames):
            saved.seek(i)
            if saved.convert('RGBA').tobytes()!=frame.tobytes():
                raise ArithmeticError(f'Encoding mismatch in frame {i}')
    print('16 unique verified frames, 196608 pixels')

if __name__=='__main__':
    rotate(sys.argv[1],sys.argv[2])
