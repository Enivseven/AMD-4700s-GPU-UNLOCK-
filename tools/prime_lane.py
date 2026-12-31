"""DRI_PRIME-selected Cyan neural steering and textured Lane Shift."""
import json
import sys
import time
from PIL import Image
from check_texture import reference
from lane_shift import Game, compose
from lane_texture import atlas
from prime_device import open_prime, select_node
from steering import MODEL, predict

def play(gpu, done, seed=4700):
    model = json.loads(MODEL.read_text())
    game = Game(seed)
    images = []
    for n in range(32):
        if game.step == 0:
            actions = predict(gpu, [(lane,game.blocks) for lane in range(5)], model,
                              lambda: done('inference'))
        faces,tex = game.faces(),atlas(n)
        pixels = gpu.texture(faces,tex)
        if pixels != reference(faces,tex)[0]:
            raise ArithmeticError('Texture mismatch')
        done('frame')
        images.append(compose(game,pixels))
        if game.state != 'PLAY':
            break
        game.advance(0 if game.step==3 else actions[game.lane])
    if len(images)!=32 or game.state!='CLEAR' or game.score!=8:
        raise ArithmeticError(('incomplete game',game.state,game.score))
    return images

def record(images,path):
    images[0].save(path,format='PNG',save_all=True,append_images=images[1:],
                   duration=[250]*31+[1250],loop=0)
    with Image.open(path) as saved:
        if saved.n_frames!=len(images):
            raise ArithmeticError('Recording frame count')
        for n,image in enumerate(images):
            saved.seek(n)
            if saved.convert('RGBA').tobytes()!=image.tobytes():
                raise ArithmeticError('Recording mismatch')

if __name__=='__main__':
    print('Selected',select_node())
    with open_prime() as gpu:
        images=play(gpu,lambda kind:time.sleep(.4))
    record(images,sys.argv[1])
    print('8 waves cleared, 32 frames verified')
