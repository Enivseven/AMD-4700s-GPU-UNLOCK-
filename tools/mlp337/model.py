"""Small fixed-topology SafeTensors adapter. Only raw FP32 data reaches Vulkan."""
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
def parse(blob):
 need(8<len(blob)<=65536)
 size,=struct.unpack_from('<Q',blob)
 need(0<size<=32768 and blob[8:9]==b'{' and 8+size<len(blob))
 header=json.loads(blob[8:8+size].decode('utf8'),object_pairs_hook=unique)
 meta=header.pop('__metadata__',{})
 need(isinstance(meta,dict) and all(type(v)==str for v in meta.values()))
 depth=len(header)//2
 need(2<=depth<=7)
 keys=[f'fc{i}.{k}' for i in range(1,depth+1) for k in ('weight','bias')]
 need(set(header)==set(keys))
 data=blob[8+size:]
 pos=0
 tensors={}
 for k,t in sorted(header.items(),key=lambda x:x[1]['data_offsets'][0]):
  need(set(t)=={'shape','dtype','data_offsets'} and t['dtype']=='F32')
  shape=t['shape']
  need(isinstance(shape,list) and len(shape) in (1,2) and all(type(d)==int and 1<=d<=64 for d in shape))
  start,end=t['data_offsets']
  need(type(start)==type(end)==int and start==pos and end==start+4*math.prod(shape) and end<=len(data))
  tensors[k]=(shape,struct.unpack_from('<%df'%math.prod(shape),data,start))
  pos=end
 need(pos==len(data))
 layers=[]
 for i in range(1,depth+1):
  (out,ins),weights=tensors[f'fc{i}.weight']
  shape,bias=tensors[f'fc{i}.bias']
  need(shape==[out] and out<=(10 if i==depth else 32))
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
 values=[]
 for i,layer in enumerate(layers[:-1]):
  values+=matrix(layer,64,32)
  values+=matrix(layers[-1],32,10) if i==len(layers)-2 else [0]*330
  if not i:
   for row in rows:
    need(type(row)==list and len(row)==f)
    values+=row+[0]*(64-f)
   values+=[0]*((32-len(rows))*64)
 need(all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=65536 for x in values))
 n=len(layers)-1
 need(len(values)==2048+2410*n)
 return bytes([n])+struct.pack('<%df'%len(values),*values),len(rows),layers[-1][1]
def load(model,inputs):
 return pack(bounded(model),json.loads(bounded(inputs).decode('utf8')))
