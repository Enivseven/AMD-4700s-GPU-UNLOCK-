"""Measure part or all of an eight-wave Lane Shift replay through SDL2. Driver pacing is external."""
import argparse
import ctypes as c
from copy import copy
import time
from lane_shift import Game, Device, W, H, compose, pilot, s, Image
from weave import verify

def motion(segment):
    game=Game(4700)
    if segment is not None and segment not in range(4):
        raise ValueError('Expected segment 0..3')
    for tick in range(32):
        old=copy(game)
        if tick:
            game.advance(pilot(game))
        if segment is not None and tick//8!=segment:
            continue
        for sub in range(1,4):
            # Move the vertices before rasterization. A new wave enters from above.
            faces=[]
            for j,(a,b) in enumerate(zip(old.faces(),game.faces())):
                if j and game.step==0:
                    a=[(x,y-24,z) for x,y,z in b]
                faces.append(tuple(tuple(round((u*(3-sub)+v*sub)/3)
                                         for u,v in zip(p,q)) for p,q in zip(a,b)))
            if sub==3 and faces!=game.faces():
                raise ArithmeticError('Endpoint mismatch')
            hud=copy(game)
            if sub<3:
                hud.score=old.score
                hud.state=old.state
            yield hud,faces

    if game.score!=8 or game.state!='CLEAR':
        raise ArithmeticError('Expected eight cleared waves')

def run(node,ms,path,review=None,segment=0):
    if ms not in (83,125,250):
        raise ValueError('Unexpected interval')
    count=96 if segment is None else 24
    w,h=W*3,H*3
    pixels=c.create_string_buffer(w*h*4)
    events=(c.c_uint64*8)()
    frames=[]
    samples=[]
    win=ren=tex=None
    s.require(s.init(0x20)==0)
    try:
        win=s.window(b'Lane Shift | motion trial',0x2fff0000,0x2fff0000,w,h,0)
        s.require(win)
        ren=s.renderer(win,-1,1)
        s.require(ren)
        tex=s.texture(ren,s.RGBA32,1,W,H)
        s.require(tex)
        ready=0
        with Device(node) as gpu:
            for i,(game,faces) in enumerate(motion(segment)):
                time.sleep(max(0,ready-time.monotonic()))
                while s.poll(events):
                    if c.c_uint32.from_buffer(events).value==0x100:
                        raise RuntimeError('Window closed')
                start=time.monotonic()
                raw=gpu.scene(faces)
                end=time.monotonic()
                ready=end+(ms+6)/1000
                frame=compose(game,raw)
                s.require(s.update(tex,None,frame.tobytes(),4*W)==0)
                s.require(s.copy(ren,tex,None,None)==0)
                s.require(s.read(ren,None,s.RGBA32,pixels,w*4)==0)
                s.present(ren)
                stamp=time.monotonic()
                if pixels.raw!=frame.resize((w,h),Image.Resampling.NEAREST).tobytes():
                    raise ArithmeticError('SDL mismatch')
                print(i,round(stamp*1000,3),round((end-start)*1000,3),gpu.retries,flush=True)
                samples.append((faces,raw))
                frames.append(frame)
                if review:
                    review(i+1)
    finally:
        if tex:s.close_texture(tex)
        if ren:s.close_renderer(ren)
        if win:s.close_window(win)
        s.quit_sdl()
    for faces,raw in samples:
        verify(faces,raw)
        time.sleep(.045)  # Space out CPU reference checks after timing.
    if len(samples)!=count or any(a[1]==b[1] for a,b in zip(samples,samples[1:])):
        raise ArithmeticError('Repeated frame')
    frames[0].save(path,format='PNG',save_all=True,append_images=frames[1:],
                   duration=ms+9,loop=0)
    with Image.open(path) as saved:
        if saved.n_frames!=count:
            raise ArithmeticError('Recording length')
        for i,frame in enumerate(frames):
            saved.seek(i)
            if saved.convert('RGBA').tobytes()!=frame.tobytes():
                raise ArithmeticError('Recording mismatch')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('node')
    parser.add_argument('output')
    parser.add_argument('--ms',type=int,default=250)
    parser.add_argument('--segment',type=int,choices=range(4),default=0)
    parser.add_argument('--full',action='store_true',help='Render all eight waves at normal pacing')
    args=parser.parse_args()
    if args.full and (args.ms!=250 or args.segment):
        parser.error('--full requires normal pacing and no segment selection')
    run(args.node,args.ms,args.output,segment=None if args.full else args.segment)
