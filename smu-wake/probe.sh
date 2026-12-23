#!/bin/bash
echo "=== probe $(date -Is) ==="
ls -l /dev/dri/
python3 - <<'EOF'
import os,fcntl,array,struct
fd=os.open('/dev/dri/renderD129',os.O_RDWR)
print("open OK fd",fd)
# DRM_IOCTL_AMDGPU_INFO = 0xc0186441 ; query GPU_INFO (0x1)
buf=bytearray(64); out=array.array('I',[0x1,8,0,0])
arr=array.array('I',struct.unpack('16I',bytes(buf)))
os.close(fd)
EOF
echo "=== vulkaninfo ==="
timeout 90 vulkaninfo --summary 2>&1 | head -60
echo "=== clinfo ==="
timeout 90 clinfo 2>&1 | head -40
