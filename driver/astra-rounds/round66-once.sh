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
test "$(sha256sum "$ko" |cut -d' ' -f1)" = 2db71ec3ba582d36b46b22c9462d0f5c972ed509ff8724fdb50aeb391275e905
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d " \n")" = 0c2220400a88e8c3f7ddc1d045b7285b9e5a1e42
mkdir /run/4700s-r66-once
rmmod amdgpu
insmod "$ko" ipd_13fd_trace=1 discovery=-1
cat /sys/module/amdgpu/{initstate,refcnt,parameters/ipd_13fd_trace,parameters/discovery}
od -An -tx1 /sys/module/amdgpu/notes/.note.gnu.build-id
