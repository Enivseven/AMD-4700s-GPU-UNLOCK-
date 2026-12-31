"""Textured Lane Shift. Keep the standard cooldown for every upload."""
import sys
from lane_sprint import play

def _make_atlas(n):
    # Even and odd triangles sample opposite halves of one 32x32 image.
    data=bytearray()
    for y in range(32):
        for x in range(32):
            reverse=x+y>31
            u,v=(31-x,31-y) if reverse else (x,y)
            w=31-u-v
            tip,a,b=(w,u,v) if reverse else (u,v,w)
            glow=(255,200,94) if reverse else (95,255,234)
            hull=(212,54,93) if reverse else (40,117,220)
            color=hull
            if min(a,b)<3 or tip<3:
                color=glow
            elif abs(a-b)<5:
                color=(242,250,255) if 9<=tip<=17 else (20,31,71)
            elif (tip+4*n)%16<4:
                color=glow
            data.extend((*color,255))
    return bytes(data)

# The stripe phase repeats every four turns. Each draw still uploads its image.
_IMAGES=tuple(_make_atlas(i) for i in range(4))

def atlas(n):
    return _IMAGES[n%4]

def draw(gpu,faces,n):
    return gpu.texture(faces,atlas(n))

if __name__=='__main__':
    play(sys.argv[1],draw=draw)
