"""Offscreen triangle using cyan_compute 1.5. Requires Pillow for PNG output."""
import sys
from PIL import Image
from cyan_compute import Device

W,H=128,96
# Vertices use half-pixel units with positive Y pointing down.
V=((124,19),(224,159),(31,169))
COLORS=((63,246,234),(255,99,75),(155,100,255))
def cross(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

def render(node,output,after_job=None):
    img=Image.new('RGB',(W,H))
    area=cross(*V)
    jobs=inside=0
    with Device(node) as gpu:
        def run(op,left,right,dest):
            nonlocal jobs
            gpu.run(op,left,right,dest)
            jobs+=1
            if after_job:after_job(jobs)
        for ty in range(0,H,16):
            for tx in range(0,W,32):
                # Each 16x16 matrix product evaluates one affine edge plane.
                # A holds row coordinates. B holds slopes and column intercepts.
                gpu.put(0,([v for row in range(16) for v in [2*(ty+row)+1,1]+[0]*14])*2)
                for k in range(3):
                    a,b=V[(k+1)%3],V[(k+2)%3]
                    dx,dy=b[0]-a[0],b[1]-a[1]
                    data=[]
                    for base in [tx,tx+16]:
                        data.extend([dx]*16)
                        data.extend([-dx*a[1]-dy*(2*(base+c)+1-a[0]) for c in range(16)])
                        data.extend([0]*224)
                    gpu.put(1,data)
                    run('matrix',0,1,2+k)
                run('min',2,3,5)
                run('min',5,4,6)
                e0,e1,e2,minimum=[gpu.get(slot) for slot in (2,3,4,6)]
                for i,edges in enumerate(zip(e0,e1,e2)):
                    x,y=tx+(i//256)*16+i%16,ty+(i//16)%16
                    p=(2*x+1,2*y+1)
                    ref=tuple(cross(V[(k+1)%3],V[(k+2)%3],p) for k in range(3))
                    if edges!=ref or minimum[i]!=min(ref) or sum(edges)!=area:
                        raise ArithmeticError((x,y,edges,minimum[i],ref))
                    # CPU resolves color using only GPU-returned edges and minimum.
                    if minimum[i]>=0:
                        inside+=1
                        rgb=tuple(round(sum(edges[k]*COLORS[k][c] for k in range(3))/area) for c in range(3))
                    else:
                        rgb=(10,15,30)
                    img.putpixel((x,y),rgb)
                print('tile',tx,ty,'jobs',jobs,flush=True)
    img.save(output)
    print('verified',W*H,'pixels, covered',inside,'jobs',jobs)

if __name__=='__main__':
    render(sys.argv[1],sys.argv[2])
