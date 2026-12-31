"""Persistent slot and numerical checks for cyan_compute 1.5."""
from contextlib import ExitStack
from cyan_compute import Device,Resident
from check_matrix import f32,inputs,reference
import errno,fcntl,struct,sys,time

def expect(code,fn,*args):
    try:fn(*args)
    except OSError as exc:
        if exc.errno==code:return
        raise
    raise RuntimeError('Expected error was missing')

def same(a,b):
    if struct.pack('<512f',*a)!=struct.pack('<512f',*b):
        raise ArithmeticError('Result mismatch')

def check(node,after_job=None):
    a,b=inputs(151)
    with ExitStack() as stack:
        devices=[stack.enter_context(Device(node)) for _ in range(5)]
        d,e,f,g,h=devices
        d.put(0,a)
        d.put(1,b)
        expect(errno.ENOENT,e.get,0)
        expect(errno.ENOENT,d.get,7)
        expect(errno.ENOENT,d.run,'add',0,7,2)
        for args in [(0,1,1,0),(0,1,8,0),(0,1,2,6),(0xffffffff,0,2,1)]:
            expect(errno.EINVAL,fcntl.ioctl,d.fd,0x40106446,Resident(*args),True)
        for other in (e,f,g):
            other.put(0,b)
            same(other.get(0),b)
        expect(errno.ENOSPC,h.put,0,a)
        f.close()
        h.put(1,a)
        expect(errno.ENOENT,h.get,0)
        same(d.get(0),a)
        def run(idx,client,op,left,right,dest):
            client.run(op,left,right,dest)
            time.sleep(.4)
            if after_job:after_job(idx)
            print(idx,op,flush=True)
        run(1,d,'sub',0,1,2)
        run(2,d,'mul',2,2,3)
        same(d.get(3),[f32(f32(x-y)**2) for x,y in zip(a,b)])
        run(3,d,'matrix',0,1,4)
        run(4,d,'add',4,0,5)
        run(5,d,'max',5,1,6)
        run(6,d,'min',6,0,7)
        expected=[min(max(f32(z+x),y),x) for z,x,y in zip(reference(a,b),a,b)]
        same(d.get(7),expected)
        run(7,g,'add',0,0,7)
        same(g.get(7),[f32(x+x) for x in b])
        same(d.get(7),expected)
        same(d.get(4),reference(a,b))
        d.close()
        with Device(node) as new:
            new.put(0,b)
            expect(errno.ENOENT,new.get,7)
        print('Slot checks passed')

if __name__=='__main__':
    check(sys.argv[1])
