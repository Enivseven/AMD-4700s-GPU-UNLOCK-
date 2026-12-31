"""One interactive Lane Shift course through a separate Vulkan compute process."""
import argparse
import ctypes as c
import os
import struct
import subprocess
import time
import viewer as s
from lane_shift import Game, pilot, compose, LEFT, RIGHT
from lane_texture import atlas
from check_texture import reference

def play(command, auto):
    if os.geteuid()==0:
        raise RuntimeError('Run the SDL window as a regular user')
    game=Game(4700 if auto else None)
    event=(c.c_uint64*8)()
    win=ren=tex=None
    s.require(s.init(0x20)==0)
    try:
        win=s.window(b'Lane Shift | 4700S Vulkan | A/D or arrows | P pause | Esc quit',
                     0x2fff0000,0x2fff0000,768,576,0)
        s.require(win)
        ren=s.renderer(win,-1,1)
        s.require(ren)
        tex=s.texture(ren,s.RGBA32,1,128,96)
        s.require(tex)
        n=action=0
        paused=False
        ready=0
        with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as gpu:
            try:
                while True:
                    while s.poll(event):
                        kind=c.c_uint32.from_buffer(event).value
                        key=c.c_int32.from_buffer(event,20).value if kind==0x300 else 0
                        if kind==0x100 or key==27:
                            return
                        if key==112 and not c.c_uint8.from_buffer(event,13).value:
                            paused=not paused
                        if key in (LEFT,RIGHT,97,100):
                            action=-1 if key in (LEFT,97) else 1
                    if paused or time.monotonic()<ready:
                        time.sleep(.005)
                        continue
                    if game.state!='PLAY':
                        if auto and (n!=32 or game.state!='CLEAR' or game.score!=8):
                            raise ArithmeticError('Expected eight waves')
                        print(game.state,game.score,'waves,',n,'verified frames')
                        break
                    if n:
                        game.advance(pilot(game) if auto else action)
                    action=0
                    faces=game.faces()
                    xy=[z for face in faces for x,y,_ in face for z in (x,y)]
                    image=atlas(n)
                    gpu.stdin.write(struct.pack('<24i',*xy)+image)
                    gpu.stdin.flush()
                    raw=gpu.stdout.read(128*96*4)
                    if raw!=reference(faces,image)[0]:
                        raise ArithmeticError(f'Frame {n} mismatch or short read')
                    frame=compose(game,raw)
                    s.require(s.update(tex,None,frame.tobytes(),512)==0)
                    s.require(s.copy(ren,tex,None,None)==0)
                    s.present(ren)
                    n+=1
                    ready=time.monotonic()+(.45 if game.state=='PLAY' else 1.5)
            finally:
                gpu.stdin.close()
                if gpu.wait(timeout=5):
                    raise RuntimeError('Vulkan worker failed')
    finally:
        if tex:s.close_texture(tex)
        if ren:s.close_renderer(ren)
        if win:s.close_window(win)
        s.quit_sdl()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--auto',action='store_true')
    parser.add_argument('worker',nargs='+')
    args=parser.parse_args()
    play(args.worker,args.auto)
