"""Lane Shift. Four GPU triangles, five lanes, eight waves."""
import argparse
import ctypes as c
import random
import time
from PIL import Image,ImageDraw
import viewer as s
from weave import BG,Device,verify

LEFT,RIGHT=1073741904,1073741903
W,H=128,96
MINT='#73ffe3'
PINK='#ff738e'

class Game:
    def __init__(self,seed=None):
        self.rng=random.Random(seed)
        self.reset()

    def reset(self):
        self.lane=2
        self.step=0
        self.score=0
        self.state='PLAY'
        self.blocks=[0,2,4]

    def advance(self,move=0):
        if self.state!='PLAY':
            return
        if self.step==3:
            self.blocks=self.rng.sample(range(5),3)
            self.step=0
        else:
            self.step+=1
        self.lane=max(0,min(4,self.lane+move))
        if self.step==3:
            if self.lane in self.blocks:
                self.state='HIT'
            else:
                self.score+=1
                if self.score==8:
                    self.state='CLEAR'

    def faces(self):
        x=128+48*(self.lane-2)
        ship=((x,141,100),(x+18,177,100),(x-18,177,100))
        y=41+39*self.step
        result=[ship]
        for lane in self.blocks:
            x=128+48*(lane-2)
            result.append(((x-19,y-14,0),(x+19,y-14,0),(x,y+15,0)))
        return result

def compose(game,raw):
    bg=Image.new('RGBA',(W,H),'#080e20')
    d=ImageDraw.Draw(bg)
    for lane in range(5):
        x=16+24*lane
        if lane==game.lane:
            d.rectangle((x-11,13,x+11,92),fill='#103045')
        for y in range(17+game.step%2*4,92,8):
            d.line((x,y,x,y+1),fill='#24506a')
        d.line((x-11,13,x-11,92),fill='#193149')
        d.line((x-8,93,x+8,93),fill=MINT if lane==game.lane else '#29425d')
        if lane in game.blocks:
            d.line((x-6,13,x+6,13),fill=PINK)
    d.line((125,13,125,92),fill='#193149')
    for i in range(8):
        d.rectangle((71+7*i,4,75+7*i,8),fill=MINT if i<game.score else '#2b415a')
    d.text((4,-1),'LANE SHIFT',fill=MINT)
    # Copy the GPU colors unchanged. Only the background receives the grid.
    mask=Image.frombytes('L',(W,H),bytes(255 if raw[i:i+4]!=BG else 0 for i in range(0,len(raw),4)))
    bg.paste(Image.frombytes('RGBA',(W,H),raw),mask=mask)
    if game.state!='PLAY':
        color=MINT if game.state=='CLEAR' else PINK
        label='CLEAR' if game.state=='CLEAR' else 'HIT'
        d.rectangle((16,35,111,58),fill='#080e20',outline=color)
        d.text((64,46),label+'  /  R TO RETRY',anchor='mm',fill=color)
    return bg

def pilot(game):
    if game.step==3 or game.lane not in game.blocks:
        return 0
    target=min((i for i in range(5) if i not in game.blocks),key=lambda i:abs(i-game.lane))
    return 1 if target>game.lane else -1

def play(node,record=None,after_job=None):
    scale=3 if record else 6
    w,h=W*scale,H*scale
    game=Game(4700 if record else None)
    frames=[]
    event=(c.c_uint64*8)()
    s.require(s.init(0x20)==0)
    win=ren=tex=None
    try:
        win=s.window(b'Lane Shift | Left / Right | P pause | R restart | Esc quit',0x2fff0000,0x2fff0000,w,h,0)
        s.require(win)
        ren=s.renderer(win,-1,1)
        s.require(ren)
        tex=s.texture(ren,s.RGBA32,1,W,H)
        s.require(tex)
        pixels=c.create_string_buffer(w*h*4)
        ready=0
        action=0
        paused=False
        restart=False
        n=0
        with Device(node) as gpu:
            while True:
                while s.poll(event):
                    kind=c.c_uint32.from_buffer(event).value
                    key=c.c_int32.from_buffer(event,20).value if kind==0x300 else 0
                    if kind==0x100 or key==27:
                        if record:
                            raise RuntimeError('Recording interrupted')
                        return
                    if record:
                        continue
                    if key==114:
                        restart=True
                        paused=False
                    elif key==112 and not c.c_uint8.from_buffer(event,13).value:
                        paused=not paused
                    elif key in (LEFT,RIGHT,97,100):
                        action=-1 if key in (LEFT,97) else 1
                if paused or time.monotonic()<ready:
                    time.sleep(.005)
                    continue
                if record and n==4:
                    if game.state!='HIT':
                        raise ArithmeticError('Expected collision')
                    restart=True
                if restart:
                    game.reset()
                    restart=False
                elif game.state!='PLAY':
                    time.sleep(.01)
                    continue
                elif n:
                    game.advance(pilot(game) if record and n>4 else action)
                action=0
                faces=game.faces()
                raw=gpu.scene(faces)
                ready=time.monotonic()+.34
                if record:
                    verify(faces,raw)
                frame=compose(game,raw)
                s.require(s.update(tex,None,frame.tobytes(),4*W)==0)
                s.require(s.copy(ren,tex,None,None)==0)
                if record:
                    s.require(s.read(ren,None,s.RGBA32,pixels,w*4)==0)
                    if pixels.raw!=frame.resize((w,h),Image.Resampling.NEAREST).tobytes():
                        raise ArithmeticError('SDL mismatch')
                    frames.append(frame)
                    print(n,game.state,game.score,game.lane,flush=True)
                s.present(ren)
                n+=1
                if after_job:
                    after_job(n)
                if record and n==36:
                    if game.state!='CLEAR' or game.score!=8:
                        raise ArithmeticError('Win check')
                    break
    finally:
        if tex:s.close_texture(tex)
        if ren:s.close_renderer(ren)
        if win:s.close_window(win)
        s.quit_sdl()
    frames[0].save(record,format='PNG',save_all=True,append_images=frames[1:],
                   duration=[1000 if i in (3,35) else 340 for i in range(36)],loop=0)
    with Image.open(record) as saved:
        if saved.n_frames!=36:
            raise ArithmeticError('Frame count')
        for i,frame in enumerate(frames):
            saved.seek(i)
            if frame.tobytes()!=saved.convert('RGBA').tobytes():
                raise ArithmeticError('Recording mismatch')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('node')
    parser.add_argument('--record')
    args=parser.parse_args()
    play(args.node,args.record)
