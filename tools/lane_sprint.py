"""Interactive Lane Shift with an optional, externally monitored motion trial."""
from copy import copy
import ctypes as c
import sys
import time
from lane_shift import Game, Device, W, H, compose, s, Image, ImageDraw, LEFT, RIGHT, MINT

def positions(old,game,steps):
    for sub in range(1,steps+1):
        faces=[]
        for j,(a,b) in enumerate(zip(old.faces(),game.faces())):
            if j and game.step==0:
                a=[(x,y-24,z) for x,y,z in b]
            faces.append(tuple(tuple(round((u*(steps-sub)+v*sub)/steps)
                                     for u,v in zip(p,q)) for p,q in zip(a,b)))
        hud=copy(game)
        if sub<steps:
            hud.score=old.score
            hud.state=old.state
        yield hud,faces

def banner(frame,title,hint):
    out=frame.copy()
    d=ImageDraw.Draw(out)
    d.rectangle((7,27,120,67),fill='#080e20',outline=MINT)
    d.text((64,39),title,anchor='mm',fill=MINT)
    d.text((64,54),hint,anchor='mm',fill='white')
    return out

def play(node,monitor=None,test=None,*,draw=None,texture_trial=False):
    if draw is not None and monitor is not None:
        raise ValueError("Custom drawing requires normal pacing")
    game=Game(4700 if test else None)
    event=(c.c_uint64*8)()
    win=ren=tex=None
    s.require(s.init(0x20)==0)
    try:
        win=s.window(b'Lane Shift | Space start | A/D steer | P pause | R restart | Esc quit',
                     0x2fff0000,0x2fff0000,W*5,H*5,0)
        s.require(win)
        ren=s.renderer(win,-1,1)
        s.require(ren)
        tex=s.texture(ren,s.RGBA32,1,W,H)
        s.require(tex)
        def show(im):
            s.require(s.update(tex,None,im.tobytes(),4*W)==0)
            s.require(s.copy(ren,tex,None,None)==0)
            s.present(ren)
        frame=Image.new('RGBA',(W,H),'#080e20')
        show(banner(frame,'LANE SHIFT','SPACE TO START'))
        mode='start'
        n=action=0
        ready=0
        queue=[]
        if test:test.begin()
        with Device(node) as gpu:
            while True:
                while s.poll(event):
                    kind=c.c_uint32.from_buffer(event).value
                    key=c.c_int32.from_buffer(event,20).value if kind==0x300 else 0
                    if kind==0x100 or key==27:
                        return
                    if key in (112,114,32) and c.c_uint8.from_buffer(event,13).value:
                        continue
                    if key==114 or (key==32 and mode in ('start','end')):
                        if monitor:monitor('idle')
                        game.reset()
                        action=0
                        queue=list(positions(game,game,3 if monitor and n<=93 else 1))
                        mode='play'
                    elif key in (112,32) and mode in ('play','pause'):
                        mode='pause' if mode=='play' else 'play'
                        if mode=='pause':
                            if monitor:monitor('idle')
                            show(banner(frame,'PAUSED','P TO RESUME'))
                        else:
                            show(frame)
                    elif mode=='play' and key in (LEFT,RIGHT,97,100):
                        action=-1 if key in (LEFT,97) else 1
                if mode!='play' or time.monotonic()<ready:
                    time.sleep(.004)
                    continue
                fast=bool(monitor and n<96)
                if not queue:
                    old=copy(game)
                    game.advance(action)
                    action=0
                    queue=list(positions(old,game,3 if fast else 1))
                hud,faces=queue.pop(0)
                if monitor:monitor('fast' if fast else 'normal')
                start=time.monotonic()
                raw=gpu.scene(faces) if draw is None else draw(gpu,faces,n)
                end=time.monotonic()
                delay=.260 if draw is not None else .340
                if texture_trial and draw is not None and n<11:
                    delay=.135
                ready=end+(.089 if fast and n<95 else delay)
                frame=compose(hud,raw)
                show(frame)
                stamp=time.monotonic()
                n+=1
                if monitor:monitor('done')
                if hud.state!='PLAY':
                    mode='end'
                    if monitor:monitor('idle')
                if test:test.frame(n,hud,faces,raw,frame,stamp,end-start,gpu.retries)
    finally:
        if tex:s.close_texture(tex)
        if ren:s.close_renderer(ren)
        if win:s.close_window(win)
        s.quit_sdl()

if __name__=='__main__':
    play(sys.argv[1])
