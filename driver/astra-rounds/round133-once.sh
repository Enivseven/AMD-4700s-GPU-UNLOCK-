#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != 62f357cd-2fcc-44bd-8ab8-c29ec29f471b
test "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
test "$(cat /proc/sys/kernel/random/boot_id)" != 03da6989-eaab-43d1-983c-b39e6f983f02
test "$(cat /proc/sys/kernel/random/boot_id)" != 9645402f-ae88-4362-9839-4d586dcb2c6e
test "$(cat /proc/sys/kernel/random/boot_id)" != e306bb49-f7ab-464b-a71f-7e5c966120dc
ko=$1
p=/sys/bus/pci/devices/0000:01:00.0
boot=$(cat /proc/sys/kernel/random/boot_id)
test "$boot" != 52acdc16-9e2a-46ec-bc08-49c491f1e822
test "$boot" != c974b45f-abf2-4ee6-bd62-43a827a3f70a
test "$(cat "$p/enable")" = 0
journalctl -k -b -o cat --no-pager -g '4700S prime: gfxhub FB verified base=0x460 top=0x46f offset=0x460' | grep -q 'gfxhub FB verified' 
modinfo -F parm "$ko" |grep -q '^prime_wide_mqd:'

test "$boot" = "$(head -1 round133-state.txt)"
test "$boot" = "$(head -1 round132-state.txt)"
grep -q 'bound122 unmap=0 issued=1 check=0 stop=0' round132-stop.log
grep -q 'kiq89 stop active=0x0' round132-stop.log
grep -q 'vm119 released' round132-stop.log
test "$(journalctl -k -b -o cat --no-pager -g 'bound122 unmap=|bound122 compute-only ready|kernel BUG|Oops:|stop unconfirmed|hardware fence pending' |tail -1 |grep -c 'bound122 unmap=0 issued=1 check=0 stop=0')" = 1
test "$(cat "$p/vendor" "$p/device" |paste -sd:)" = 0x1002:0x13fd
test ! -L "$p/driver"
test "$(cat /sys/module/amdgpu/initstate)" = live
test "$(cat /sys/module/amdgpu/refcnt)" = 0
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = 564412aa0232ac4e7167e856ceaa72377b5d6b70
test -z "$(find /sys/bus/pci/drivers/amdgpu/ -maxdepth 1 -name '????:??:??.?' -print -quit)"
case "$(cat "$p/power_state")" in
 D0) ;;
 unknown) test "$(setpci -s 0000:01:00.0 CAP_PM+4.W COMMAND.W VENDOR_ID.W DEVICE_ID.W |paste -sd:)" = 0000:0003:1002:13fd ;;
 *) exit 1 ;;
esac
test "$(cat "$p/power/runtime_status")" = active
test "$(basename "$(readlink -f /sys/bus/pci/devices/0000:03:00.0/driver)")" = nouveau
test "$(modinfo -F vermagic "$ko" |cut -d' ' -f1)" = "$(uname -r)"
test "$(sha256sum "$ko" |cut -d' ' -f1)" = 0b38a8f2b4b5fd86a15c2b267fdb8c392878cbc7b57f9a89a85f01a46aa1ce50
test "$(sha256sum /lib/firmware/amdgpu/ip_discovery.bin |cut -d' ' -f1)" = 1b5b798a93abac86f0f25ef188627ee9a86fcfc27d68af0a444bc8cfdc896bc5
modinfo -F parm "$ko" | grep -q "^prime_shader_sa:"
test "$(setpci -s 0000:00:18.0 104.L 110.L 114.L 118.L 11c.L | paste -sd:)" = 80000001:0000001f:00047000:00000000:00000000
python3 -I round133-cool.py
mkdir /run/4700s-r133-once
rmmod amdgpu
test ! -e /sys/module/amdgpu
insmod "$ko" ipd_13fd_stop_after_early=0 discovery=2 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 ip_block_mask=239 dc=0 fw_load_type=0 prime_atom_trace=1 prime_atom_memory=1 prime_ring_trial=1 prime_scratch_first=1 prime_aux_ic=2 async_gfx_ring=1 prime_kiq_trial=1 prime_kiq_both=1 prime_kcq_trial=1 prime_shader_trial=1 prime_shader_se=3 prime_shader_sa=1 prime_tcc_window=1 prime_vm_mode=1 runpm=0 ppfeaturemask=0xfff73fff mmhub_13fd_sync_fb=1 vm_update_mode=3 prime_compute_bind=1 prime_wide_mqd=1 prime_pair129=1
cat /sys/module/amdgpu/{initstate,refcnt,parameters/ipd_13fd_stop_after_early,parameters/discovery}
od -An -tx1 /sys/module/amdgpu/notes/.note.gnu.build-id
cat /sys/module/amdgpu/parameters/{prime_shader_sa,prime_shader_se,prime_shader_trial,prime_kcq_trial,prime_kiq_both,prime_kiq_trial,prime_rb_avail,prime_jt_check,prime_rb_rearm,prime_queue_trace,prime_rb_mode,async_gfx_ring,prime_fetch_detail,prime_ring_perf,prime_aux_ic,prime_scratch_first,prime_ring_trial,prime_atom_memory,prime_tcc_window,prime_vm_mode,runpm,ppfeaturemask}
if test ! -L "$p/driver"; then
    python3 -I "$PWD/round127-post.py"
fi
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test -e "$p/compute_test"
