"""Only run on software Vulkan. No physical GPU selected."""
import ctypes as c,os,subprocess
from pathlib import Path
out=Path('tools/vk-test')
icd=Path('/usr/share/vulkan/icd.d/lvp_icd.x86_64.json')
assert icd.is_file()
env={'PATH':'/usr/bin:/bin','VK_DRIVER_FILES':str(icd),'VK_ICD_FILENAMES':str(icd),'MESA_SHADER_CACHE_DISABLE':'true','LP_NUM_THREADS':'1'}
subprocess.run(['gcc','-Wall','-Wextra','-Werror','-I'+str(out),'scripts/verify_compute.c','-l:libvulkan.so.1','-o',out/'verify'],check=True)
lib=c.CDLL('libshaderc_shared.so.1')
P,S,N=c.c_void_p,c.c_char_p,c.c_size_t
def fn(n,r,*args):
 f=getattr(lib,'shaderc_'+n);f.restype=r;f.argtypes=args;return f
compiler=fn('compiler_initialize',P)()
assert compiler
src=b"""#version 450
layout(local_size_x=64) in;
layout(binding=0,std430) buffer Data {uint a[];};
void main(){uint i=gl_GlobalInvocationID.x;a[i]=(a[i]^i)*1664525u+1013904223u;}
"""
def test(target,file,expected):
 p=subprocess.run([out/'verify',target,file],env=env,timeout=20,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 print(target,p.returncode,p.stdout.decode().strip())
 assert p.returncode==expected
for bad in (False,True):
 s=src.replace(b'4223u',b'4224u') if bad else src
 res=fn('compile_into_spv',P,P,S,N,c.c_int,S,S,P)(compiler,s,len(s),2,b'check.comp',b'main',None)
 assert res and fn('result_get_compilation_status',c.c_int,P)(res)==0
 f=out/('negative.spv' if bad else 'check.spv')
 f.write_bytes(c.string_at(fn('result_get_bytes',P,P)(res),fn('result_get_length',N,P)(res)))
 fn('result_release',None,P)(res)
 if not bad:test('0000:01:00.0',f,2)
 test('--software-test',f,3 if bad else 0)
fn('compiler_release',None,P)(compiler)
