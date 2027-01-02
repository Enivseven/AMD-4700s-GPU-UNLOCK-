from pathlib import Path
import math,struct,json
data=Path('trained.bin').read_bytes()
pos=0
header={'__metadata__':{'architecture':'conv2d-relu-v1','input_chw':'1,8,8','conv1.stride':'2'}}
for k,shape in [('conv1.weight',[6,1,4,4]),('conv1.bias',[6]),('fc1.weight',[10,54]),('fc1.bias',[10])]:
 end=pos+4*math.prod(shape)
 header[k]=dict(shape=shape,dtype='F32',data_offsets=[pos,end])
 pos=end
h=json.dumps(header,separators=(',',':')).encode()
h+=b' '*(-len(h)%8)
assert len(data)==pos+297*40
Path('conv.safetensors').write_bytes(struct.pack('<Q',len(h))+h+data[:pos])
