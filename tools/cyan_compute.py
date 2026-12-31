"""Small native x86-64 Linux client for the experimental cyan_compute v1 driver."""
import ctypes as c
import errno
import fcntl
import os
import time
import struct

class Version(c.Structure):
    _fields_ = [(k,c.c_int) for k in ('major','minor','patch')] + [
        (k+suffix,t) for k in ('name','date','desc')
        for suffix,t in [('_len',c.c_size_t),('',c.c_void_p)]]

class Add(c.Structure):
    _fields_ = [('version',c.c_uint32),('count',c.c_uint32)] + [
        (k,c.c_uint32*512) for k in ('x','y','result')]

class Transfer(c.Structure):
    _fields_=[('slot',c.c_uint32),('write',c.c_uint32),('data',c.c_uint32*512)]

class Resident(c.Structure):
    _fields_=[(name,c.c_uint32) for name in ('left','right','dest','op')]

class Math(Add):
    _fields_ = [('op',c.c_uint32)]

class Program(Add):
    _fields_ = [('length',c.c_uint32),('steps',c.c_uint32*16)]

FP_OPS = ('add','sub','mul','min','max')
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

    def fp32(self,steps,x,y):
        """Apply up to 16 binary32 steps, starting from X. Use finite normal inputs."""
        if self.minor<3:
            raise NotImplementedError('FP32 requires cyan_compute 1.3')
        if not 1<=len(steps)<=16 or len(x)!=len(y) or len(x)>4096:
            raise ValueError('Expected 1..16 steps and equal lengths up to 4096')
        words=[FP_OPS.index(op)+8*('y','x','acc').index(src) for op,src in steps]
        return self._float_dispatch(x,y,words)

    def matrix_pair(self,a,b):
        """Multiply two independent pairs of 16x16 matrices, packed row-major."""
        if self.minor<4:
            raise NotImplementedError('Matrix pairs require cyan_compute 1.4')
        if len(a)!=512 or len(b)!=512:
            raise ValueError('Each input must contain two 16x16 matrices')
        return self._float_dispatch(a,b,None)

    def _float_dispatch(self,x,y,words):
        def bits(values):
            raw=struct.unpack(f'<{len(values)}I',struct.pack(f'<{len(values)}f',*values))
            if any((v&0x7fffffff)>=0x7f800000 or 0<(v&0x7fffffff)<0x800000 for v in raw):
                raise ValueError('Use finite normal binary32 numbers or zero')
            return raw
        raw=self._dispatch(bits(x),bits(y),0,words,True)
        return list(struct.unpack(f'<{len(raw)}f',struct.pack(f'<{len(raw)}I',*raw)))

    def _dispatch(self,x,y,op,words,fp=False):
        if len(x)!=len(y) or len(x)>4096:
            raise ValueError('Expected equal lengths up to 4096')
        result=[]
        for start in range(0,len(x),512):
            if words is not None:
                a=Program(version=1,count=512,length=len(words))
                a.steps[:len(words)]=words
                command=0x43 if fp else 0x42
            else:
                a=Math(version=1,count=512,op=op) if op else Add(version=1,count=512)
                command=0x44 if fp else (0x41 if op else 0x40)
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
            if any((v & 0x7fffffff if fp else v) for v in a.result[n:]):
                raise ArithmeticError('Nonzero padding')
            result.extend(a.result[:n])
        return result

    def _slot(self,index):
        if self.minor<5:
            raise NotImplementedError('Persistent buffers require cyan_compute 1.5')
        if type(index) is not int or not 0<=index<8:
            raise ValueError('Expected slot 0..7')
        return index

    def put(self,slot,values):
        """Upload 512 binary32 elements to a file-local slot."""
        a=Transfer(slot=self._slot(slot),write=1)
        if len(values)!=512:
            raise ValueError('Expected 512 values')
        a.data[:]=struct.unpack('<512I',struct.pack('<512f',*values))
        if any((v&0x7fffffff)>=0x7f800000 or 0<(v&0x7fffffff)<0x800000 for v in a.data):
            raise ValueError('Use finite normal binary32 numbers or zero')
        fcntl.ioctl(self.fd,request(0x45,a),a,True)

    def get(self,slot):
        """Download a valid slot as 512 binary32 values."""
        a=Transfer(slot=self._slot(slot))
        fcntl.ioctl(self.fd,request(0x45,a),a,True)
        return list(struct.unpack('<512f',bytes(a.data)))

    def run(self,operation,left,right,dest):
        """Submit a 16-byte command. The output must be separate from both inputs."""
        op=(*FP_OPS,'matrix').index(operation)
        job=Resident(self._slot(left),self._slot(right),self._slot(dest),op)
        if dest in (left,right):
            raise ValueError('Destination overlaps input')
        deadline=time.monotonic()+5
        while True:
            try:
                fcntl.ioctl(self.fd,0x40006446 | (c.sizeof(job)<<16),job,True)
                return
            except OSError as exc:
                if exc.errno!=errno.EAGAIN or time.monotonic()>=deadline:
                    raise
                self.retries+=1
                time.sleep(.045)

    def triangle(self,vertices):
        """Return 128x96 RGBA bytes from three vertices in half-pixel units."""
        if self.minor<6:
            raise NotImplementedError('Triangle requires cyan_compute 1.6')
        if len(vertices)!=3 or any(len(p)!=2 or type(p[0]) is not int or
                                    type(p[1]) is not int or not 0<=p[0]<=256 or
                                    not 0<=p[1]<=192 for p in vertices):
            raise ValueError('Three (x,y) integer pairs in 0..256 by 0..192 required')
        buf=(c.c_ubyte*(128*96*4))()
        cmd=struct.pack('<6IQ',*(p[0] for p in vertices),*(p[1] for p in vertices),c.addressof(buf))
        deadline=time.monotonic()+5
        while True:
            try:
                fcntl.ioctl(self.fd,0x40206447,cmd)
                return bytes(buf)
            except OSError as exc:
                if exc.errno!=errno.EAGAIN or time.monotonic()>=deadline:
                    raise
                self.retries+=1
                time.sleep(.045)

    def scene(self,faces):
        """Draw 1..4 triangles. Larger signed Z wins, with first face winning ties."""
        if self.minor<7:
            raise NotImplementedError('Scene requires cyan_compute 1.7')
        buf=(c.c_ubyte*(128*96*4))()
        cmd=scene_payload(faces,c.addressof(buf))
        deadline=time.monotonic()+5
        while True:
            try:
                fcntl.ioctl(self.fd,0x40986448,cmd)
                return bytes(buf)
            except OSError as exc:
                if exc.errno!=errno.EAGAIN or time.monotonic()>=deadline:
                    raise
                self.retries+=1
                time.sleep(.045)

    def texture(self,faces,rgba):
        """Draw two triangle pairs sharing one opaque 32x32 RGBA image."""
        if self.minor<8:
            raise NotImplementedError('Texture requires cyan_compute 1.8')
        buf=(c.c_ubyte*(128*96*4))()
        if len(faces)!=4 or not isinstance(rgba,(bytes,bytearray)) or len(rgba)!=4096:
            raise ValueError('Expected four triangles and 4096 RGBA bytes')
        cmd=bytearray(scene_payload(faces,c.addressof(buf)))
        cmd.extend(rgba)
        deadline=time.monotonic()+5
        while True:
            try:
                fcntl.ioctl(self.fd,0x50986449,cmd,True)
                return bytes(buf)
            except OSError as exc:
                if exc.errno!=errno.EAGAIN or time.monotonic()>=deadline:
                    raise
                self.retries+=1
                time.sleep(.045)

def scene_payload(faces,address):
    faces=list(faces)
    if not 1<=len(faces)<=4:
        raise ValueError('Expected 1..4 faces')
    words=[]
    for face in faces+[faces[-1]]*(4-len(faces)):
        if len(face)!=3 or any(len(p)!=3 or any(type(v) is not int for v in p)
                or not 0<=p[0]<=256 or not 0<=p[1]<=192 or not -8192<=p[2]<=8191
                for p in face):
            raise ValueError('Invalid (x,y,z) vertex')
        a,b,d=face
        if (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])<256:
            raise ValueError('Expected signed area at least 256')
        words.extend(v for axis in zip(*face) for v in axis)
    return struct.pack('<36iQ',*words,address)
