from pathlib import Path as P
import struct,json,subprocess,runpy,sys
m=runpy.run_path('model.py')
data=P('trained.bin').read_bytes()
d=[64,32,24,16,10]
meta={}
pos=0
for i,(a,b) in enumerate(zip(d,d[1:]),1):
 for suffix,shape,n in [('weight',[b,a],a*b),('bias',[b],b)]:
  meta[f'fc{i}.'+suffix]=dict(dtype='F32',shape=shape,data_offsets=[pos,pos+4*n])
  pos+=4*n
def encode(meta):
 h=json.dumps(meta,separators=(',',':')).encode()
 h+=b' '*(-len(h)%8)
 return struct.pack('<Q',len(h))+h+data[:pos]
blob=encode(meta)
assert len(data)==pos+297*40
P('deep.safetensors').write_bytes(blob)
