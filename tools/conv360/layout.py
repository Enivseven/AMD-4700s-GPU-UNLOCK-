"""Independent output check using input-centric convolution scatter."""
import runpy,math,struct,json
M=runpy.run_path('model.py')
N=0
for c,h,w in [(1,8,8),(2,3,5),(3,2,4),(1,5,7)]:
 for kh,kw in [(1,1),(2,3),(3,2),(4,4)]:
  for pad in range(min(kh,kw)):
   for st in range(1,5):
    for oc in (1,2,5):
     oh=(h+2*pad-kh)//st+1
     ow=(w+2*pad-kw)//st+1
     if min(oh,ow)<1 or oh*ow*oc>64:continue
     k=[(i*7%17)-8 for i in range(oc*c*kh*kw)]
     x=[(i*3%13)-6 for i in range(c*h*w)]
     bias=list(range(oc))
     t={'conv1.weight':([oc,c,kh,kw],k),'conv1.bias':([oc],bias)}
     (nin,nout,a,b),shape=M['conv_layer'](t,{'conv1.stride':str(st),'conv1.padding':str(pad)},1,(c,h,w))
     assert shape==(oc,oh,ow) and nin==len(x) and nout==oc*oh*ow
     actual=[sum(u*v for u,v in zip(x,a[i*nin:(i+1)*nin]))+b[i] for i in range(nout)]
     expected=[bias[j//(oh*ow)] for j in range(nout)]
     for idx,pixel in enumerate(x):
      ic,r=divmod(idx,h*w)
      iy,ix=divmod(r,w)
      for j in range(nout):
       f,q=divmod(j,oh*ow)
       y,xpos=divmod(q,ow)
       dy,dx=iy+pad-y*st,ix+pad-xpos*st
       if 0<=dy<kh and 0<=dx<kw:
        expected[j]+=pixel*k[((f*c+ic)*kh+dy)*kw+dx]
     assert actual==expected
     N+=1
print(N,'convolution layouts verified')
def encode(meta):
 header={'__metadata__':meta}
 data=b''
 for key,shape in [('conv1.weight',[2,1,2,2]),('conv1.bias',[2]),('conv2.weight',[2,2,2,2]),('conv2.bias',[2]),('fc1.weight',[3,8]),('fc1.bias',[3])]:
  start=len(data)
  data+=struct.pack('<f',1)*math.prod(shape)
  header[key]=dict(dtype='F32',shape=shape,data_offsets=[start,len(data)])
 raw=json.dumps(header).encode()
 raw+=b' '*(-len(raw)%8)
 return struct.pack('<Q',len(raw))+raw+data
meta=dict(architecture='conv2d-relu-v1',input_chw='1,4,4')
assert M['pack'](encode(meta),[[1]*16])[0][:2]==bytes((2,0))
for bad in [{},{'architecture':'wrong'},{'input_chw':'1,8,8'},{'input_chw':'2,4,4'},{'input_chw':'1,4,3'},{'conv1.stride':'0'},{'conv2.padding':'3'},{'conv1.groups':'2'},{'conv1.dilation':'2'}]:
 try:M['pack'](encode(dict(meta,**bad) if bad else {}),[[1]*16])
 except ValueError:continue
 raise AssertionError(bad)
print('stacked convolution accepted, 9 invalid models rejected')
