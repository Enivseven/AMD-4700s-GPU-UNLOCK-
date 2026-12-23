from pathlib import Path
import re
b=Path(__file__).resolve().parent
s=(b/'round66-once.sh').read_text()
s=s.replace('0c2220400a88e8c3f7ddc1d045b7285b9e5a1e42','f7a1e860b870b54c016aa2f03e81957beb82ff21')
s=s.replace('2db71ec3ba582d36b46b22c9462d0f5c972ed509ff8724fdb50aeb391275e905',(b/'round66.sha256').read_text().split()[0])
s=s.replace('mkdir /run/4700s-r66-once','''test "$(sha256sum /lib/firmware/amdgpu/ip_discovery.bin |cut -d' ' -f1)" = 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5
modinfo -F parm "$ko" | grep -q '^ipd_13fd_stop_after_early:'
mkdir /run/4700s-r66-file-once''')
s=s.replace('ipd_13fd_trace=1 discovery=-1','ipd_13fd_stop_after_early=1 discovery=2 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 ip_block_mask=31 dc=0 fw_load_type=2 vm_update_mode=3')
s=s.replace('parameters/ipd_13fd_trace','parameters/ipd_13fd_stop_after_early')
(b/'round66-file-once.sh').write_text(s)
