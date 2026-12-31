"""Small native x86-64 Linux client for the experimental cyan_compute v1 driver."""
import ctypes as c
import errno
import fcntl
import os
import time

class Version(c.Structure):
    _fields_ = [(k,c.c_int) for k in ('major','minor','patch')] + [
        (k+suffix,t) for k in ('name','date','desc')
        for suffix,t in [('_len',c.c_size_t),('',c.c_void_p)]]

class Add(c.Structure):
    _fields_ = [('version',c.c_uint32),('count',c.c_uint32)] + [
        (k,c.c_uint32*512) for k in ('x','y','result')]

class Math(Add):
    _fields_ = [('op',c.c_uint32)]

class Program(Add):
    _fields_ = [('length',c.c_uint32),('steps',c.c_uint32*16)]

OPS = ('add','sub','mul','xor','and','or','min','max')

def request(number, payload):
    return 0xc0006400 | number | (c.sizeof(payload)<<16)

class Device:
    def __init__(self,node):
        self.fd = os.open(node,os.O_RDWR|os.O_CLOEXEC)
        self.retries = 0
        try:
            name = c.create_string_buffer(64)
            v = Version(name_len=63,name=c.addressof(name))
            fcntl.ioctl(self.fd,request(0,v),v,True)
            self.minor = v.minor
            if name.value != b'cyan_compute' or v.major != 1:
                raise ValueError('Expected cyan_compute v1')
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.fd >= 0:
            fd,self.fd = self.fd,-1
            os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()

    def add(self,x,y):
        """Return uint32 sums for up to 4096 elements, padding the last hardware job."""
        return self.apply('add',x,y)

    def apply(self,operation,x,y):
        """Apply one unsigned 32-bit operation elementwise. Arithmetic wraps."""
        op=OPS.index(operation)
        if op and self.minor<1:
            raise NotImplementedError('Operation requires cyan_compute 1.1')
        return self._dispatch(x,y,op,None)

    def program(self,steps,x,y):
        """Start with X. Apply 1..16 (operation, source) pairs using y, x or acc."""
        if self.minor<2:
            raise NotImplementedError('Program requires cyan_compute 1.2')
        if not 1<=len(steps)<=16:
            raise ValueError('Expected 1..16 steps')
        words=[OPS.index(op)+8*('y','x','acc').index(src) for op,src in steps]
        return self._dispatch(x,y,0,words)

    def _dispatch(self,x,y,op,words):
        if len(x)!=len(y) or len(x)>4096:
            raise ValueError('Expected equal lengths up to 4096')
        result=[]
        for start in range(0,len(x),512):
            if words is not None:
                a=Program(version=1,count=512,length=len(words))
                a.steps[:len(words)]=words
                command=0x42
            else:
                a=Math(version=1,count=512,op=op) if op else Add(version=1,count=512)
                command=0x41 if op else 0x40
            n=min(512,len(x)-start)
            a.x[:n]=x[start:start+n]
            a.y[:n]=y[start:start+n]
            a.result[:]=[~(u+v) for u,v in zip(a.x,a.y)]
            deadline=time.monotonic()+5
            while True:
                try:
                    fcntl.ioctl(self.fd,request(command,a),a,True)
                    break
                except OSError as exc:
                    if exc.errno!=errno.EAGAIN or time.monotonic()>=deadline:
                        raise
                    self.retries+=1
                    time.sleep(.045)
            if any(a.result[n:]):
                raise ArithmeticError('Nonzero padding')
            result.extend(a.result[:n])
        return result
