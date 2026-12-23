#!/bin/bash
set -eu
ko=$1
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = afdcb1f3-bd19-4344-b32b-94154db06284
test "$(cat "$p/vendor" "$p/device" |paste -sd:)" = 0x1002:0x13fd
test ! -L "$p/driver"
test "$(cat "$p/power_state")" = D0
test "$(cat "$p/power/runtime_status")" = active
test "$(cat /sys/module/amdgpu/refcnt)" = 0
test "$(cat /sys/module/amdgpu/initstate)" = live
test "$(basename "$(readlink -f /sys/bus/pci/devices/0000:03:00.0/driver)")" = nouveau
test -z "$(find /sys/bus/pci/drivers/amdgpu/ -maxdepth 1 -name '????:??:??.?' -print -quit)"
test "$(modinfo -F vermagic "$ko" |cut -d' ' -f1)" = "$(uname -r)"
test "$(sha256sum "$ko" |cut -d' ' -f1)" = 0052228a166538a2b0b9c6c200c14473d79b9f71e3acda6b3955634bcf37606f
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d " \n")" = f7a1e860b870b54c016aa2f03e81957beb82ff21
test "$(sha256sum /lib/firmware/amdgpu/ip_discovery.bin |cut -d' ' -f1)" = 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5
modinfo -F parm "$ko" | grep -q '^ipd_13fd_stop_after_early:'
mkdir /run/4700s-r66-file-once
rmmod amdgpu
insmod "$ko" ipd_13fd_stop_after_early=1 discovery=2 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 ip_block_mask=31 dc=0 fw_load_type=2 vm_update_mode=3
cat /sys/module/amdgpu/{initstate,refcnt,parameters/ipd_13fd_stop_after_early,parameters/discovery}
od -An -tx1 /sys/module/amdgpu/notes/.note.gnu.build-id
