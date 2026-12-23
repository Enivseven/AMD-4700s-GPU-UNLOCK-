set -eu
cd /home/user/4700s-astra-brief
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(head -1 round130-state.txt)"
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test -e "$p/compute_test"
test ! -e round130-stop.log
grep -q 'hardware fence pending' round130-target-66.log
cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
test -n "$cursor"
echo 0000:01:00.0 > /sys/bus/pci/drivers/amdgpu/unbind
sleep 1
journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >round130-stop.log
grep "bound122" round130-stop.log
cat "$p/enable"
