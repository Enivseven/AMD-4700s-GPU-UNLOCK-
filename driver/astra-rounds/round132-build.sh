set -eu; cd ~/4700s-astra-brief; b=$PWD; old=$(cat round131-build-dir.txt); d=$(cat round132-build-dir.txt); cd "$d/amd/amdgpu"
cp "$old/amd/amdgpu/gfx_v10_0.c" gfx_v10_0.c
python3 "$b/round132-edit.py"
diff -u --label a/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c --label b/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c "$old/amd/amdgpu/gfx_v10_0.c" gfx_v10_0.c >"$b/round132.patch" || test $? = 1
make -C "/lib/modules/$(uname -r)/build" M="$PWD" -j6 modules >"$b/round132-build.log" 2>&1 || { tail -14 "$b/round132-build.log"; exit 1; }
ko=$PWD/amdgpu.ko; sync -f "$ko"; readelf -n "$ko"|grep 'Build ID'; cd "$b"; sha256sum "$ko" round132.patch >round132.sha256; sha256sum -c round132.sha256
