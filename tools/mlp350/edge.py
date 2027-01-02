"""Generate deterministic cases that use the last neuron of every hidden layer."""
import json,struct,runpy,subprocess,sys
from pathlib import Path
pack=runpy.run_path('model.py')['pack']
def make(dims):
    body=bytearray()
    header={}
    for i,(ins,out) in enumerate(zip(dims,dims[1:]),1):
        last=i==len(dims)-1
        weights=[0]*(ins*out)
        weights[ins*out-1]=2 if last else 1
        if last:weights[ins-1]=-3
        bias=[1]*out if last else [0]*out
        for key,shape,arr in [('weight',[out,ins],weights),('bias',[out],bias)]:
            pos=len(body)
            body.extend(struct.pack('<%df'%len(arr),*arr))
            header[f'fc{i}.'+key]=dict(dtype='F32',shape=shape,data_offsets=[pos,len(body)])
    meta=json.dumps(header).encode()
    meta+=b' '*(-len(meta)%8)
    return struct.pack('<Q',len(meta))+meta+body
rows=[[0,x] for x in (4,-2,0,1.5)]
expect=[[1-3*max(r[1],0),1+2*max(r[1],0)] for r in rows]
for dims,mask in [([2,33,2],2),([2,64,2],2),([2,64,64,2],10),([2,7,48,32,2],4),
                  ([2,33,32,33,2],18),([2,32,32,32,32,32,32,2],0)]:
    data=make(dims)
    packed,n,w=pack(data,rows)
    assert n==4 and w==2 and packed[1]==mask
    if len(sys.argv)>1:
        out=subprocess.check_output(sys.argv[1:],input=packed,stderr=subprocess.DEVNULL,text=False)
        got=[[float.fromhex(v) for v in x.split()[2:4]] for x in out.decode().splitlines() if x.startswith('row ')]
        assert len(got)==32 and got[:4]==expect
    if dims==[2,64,2]:
        Path('edge.safetensors').write_bytes(data)
        Path('edge.json').write_text(json.dumps(rows))
        Path('edge.expected').write_text(json.dumps(expect))
for dims in ([2,65,2],[2,33,33,33,2],[2,32,32,32,32,32,33,2]):
    try:pack(make(dims),rows)
    except ValueError:continue
    raise AssertionError('limit ignored')
print('6 layouts and 3 rejections passed')
