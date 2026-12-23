#!/bin/bash
set -eu
ko=$1
p=/sys/bus/pci/devices/0000:01:00.0
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" != 1edded11-6bab-47eb-946f-21db4e3cd7c1
test "$boot" = "$(head -1 round122-state.txt)"
test "$boot" = c974b45f-abf2-4ee6-bd62-43a827a3f70a
test "$boot" = "$(head -1 round121-state.txt)"
test "$(cat "$p/enable")" = 0
events=$(journalctl -k -b --no-pager -o cat --after-cursor="$(cat round121.cursor)")
test "$(echo "$events" |grep -c 'kiq89 owner=')" = 1
test "$(echo "$events" |grep -c 'sched119 trial=')" = 4
echo "$events" |grep -q 'sched119 trial=1 start=1 emitted=3 completed=3 status=1 mapping=2 verified=1 vmid=7'
echo "$events" |grep -q 'vm119 released'
echo "$events" |grep -q 'sched119 .*credits=0 rc=0'
echo "$events" |grep -q 'kcq93 unmapped queue=1.0.0 active=0x0 .*err=0x0 fault=0x0'
echo "$events" |grep -q 'kcq93 unmap=0 issued=1 check=0 result=0'
echo "$events" |grep -q 'kiq89 stop active=0x0 mec=0x50000000 cpc=0x0'
echo "$events" |grep -q 'kiq89 restored=0xffffff00 result=0 diagnostic stop'
if echo "$events" | grep -Eq 'kernel BUG|Oops:|WARNING:|MODE1 reset|stop unconfirmed|page fault|Memory manager not clean'; then exit 1; fi
test "$(cat "$p/vendor" "$p/device" |paste -sd:)" = 0x1002:0x13fd
test ! -L "$p/driver"
test "$(cat /sys/module/amdgpu/initstate)" = live
test "$(cat /sys/module/amdgpu/refcnt)" = 0
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = 7eed4e895cdfbc24d29ce39e55a79866e1582c38
test -z "$(find /sys/bus/pci/drivers/amdgpu/ -maxdepth 1 -name '????:??:??.?' -print -quit)"
test "$(cat "$p/power_state")" = D0
test "$(cat "$p/power/runtime_status")" = active
test "$(basename "$(readlink -f /sys/bus/pci/devices/0000:03:00.0/driver)")" = nouveau
test "$(modinfo -F vermagic "$ko" |cut -d' ' -f1)" = "$(uname -r)"
test "$(sha256sum "$ko" |cut -d' ' -f1)" = 2269a2eaac865aa4d2de9cfda8bb5186a018753855c62e483d5ac60663da703d
test "$(sha256sum /lib/firmware/amdgpu/ip_discovery.bin |cut -d' ' -f1)" = 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5
modinfo -F parm "$ko" | grep -q "^prime_shader_sa:"
test "$(setpci -s 0000:00:18.0 104.L 110.L 114.L 118.L 11c.L | paste -sd:)" = 80000001:0000001f:00047000:00000000:00000000
mkdir /run/4700s-r122-once
rmmod amdgpu
test ! -e /sys/module/amdgpu
insmod "$ko" ipd_13fd_stop_after_early=0 discovery=2 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 ip_block_mask=239 dc=0 fw_load_type=0 prime_atom_trace=1 prime_atom_memory=1 prime_ring_trial=1 prime_scratch_first=1 prime_aux_ic=2 async_gfx_ring=1 prime_kiq_trial=1 prime_kiq_both=1 prime_kcq_trial=1 prime_shader_trial=1 prime_shader_se=3 prime_shader_sa=1 prime_tcc_window=1 prime_vm_mode=1 runpm=0 ppfeaturemask=0xfff73fff mmhub_13fd_sync_fb=1 vm_update_mode=3 prime_compute_bind=1
cat /sys/module/amdgpu/{initstate,refcnt,parameters/ipd_13fd_stop_after_early,parameters/discovery}
od -An -tx1 /sys/module/amdgpu/notes/.note.gnu.build-id
cat /sys/module/amdgpu/parameters/{prime_shader_sa,prime_shader_se,prime_shader_trial,prime_kcq_trial,prime_kiq_both,prime_kiq_trial,prime_rb_avail,prime_jt_check,prime_rb_rearm,prime_queue_trace,prime_rb_mode,async_gfx_ring,prime_fetch_detail,prime_ring_perf,prime_aux_ic,prime_scratch_first,prime_ring_trial,prime_atom_memory,prime_tcc_window,prime_vm_mode,runpm,ppfeaturemask}
if test ! -L "$p/driver"; then
    python3 -I "$PWD/round122-post.py"
fi
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test -e "$p/compute_test"
