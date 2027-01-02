"""Read boot-local kernel messages for an exact, bounded journal window."""
import ctypes as c
from pathlib import Path
import time
lib=c.CDLL('libsystemd.so.0')
p=c.c_void_p
s=c.c_char_p
z=c.c_size_t
def api(name,*args):
 fn=getattr(lib,'sd_journal_'+name)
 fn.argtypes=list(args)
 fn.restype=None if name=='close' else c.c_int
 def call(*a):
  value=fn(*a)
  if value is not None and value<0:raise OSError(-value,name)
  return value
 return call
_op=api('open',c.POINTER(p),c.c_int)
_close=api('close',p)
_match=api('add_match',p,p,z)
_limit=api('set_data_threshold',p,z)
_seek=api('seek_cursor',p,s)
_next=api('next',p)
_test=api('test_cursor',p,s)
_process=api('process',p)
_get=api('get_data',p,s,c.POINTER(p),c.POINTER(z))
class Journal:
 def __init__(self):
  self.j=p()
  _op(c.byref(self.j),1)
  try:
   boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
   for term in ('_BOOT_ID='+boot,'_TRANSPORT=kernel'):
    _match(self.j,term.encode(),0)
   _limit(self.j,0)
  except BaseException:
   self.close()
   raise
 def close(self):
  if self.j:_close(self.j)
  self.j=None
 def after(self,cursor):
  if not self.j:raise ValueError('journal closed')
  if not cursor or '\x00' in cursor:raise ValueError('invalid cursor')
  anchor=cursor.encode('ascii')
  deadline=time.monotonic()+2
  _process(self.j)
  _seek(self.j,anchor)
  if _next(self.j)!=1 or _test(self.j,anchor)!=1:raise ValueError('lost journal cursor')
  value=p()
  size=z()
  data=bytearray()
  while _next(self.j):
   _get(self.j,b'MESSAGE',c.byref(value),c.byref(size))
   if size.value>1048576 or len(data)+size.value>8388608 or time.monotonic()>deadline:
    raise RuntimeError('journal limit')
   item=c.string_at(value,size.value)
   if not item.startswith(b'MESSAGE=') or b'\0' in item:raise ValueError('bad record')
   data.extend(item[8:]+b'\n')
  return data.decode('utf8')
