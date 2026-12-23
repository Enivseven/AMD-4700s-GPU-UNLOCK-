"""Offline branch check for BC ASIC_Init siblings. Offsets in bytes unless stated."""
import subprocess,sys
expected={0x1a:'370000 030041e30d 33054101000000 1b05410b 0102060041 0d251f0e03 5b',0x19:'370000 5b',0x18:'0105600f000000f4 0105620f00000000 5b',0x3d:'5b'}
for t,seq in expected.items():
 s=subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',hex(t)],text=True)
 assert [l.split()[3] for l in s.splitlines()]==seq.split()
 print(hex(t),s.strip())
for size in (256,512,2048,2049,4096):
 print('MiB',size,'index6',((size-1)&0xffffffff)>>11,'0x387c low byte from zero',0|3)
