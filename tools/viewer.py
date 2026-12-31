"""Show live 4700S frames through the host's SDL2 software renderer."""
import argparse
import ctypes as c
import time
from weave import Device, Image, panels

SDL=c.CDLL('libSDL2-2.0.so.0')
P,I,U,S=c.c_void_p,c.c_int,c.c_uint32,c.c_char_p
RGBA32=0x16762004  # ABGR8888, little-endian

def bind(name,ret,*args):
    f=getattr(SDL,'SDL_'+name)
    f.restype=ret
    f.argtypes=args
    return f

init=bind('Init',I,U)
quit_sdl=bind('Quit',None)
error=bind('GetError',S)
window=bind('CreateWindow',P,S,I,I,I,I,U)
renderer=bind('CreateRenderer',P,P,I,U)
texture=bind('CreateTexture',P,P,U,I,I,I)
update=bind('UpdateTexture',I,P,P,P,I)
copy=bind('RenderCopy',I,P,P,P,P)
read=bind('RenderReadPixels',I,P,P,U,P,I)
present=bind('RenderPresent',None,P)
poll=bind('PollEvent',I,P)
close_window=bind('DestroyWindow',None,P)
close_renderer=bind('DestroyRenderer',None,P)
close_texture=bind('DestroyTexture',None,P)

def require(ok):
    if not ok:
        raise RuntimeError(error().decode(errors='replace'))

def run(node,scale=5,baseline=None,after_job=None):
    if not 1<=scale<=8:
        raise ValueError('Scale must be 1..8')
    w,h=128*scale,96*scale
    event=(c.c_uint64*8)()
    reference=[]
    if baseline:
        with Image.open(baseline) as im:
            if im.size!=(128,96) or im.n_frames!=24:
                raise ValueError('Expected Round 157 recording')
            for i in range(24):
                im.seek(i)
                reference.append(im.convert('RGBA').resize((w,h),Image.Resampling.NEAREST).tobytes())
        pixels=c.create_string_buffer(w*h*4)
    require(init(0x20)==0)
    win=ren=tex=None
    try:
        win=window(b'4700S | Space pause | arrows step | Esc quit',0x2fff0000,0x2fff0000,w,h,0)
        require(win)
        ren=renderer(win,-1,1)
        require(ren)
        tex=texture(ren,RGBA32,1,128,96)
        require(tex)
        index=-1
        paused=False
        step=0
        ready=0
        with Device(node) as gpu:
            while True:
                while poll(event):
                    kind=c.c_uint32.from_buffer(event).value
                    key=c.c_int32.from_buffer(event,20).value if kind==0x300 else 0
                    if kind==0x100 or key==27:
                        if baseline:
                            raise RuntimeError('Test interrupted')
                        return
                    if not baseline:
                        if key==32:
                            paused=not paused
                        if key in (1073741904,1073741903):
                            paused=True
                            step=-1 if key==1073741904 else 1
                if time.monotonic()<ready or (paused and not step):
                    time.sleep(.005)
                    continue
                index=(index+(step or 1))%24
                step=0
                faces=panels(index)
                start=time.monotonic()
                buf=gpu.scene(faces)
                end=time.monotonic()
                ready=end+.270
                require(update(tex,None,buf,512)==0)
                require(copy(ren,tex,None,None)==0)
                if baseline:
                    require(read(ren,None,RGBA32,pixels,w*4)==0)
                    if pixels.raw!=reference[index]:
                        raise ArithmeticError(f'SDL pixel mismatch at frame {index}')
                present(ren)
                if baseline:
                    print(index,round(start*1000,3),round((end-start)*1000,3),gpu.retries,flush=True)
                    if after_job:
                        after_job(index+1)
                    if index==23:
                        return
    finally:
        if tex:close_texture(tex)
        if ren:close_renderer(ren)
        if win:close_window(win)
        quit_sdl()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('node')
    parser.add_argument('--scale',type=int,default=5)
    parser.add_argument('--check',help='Compare one loop against the Round 157 PNG')
    args=parser.parse_args()
    run(args.node,args.scale,args.check)
