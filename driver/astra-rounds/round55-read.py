import mmap,struct
from pathlib import Path
p=Path("/sys/bus/pci/devices/0000:01:00.0")
did=(p/"device").read_text().strip()
assert (p/"vendor").read_text().strip()=="0x1002" and did in ("0x13fd","0x13fe")
assert (p/"power_state").read_text().strip()=="D0" and (p/"power/runtime_status").read_text().strip()=="active"
assert (p/"resource5").stat().st_size==524288
assert ((not (p/"driver").exists()) if did=="0x13fd" else (p/"driver").resolve().name=="amdgpu")
with (p/"config").open("rb",buffering=0) as f: assert struct.unpack_from("<H",f.read(6),4)[0]&2
print("boot",Path("/proc/sys/kernel/random/boot_id").read_text().strip(),did)
with (p/"resource5").open("rb",buffering=0) as f,mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as m:
 for i in [7,11,12,13]: print("scratch",i,hex(struct.unpack_from("<I",m,0x130+i*4)[0]))
 for x in [0x50110,0x50114,0x50118]: print("umc",hex(x),hex(struct.unpack_from("<I",m,x)[0]))

