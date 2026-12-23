#!/bin/bash
set -eu
ko=$1
p=/sys/bus/pci/devices/0000:01:00.0
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" != 51621259-720c-4255-b082-a0829a8db0b3
test "$boot" = "$(head -1 round94-state.txt)"
expected=e28a34fc238d2b97552fb030ae9ca328c70d71aa
bad='shader94 |kiq89 |kcq93 |ring77 |ring76 halt|ring76 PRIME confirmed|kernel BUG|Oops:'
events=$(journalctl -k -b --no-pager -g "$bad")
if test "$boot" = cb7aa63b-65d5-4411-adf2-f92988ac1353; then
    expected=3b642dba3ec62a85e411312e4ea9489675e15347
    test "$(head -1 round93-state.txt)" = "$boot"
    test "$(cat "$p/enable")" = 0
    test "$(echo "$events" |wc -l)" = 29
    echo "$events" |grep -q 'kiq89 test=0 check=0 scratch=0xdeadbeef'
    echo "$events" |grep -q 'kiq89 stop active=0x0 mec=0x50000000 cpc=0x0'
    echo "$events" |grep -q 'kiq89 restored=0xffffff00 result=0 diagnostic stop'
    if echo "$events" |grep -Eq 'kernel BUG|Oops:|shader94 |ring77 |ring76 halt'; then exit 1; fi
    test "$(echo "$events" |grep -c 'kiq89 restored=0xffffff00 result=0 diagnostic stop')" = 2
    echo "$events" |grep -q 'kcq93 unmap=0 issued=1 check=0 result=0'
    echo "$events" |grep -q 'kcq93 fence=0x9300cafe expected=0x9300cafe'
elif echo "$events" |grep -Eq "$bad"; then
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
test "$(sha256sum "$ko" |cut -d' ' -f1)" = dce8884b15bb8fd753dbc076aff1125f6b2585f11c1e5be057554e556a3eb988
test "$(sha256sum /lib/firmware/amdgpu/ip_discovery.bin |cut -d' ' -f1)" = 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5
modinfo -F parm "$ko" | grep -q "^prime_shader_trial:"
test "$(setpci -s 0000:00:18.0 104.L 110.L 114.L 118.L 11c.L | paste -sd:)" = 80000001:0000001f:00047000:00000000:00000000
mkdir /run/4700s-r94-once
rmmod amdgpu
test ! -e /sys/module/amdgpu
insmod "$ko" ipd_13fd_stop_after_early=0 discovery=2 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 ip_block_mask=239 dc=0 fw_load_type=0 prime_atom_trace=1 prime_atom_memory=1 prime_ring_trial=1 prime_scratch_first=1 prime_aux_ic=2 async_gfx_ring=1 prime_kiq_trial=1 prime_kiq_both=1 prime_kcq_trial=1 prime_shader_trial=1 prime_tcc_window=1 prime_vm_mode=1 runpm=0 ppfeaturemask=0xfff73fff mmhub_13fd_sync_fb=1 vm_update_mode=3
cat /sys/module/amdgpu/{initstate,refcnt,parameters/ipd_13fd_stop_after_early,parameters/discovery}
od -An -tx1 /sys/module/amdgpu/notes/.note.gnu.build-id
cat /sys/module/amdgpu/parameters/{prime_shader_trial,prime_kcq_trial,prime_kiq_both,prime_kiq_trial,prime_rb_avail,prime_jt_check,prime_rb_rearm,prime_queue_trace,prime_rb_mode,async_gfx_ring,prime_fetch_detail,prime_ring_perf,prime_aux_ic,prime_scratch_first,prime_ring_trial,prime_atom_memory,prime_tcc_window,prime_vm_mode,runpm,ppfeaturemask}
if test ! -L "$p/driver"; then
    python3 -I "$PWD/round94-post.py"
fi
