set -eu
cd /home/user/4700s-astra-brief
sha256sum -c round129.sha256
python3 round129-prepare.py
for f in round129-{once,capture,submit,probe}.sh; do
 bash -n "$f"
 grep -q 'd2bf962b-68f1-4ea5-875a-81eefb4fee40' "$f"
done
ko=$(cat round129-build-dir.txt)/amd/amdgpu/amdgpu.ko
test "$(modinfo -F vermagic "$ko"|cut -d' ' -f1)" = "$(uname -r)"
modinfo -F parm "$ko"|grep '^prime_pair129:'
grep 'round129-' round129-capture.sh |head -6
sha256sum ROUND128.md round128-{run,target-*,stop}.log round129-{once.sh,submit.sh,probe.sh,capture.sh,pair.py,tests.txt,test.py,prepare.py,edit.py,build.log,build-dir.txt} round127-{check.py,post.py,tcp.py} round129.sha256 >round129-evidence.sha256
sync -f round129-evidence.sha256
sha256sum -c round129-evidence.sha256
test ! -L /sys/bus/pci/devices/0000:01:00.0/driver
