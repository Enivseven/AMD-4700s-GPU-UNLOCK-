import os,sys,ctypes as c,time
os.environ["SDL_VIDEODRIVER"]="dummy"
from lane_texture import play,draw,atlas
from lane_sprint import s
from lane_shift import pilot,Image
from check_texture import reference
class Test:
    push=s.bind('PushEvent',s.I,s.P)
    def __init__(self,recording):
        self.recording=recording
        self.times=[]
    def key(self,key):
        e=(c.c_uint64*8)()
        c.c_uint32.from_buffer(e).value=0x300
        c.c_int32.from_buffer(e,20).value=key
        if self.push(e)!=1:raise RuntimeError('Event injection failed')
    def begin(self):self.key(32)
    def frame(self,n,hud,faces,raw,frame,stamp,dt,retries):
        if raw!=reference(faces,atlas(n-1))[0]:
            raise RuntimeError(f"GPU pixel mismatch on frame {n}")
        self.recording.seek(n-1)
        if frame.tobytes()!=self.recording.convert("RGBA").tobytes():
            raise RuntimeError(f"Composed frame {n} differs from the original capture")
        self.times.append(stamp)
        print(n,hud.state,hud.score,stamp,dt,retries,flush=True)
        if n<32:
            assert hud.state=='PLAY'
            move=pilot(hud)
            if move:self.key(97 if move<0 else 100)
        elif n==32:
            assert hud.state=='CLEAR' and hud.score==8
            self.key(114)
        elif n==33:
            assert hud.score==0 and hud.step==0
            self.key(112)
            self.key(112)
        elif n==36:
            assert hud.state=='HIT'
            self.key(27)

def replay(node,capture,review=None,*,texture_trial=False):
    def checked(gpu,faces,n):
        if review:
            review(n)
        return draw(gpu,faces,n)
    with Image.open(capture) as recording:
        if recording.n_frames!=36:
            raise ValueError("Expected the 36-frame Lane Shift recording")
        test=Test(recording)
        play(node,test=test,draw=checked,texture_trial=texture_trial)
        if len(test.times)!=36:
            raise RuntimeError("Incomplete replay")
        if review:
            review(36)
        return 35/(test.times[-1]-test.times[0])

if __name__=="__main__":
    print(f"{replay(sys.argv[1],sys.argv[2]):.3f} FPS")
