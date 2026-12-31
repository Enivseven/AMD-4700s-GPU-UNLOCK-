"""Exercise the actual driver layout validator with local firmware and damaged in-memory copies."""
from pathlib import Path
import lzma,struct,subprocess,tempfile,sys
src=Path(sys.argv[1]).read_text()
a=src.index('static int gfx10_layout187(')
b=src.index('\n}',a)+2
header="""
#include <stddef.h>
#include <stdint.h>
#include <errno.h>
typedef uint32_t u32, __le32;
#define le32_to_cpu(x) (x)
#define le32_to_cpup(p) (*(p))
struct firmware {size_t size; const unsigned char *data;};
struct gfx_firmware_header_v1_0 {
 struct {u32 pad[4],ucode_version,ucode_size_bytes,ucode_array_offset_bytes,crc;} header;
 u32 feature,jt_offset,jt_size;
};
"""
with tempfile.TemporaryDirectory() as d:
 import ctypes as c
 so=Path(d)/'layout.so'
 subprocess.run(['cc','-shared','-fPIC','-O2','-Wall','-Werror','-x','c','-','-o',str(so)],input=header+src[a:b].replace('static int','int',1),text=True,check=True)
 class FW(c.Structure):
  _fields_=[('size',c.c_size_t),('data',c.c_void_p)]
 test=c.CDLL(str(so)).gfx10_layout187
 test.argtypes=[c.POINTER(FW),c.c_uint,c.c_uint]
 for name,v,n in [('pfp',148,128),('ce',37,96),('me',99,128)]:
  data=lzma.open('/lib/firmware/amdgpu/cyan_skillfish2_'+name+'.bin.xz').read()
  buf=c.create_string_buffer(data)
  fw=FW(len(data),c.addressof(buf))
  assert test(c.byref(fw),v,n)==0
  for off in [16,20,24,36,40,272,276,352,364]:
   buf[off]=data[off]^1
   assert test(c.byref(fw),v,n)<0
   buf[off]=data[off]
  fw.size-=1
  assert test(c.byref(fw),v,n)<0
  payload=data[512:-256]
  assert len(payload)==0x40000+n*4
  t=struct.unpack_from('<%dI'%n,payload,0x40000)
  old=struct.unpack_from('<%dI'%n,data,0x40100)
  assert len(set(t)-{0,0xffffffff})>=4 and old[:64]==(0,)*64 and old[64:]==t[:-64]
  print(name,'passed layout, ten negative cases, table words',n,'nonzero',sum(bool(x) for x in t))
