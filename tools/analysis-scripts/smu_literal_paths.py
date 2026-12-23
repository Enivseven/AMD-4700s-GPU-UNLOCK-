def trace(names,ops,sizes,lit):
 targets=list(names)
 hits=set()
 for origin,s in ops.items():
  if not s.startswith('l32r '):continue
  ptr=lit(origin)
  if min(abs(ptr-t) for t in targets)>4096:continue
  todo=[(origin+3,s.split()[1][:-1],ptr)]
  seen=set()
  while todo:
   pc,r,x=todo.pop()
   if pc not in ops or (pc,r,x) in seen or abs(x-ptr)>4096:continue
   seen.add((pc,r,x))
   op,_,arg=ops[pc].partition(' ')
   a=arg.split(', ')
   nxt=pc+sizes[pc]
   if op.startswith(('entry','ret','jx')):continue
   if op.startswith('b') or op=='j':
    if a[-1].startswith('0x') and int(a[-1],16)>pc:todo.append((int(a[-1],16),r,x))
    if op=='j':continue
   elif op.startswith('call'):
    if not op.endswith('8') or int(r[1:])>=8:continue
   else:
    width={'l8ui':1,'s8i':1,'l16ui':2,'l16si':2,'s16i':2,'l32i':4,'s32i':4,'lsi':4,'ssi':4}.get(op.split('.')[0])
    if width and a[1]==r:
     addr=x+int(a[2],0)
     for t in targets:
      if addr<=t<addr+width:hits.add((t,pc,origin,ops[pc]))
    if op in ('mov','mov.n','addi','addi.n','addmi') and a[1]==r:
     todo.append((nxt,a[0],x+(int(a[2],0) if len(a)>2 else 0)))
    if a[0]==r and not op.startswith(('s8i','s16i','s32i','memw','wsr')):continue
   todo.append((nxt,r,x))
 return hits
