"""Small convolutional and dense SafeTensors adapter. Only raw FP32 data reaches Vulkan."""
import math,struct,json,os,stat
from pathlib import Path
def need(b):
 if not b:raise ValueError('unsupported model or inputs')
def unique(pairs):
 d=dict(pairs)
 need(len(d)==len(pairs))
 return d
def bounded(path):
 fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:
  need(stat.S_ISREG(os.fstat(fd).st_mode))
  data=f.read(65537)
 need(0<len(data)<=65536)
 return data
def conv_layer(tensors,meta,i,shape):
 # SafeTensors stores convolution weights in OIHW order. A row is one
 # receptive field. Keep the same C,H,W order when flattening for fc1.
 key=f'conv{i}'
 (out,channels,kh,kw),kernel=tensors[key+'.weight']
 dims,bias=tensors[key+'.bias']
 c,h,w=shape
 need(channels==c and dims==[out] and 1<=c*h*w<=64)
 stride=meta.get(key+'.stride','1')
 pad=meta.get(key+'.padding','0')
 need(stride in ('1','2','3','4') and pad in ('0','1','2','3'))
 stride,pad=int(stride),int(pad)
 oh=(h+2*pad-kh)//stride+1
 ow=(w+2*pad-kw)//stride+1
 need(oh>0 and ow>0 and out*oh*ow<=64 and pad<min(kh,kw))
 weights=[]
 biases=[]
 for oc in range(out):
  for y in range(oh):
   for x in range(ow):
    row=[0.]*(c*h*w)
    for ic in range(c):
     for dy in range(kh):
      iy=y*stride+dy-pad
      if not 0<=iy<h:continue
      for dx in range(kw):
       ix=x*stride+dx-pad
       if 0<=ix<w:
        row[(ic*h+iy)*w+ix]=kernel[((oc*c+ic)*kh+dy)*kw+dx]
    weights.extend(row)
    biases.append(bias[oc])
 return (c*h*w,out*oh*ow,tuple(weights),tuple(biases)),(out,oh,ow)

def parse(blob):
 need(8<len(blob)<=65536)
 size,=struct.unpack_from('<Q',blob)
 need(0<size<=32768 and blob[8:9]==b'{' and 8+size<len(blob))
 header=json.loads(blob[8:8+size].decode('utf8'),object_pairs_hook=unique)
 meta=header.pop('__metadata__',{})
 need(isinstance(meta,dict) and all(type(v)==str for v in meta.values()))
 depth=len(header)//2
 need(2<=depth<=7)
 conv=sum(k.startswith('conv') and k.endswith('.weight') for k in header)
 need(conv<depth)
 keys=[f'{kind}{i}.{k}' for kind,n in [('conv',conv),('fc',depth-conv)] for i in range(1,n+1) for k in ('weight','bias')]
 if conv:
  need(meta.get('architecture')=='conv2d-relu-v1')
  valid={'architecture','input_chw'}|{f'conv{i}.{k}' for i in range(1,conv+1) for k in ('stride','padding')}
  need(set(meta)<=valid)
  shape0=meta.get('input_chw','').split(',')
  need(len(shape0)==3 and all(v.isascii() and v.isdecimal() and len(v)<=2 and 1<=int(v)<=64 for v in shape0))
  chw=tuple(map(int,shape0))
 else:
  need('input_chw' not in meta and meta.get('architecture')!='conv2d-relu-v1')
 need(set(header)==set(keys))
 data=blob[8+size:]
 pos=0
 tensors={}
 for k,t in sorted(header.items(),key=lambda x:x[1]['data_offsets'][0]):
  need(set(t)=={'shape','dtype','data_offsets'} and t['dtype']=='F32')
  shape=t['shape']
  need(isinstance(shape,list) and len(shape)==(1 if k.endswith('.bias') else 4 if k.startswith('conv') else 2) and all(type(d)==int and 1<=d<=64 for d in shape))
  start,end=t['data_offsets']
  need(type(start)==type(end)==int and start==pos and end==start+4*math.prod(shape) and end<=len(data))
  tensors[k]=(shape,struct.unpack_from('<%df'%math.prod(shape),data,start))
  need(all(math.isfinite(x) and abs(x)<=65536 for x in tensors[k][1]))
  pos=end
 need(pos==len(data))
 layers=[]
 for i in range(1,conv+1):
  layer,chw=conv_layer(tensors,meta,i,chw)
  layers.append(layer)
 for i in range(1,depth-conv+1):
  (out,ins),weights=tensors[f'fc{i}.weight']
  shape,bias=tensors[f'fc{i}.bias']
  need(shape==[out] and out<=(10 if i==depth-conv else 64))
  if layers:need(ins==layers[-1][1])
  layers.append((ins,out,weights,bias))
 return layers

def pack(blob,rows):
 layers=parse(blob)
 need(type(rows)==list and 1<=len(rows)<=32)
 def matrix(layer,height,width):
  ins,outs,w,b=layer
  return [w[j*ins+i] if i<ins and j<outs else b[j] if i==height and j<outs else 0
          for i in range(height+1) for j in range(width)]
 f=layers[0][0]
 tiles=[]
 seconds=0
 for ins,outs,w,b in layers[:-1]:
  for start in range(0,outs,32):
   if start:
    seconds|=1<<len(tiles)
   size=min(32,outs-start)
   tiles.append((ins,size,w[start*ins:(start+size)*ins],b[start:start+size]))
 final=layers[-1]
 if final[0]>32:
  # Recover signed linear logits with ReLU(z) - ReLU(-z).
  ins,out,w,b=final
  tiles.append((ins,2*out,w+tuple(-x for x in w),(0,)*(2*out)))
  final=(2*out,out,tuple(int(i==j)-int(i==j+out) for j in range(out) for i in range(2*out)),b)
 n=len(tiles)
 need(1<=n<=6)
 values=[]
 for i,layer in enumerate(tiles):
  values+=matrix(layer,64,32)
  values+=matrix(final,32,10) if i==n-1 else [0]*330
  if not i:
   for row in rows:
    need(type(row)==list and len(row)==f)
    values+=row+[0]*(64-f)
   values+=[0]*((32-len(rows))*64)
 need(all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=65536 for x in values))
 need(len(values)==2048+2410*n)
 return bytes([n,seconds])+struct.pack('<%df'%len(values),*values),len(rows),layers[-1][1]
def load(model,inputs):
 return pack(bounded(model),json.loads(bounded(inputs).decode('utf8')))
