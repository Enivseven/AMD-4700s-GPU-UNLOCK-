#!/bin/bash
set -eu
cd "$(dirname "$(readlink -f "$0")")/.."
mode=${1:-play}
case "$mode" in
 gpu) ;;
 play) test -n "${DISPLAY:-}" || { echo "Use a desktop terminal"; exit 1; }
 export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}";;
 *) exit 2;;
esac
exec 8>round301/active.lock
flock -n 8 || { echo "Close the other GPU game first";exit 3; }
source round318-env.sh
bash round318/health.sh
base=$PWD
trap 'cd "$base" && bash round318/health.sh || exit 1' EXIT
sha256sum --quiet -c round384/inputs.sha256
out=$(mktemp -d "$PWD/round384/run.XXXXXXXX")
echo "$out"
profile=$out
if [ "$mode" = play ];then profile=$PWD/round384/player;fi
mkdir -p "$profile"/{data,config,cache}
cp -a --reflink=auto round384/engine/release/{quake2,ref_vk.so,baseq2} "$out/"
for f in round366/startup/{grab,Xvfb,xvfb-run} round382/engine/usr/lib/libSDL2-2.0.so.0 round385/4700s.json;do ln -s "$PWD/$f" "$out/"; done
cd "$out"
export HOME=$profile XDG_CONFIG_HOME=$profile/config XDG_DATA_HOME=$profile/data XDG_CACHE_HOME=$profile/cache PATH="$out:$PATH" LD_LIBRARY_PATH="$out"
source ../env.sh
journalctl -k -b -n1 --no-pager --show-cursor|sed -n 's/^-- cursor: //p' >cursor
test -s cursor
sync
python3 -I ../../round297/cool.py
cmd=(python3 -I -u ../client.py "$mode")
if [ "$mode" = gpu ];then cmd=(timeout -k 3 95 xvfb-run -a -e xlog -s "-screen 0 320x240x24 -nolisten tcp" "${cmd[@]}");fi
rc=0
python3 -I ../../round297/guard.py taskset -c 3 "${cmd[@]}" >log 2>&1 || rc=$?
journalctl -k -b --no-pager -o cat --after-cursor="$(cat cursor)" >window.log
sync
tail -15 log|cut -c1-160
exit "$rc"
