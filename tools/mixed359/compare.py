from pathlib import Path
import base64,collections,sys
s=Path(sys.argv[1] if len(sys.argv)>1 else 'bc.log').read_text()
shapes=Path('unique').read_text().splitlines()
assert len(set(shapes))==len(shapes) and len(shapes) in (7,43)
for f in ['point','linear','minlinear','maglinear']:
 data={}
 for mode in ['stock','control','test']:
  prefix='BEGIN '+f+' '+mode+'\n'
  assert s.count(prefix)==1
  body=s.split(prefix)[1].split('DATA '+f+' '+mode+' ')
  a=body[0].splitlines()
  assert [' '.join(l.split()[1:4]) for l in a if l.startswith('PASS ')]==shapes
  if mode!='stock':
   count=len(shapes)
   views=[('VIEW286 ',43),('MIP285 ',294)] if count==43 else [('cyan227 view ',7)]
   for k,n in views+[('SAMPLE286 ',4),('CYAN244 permitted graphics submit',count),('BOUND241 ',count)]:
    assert sum(l.startswith(k) for l in a)==n,(k,sum(l.startswith(k) for l in a))
  data[mode]=base64.b64decode(body[1].splitlines()[0],validate=True)
  assert len(data[mode])==len(shapes)*4096
 assert len(set(data['stock']))>100
 if f in ('point','linear'):assert data['control']==data['test']
 else:assert not any(data['control'])
 for i,k in enumerate(['lod','fraction','gradient','implicit']):
  delta=collections.Counter(abs(a-b) for j,(a,b) in enumerate(zip(data['stock'],data['test'])) if (j//64)%4==i)
  print(f,k,'max',max(delta),'diff',sum(delta.values())-delta[0],'above 1',sum(v for k,v in delta.items() if k>1))
  assert max(delta) <= (0 if f=="point" else 1) and sum(delta.values())==len(shapes)*1024
