source "$(dirname "$0")/setup.sh"
sha256sum --quiet -c round391/inputs.sha256
for t in "$@"; do
 [[ "$t" =~ ^[01][0-9]$ ]]
 export LAB_WGP391=$t
 out=$PWD/round391/test$t
 mkdir "$out"
 python3 -I round134-cool.py
 cursor=$(journalctl -k -b -n1 --no-pager --show-cursor|sed -n 's/^-- cursor: //p')
 test -n "$cursor"
 bash round318/health.sh >"$out/before"
 echo "Starting $t"; sync "$out/before"; sleep 4; python3 -I round391/cool.py
 (cd round350; python3 -I ../round391/guard.py taskset -c 3 timeout -k 2 15 python3 -I ../round391/infer.py "$out" "$cursor" digits.safetensors digits.json) >"$out/result" 2>"$out/trace" || { cat "$out/trace";exit 1; }
 sleep 1
 journalctl -k -b --no-pager -o cat --after-cursor="$cursor" >"$out/window.log"
 python3 -I round318/window.py "$out" compute 1
 test "$(cat "$out/count")" = 1
 head -1 "$out/result" |cmp - round350/digits.result
 bash round318/health.sh >"$out/after"
 tail -1 "$out/result"
 echo "PASS $t" |tee "$out/pass"
 sync "$out/pass"
 sleep 2
done
