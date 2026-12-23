set -eu
cd ~/4700s-astra-brief
python3 round133-prepare.py
for f in round133-{capture,once,submit,probe}.sh; do bash -n "$f"; done
t=$(mktemp -d)
cp "$(cat round132-build-dir.txt)/amd/amdgpu/gfx_v10_0.c" "$t"
git -C "$t" apply -p6 "$PWD/round133.patch"
cmp "$t/gfx_v10_0.c" "$(cat round133-build-dir.txt)/amd/amdgpu/gfx_v10_0.c"
python3 round133-test.py >round133-tests.txt
sha256sum round133.sha256 round133-{build-dir.txt,build.log,tests.txt} round133-*.py round133-*.sh round131-input.py round127-post.py round132-stop.log >round133-evidence.sha256
sync -f round133-evidence.sha256
sha256sum -c round133-evidence.sha256|tail -4
sha256sum -c round133.sha256
