set -eu
cd /home/user/4700s-astra-brief
sha256sum -c round127.sha256
python3 round127-prepare.py
for f in round127-{once,capture,submit}.sh; do
 bash -n "$f"
 grep -q '03da6989-eaab-43d1-983c-b39e6f983f02' "$f"
done
grep -q 'round127-tcp.py' round127-submit.sh
ko=$(cat round127-build-dir.txt)/amd/amdgpu/amdgpu.ko
test "$(modinfo -F vermagic "$ko"|cut -d' ' -f1)" = "$(uname -r)"
grep -aFq 'tcp127 target=' "$ko"
sha256sum ROUND126.md round126-{run,target-*,stop}.log round127-{once.sh,submit.sh,post.py,capture.sh,check.py,tcp.py,tests.txt,test.py,test-tcp.py,prepare.py,edit.py,build.log,build-dir.txt} round127.sha256 >round127-evidence.sha256
sync -f round127-evidence.sha256
sha256sum -c round127-evidence.sha256
test ! -L /sys/bus/pci/devices/0000:01:00.0/driver
