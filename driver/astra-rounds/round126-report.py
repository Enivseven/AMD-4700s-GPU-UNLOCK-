import ctypes as c, struct,subprocess
l=c.CDLL('libLLVM-22.so')
P=c.c_void_p; S=c.c_char_p; I=c.c_int
def fun(n,r,*a):
 f=getattr(l,'LLVM'+n);f.restype=r;f.argtypes=a;return f
for suffix in ['TargetInfo','Target','TargetMC','AsmParser','AsmPrinter','Disassembler']:fun('InitializeAMDGPU'+suffix,None)()
triple=b'amdgcn-amd-amdhsa'
cpu=b'gfx1010'
asm=['s_getreg_b32 s5, hwreg(HW_REG_HW_ID1)', 'v_add_nc_u32_e32 v1, 0x12600000, v0', 'v_add_nc_u32_e32 v4, 17, v1', 'v_readfirstlane_b32 s4, v4', 's_nop 3', 's_store_dwordx2 s[4:5], s[0:1], 0', 's_waitcnt lgkmcnt(0)', 's_dcache_wb', 's_waitcnt lgkmcnt(0)', 's_endpgm']
ir=('target triple = "'+triple.decode()+'"\n'+'\n'.join('module asm "'+a+'"' for a in ['.text']+asm)+'\n').encode()
ctx=fun('ContextCreate',P)()
buf=fun('CreateMemoryBufferWithMemoryRangeCopy',P,S,c.c_size_t,S)(ir,len(ir),b'smoke')
err=S();mod=P();target=P()
assert not fun('ParseIRInContext',I,P,P,P,P)(ctx,buf,c.byref(mod),c.byref(err)),err.value
assert not fun('GetTargetFromTriple',I,S,P,P)(triple,c.byref(target),c.byref(err)),err.value
tm=fun('CreateTargetMachine',P,P,S,S,S,I,I,I)(target,triple,cpu,b'',2,0,0)
assert not fun('TargetMachineEmitToFile',I,P,P,S,I,P)(tm,mod,b'round126-report.o',1,c.byref(err)),err.value
d=open('round126-report.o','rb').read()
off=struct.unpack_from('<Q',d,40)[0]
num=struct.unpack_from('<H',d,60)[0]
sections=[struct.unpack_from('<IIQQQQIIQQ',d,off+i*64) for i in range(num)]
sec=next(x for x in sections if x[2]&4)
code=d[sec[4]:sec[4]+sec[5]]
print([hex(x) for x in struct.unpack('<%dI'%(len(code)//4),code)])
dc=fun('CreateDisasmCPU',P,S,S,P,I,P,P)(triple,cpu,None,0,None,None)
while code:
 out=c.create_string_buffer(256)
 n=fun('DisasmInstruction',c.c_size_t,P,S,c.c_uint64,c.c_uint64,P,c.c_size_t)(dc,code,len(code),0,out,256)
 assert n
 print(out.value.decode())
 code=code[n:]
