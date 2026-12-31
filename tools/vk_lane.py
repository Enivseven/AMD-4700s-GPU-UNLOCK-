"""Generate Lane Shift inputs and check Vulkan output before recording."""
import argparse
from pathlib import Path
import struct
from lane_shift import Game,pilot,compose
from lane_texture import atlas
from check_texture import reference
from prime_lane import record

def packets():
    game=Game(4700)
    for n in range(32):
        faces=game.faces()
        tex=atlas(n)
        xy=[coord for face in faces for x,y,z in face for coord in (x,y)]
        yield game,struct.pack('<24i',*xy)+tex,reference(faces,tex)[0]
        if game.state!='PLAY':
            break
        game.advance(pilot(game))
    if game.score!=8 or game.state!='CLEAR':
        raise ValueError('incomplete course')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('prepare','verify','first'))
    parser.add_argument('path',type=Path)
    parser.add_argument('--record',type=Path)
    args=parser.parse_args()
    if args.mode=='prepare':
        args.path.write_bytes(b''.join(p for _,p,_ in packets()))
        return
    frames=[]
    with args.path.open('rb') as f:
        for i,(game,_,expected) in enumerate(packets()):
            frame=f.read(len(expected))
            if frame!=expected:
                raise ValueError(f'frame {i} mismatch, got {len(frame)} bytes')
            frames.append(compose(game,frame))
            if args.mode=='first':
                break
        if f.read(1):
            raise ValueError('extra output')
    if args.record:
        if len(frames)!=32:
            raise ValueError('incomplete recording')
        record(frames,str(args.record))
    print(len(frames),'frames verified,',len(frames)*128*96,'pixels,',game.score,'waves cleared')
if __name__=='__main__':
    main()
