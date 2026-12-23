#!/bin/bash
set -eu
ko=$1
p=/sys/bus/pci/devices/0000:01:00.0
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" != 8bfe59cc-ccfb-4588-9b6f-49bb7a510653
test "$boot" = "$(head -1 round91-state.txt)"
expected=e28a34fc238d2b97552fb030ae9ca328c70d71aa
bad='kiq89 |ring77 |ring76 halt|ring76 PRIME confirmed|mec90 |kernel BUG|Oops:'
if test "$boot" = 51621259-720c-4255-b082-a0829a8db0b3; then
    expected=123bd0b874bd013fa49ee892aa5a2963f7482f54
    test "$(head -1 round90-state.txt)" = "$boot"
    test "$(cat "$p/enable")" = 0
    events=$(journalctl -k -b --no-pager -g "$bad")
    test "$(echo "$events" |wc -l)" = 9
    echo "$events" |grep -q 'ring76 PRIME confirmed op=0x22 tcc=0xff00'
    echo "$events" |grep -q 'kiq89 owner=2.1.0 ctl=0x10 version=0x90'
    echo "$events" |grep -q 'kiq89 restored=0xffffff00 result=-5 diagnostic stop'
    echo "$events" |grep -q 'kiq89 restored=0xffffff00 result=-61 diagnostic stop'
    echo "$events" |grep -q 'kiq89 CPC op=0x22 rc=0'
    test "$(echo "$events" |grep -c 'selected=160 direct=32')" = 2
elif journalctl -k -b --no-pager -g "$bad" |grep -Eq "$bad"; then
    echo 'Prior trial or kernel failure. Stop.' >&2
    exit 1
fi
test "$(cat "$p/vendor" "$p/device" |paste -sd:)" = 0x1002:0x13fd
test ! -L "$p/driver"
test "$(cat /sys/module/amdgpu/initstate)" = live
test "$(cat /sys/module/amdgpu/refcnt)" = 0
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = "$expected"
test -z "$(find /sys/bus/pci/drivers/amdgpu/ -maxdepth 1 -name '????:??:??.?' -print -quit)"
test "$(cat "$p/power_state")" = D0
test "$(cat "$p/power/runtime_status")" = active
test "$(basename "$(readlink -f /sys/bus/pci/devices/0000:03:00.0/driver)")" = nouveau
test "$(modinfo -F vermagic "$ko" |cut -d' ' -f1)" = "$(uname -r)"
test "$(sha256sum "$ko" |cut -d' ' -f1)" = a6314d63a1f8d7887ea6c63b4e2f28c7c8837cab8a75aa1099b0b2b4a82052e7
test "$(sha256sum /lib/firmware/amdgpu/ip_discovery.bin |cut -d' ' -f1)" = 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5
modinfo -F parm "$ko" | grep -q "^prime_kiq_trial:"
test "$(setpci -s 0000:00:18.0 104.L 110.L 114.L 118.L 11c.L | paste -sd:)" = 80000001:0000001f:00047000:00000000:00000000
mkdir /run/4700s-r91-once
rmmod amdgpu
test ! -e /sys/module/amdgpu
insmod "$ko" ipd_13fd_stop_after_early=0 discovery=2 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 ip_block_mask=239 dc=0 fw_load_type=0 prime_atom_trace=1 prime_atom_memory=1 prime_ring_trial=1 prime_scratch_first=1 prime_aux_ic=2 async_gfx_ring=1 prime_kiq_trial=1 prime_tcc_window=1 prime_vm_mode=1 runpm=0 ppfeaturemask=0xfff73fff mmhub_13fd_sync_fb=1 vm_update_mode=3
cat /sys/module/amdgpu/{initstate,refcnt,parameters/ipd_13fd_stop_after_early,parameters/discovery}
od -An -tx1 /sys/module/amdgpu/notes/.note.gnu.build-id
cat /sys/module/amdgpu/parameters/{prime_kiq_trial,prime_rb_avail,prime_jt_check,prime_rb_rearm,prime_queue_trace,prime_rb_mode,async_gfx_ring,prime_fetch_detail,prime_ring_perf,prime_aux_ic,prime_scratch_first,prime_ring_trial,prime_atom_memory,prime_tcc_window,prime_vm_mode,runpm,ppfeaturemask}
if test ! -L "$p/driver"; then
    python3 -I "$PWD/round91-post.py"
fi
