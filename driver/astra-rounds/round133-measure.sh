set -eu
cd ~/4700s-astra-brief
python3 -I round133-monitor.py 600 >round133-thermal-path.txt &
monitor=$!
trap 'kill "$monitor" 2>/dev/null || true' EXIT
"$@"
