set -euo pipefail
cd "$(dirname "$0")/.."
exec 8>round301/active.lock
flock -n 8
source round318-env.sh
bash round318/health.sh
sha256sum --quiet -c round350/inputs.sha256
unset CYAN_SUBMIT_FD DRI_PRIME RADV_DEBUG RADV_CYAN_MIPS285 RADV_CYAN_INPUT277 RADV_CYAN_STORAGE288 RADV_CYAN_DMA270
export RADV_CYAN_KCQ256=true RADV_CYAN_NO_LATE254=true RADV_CYAN_LINEAR227=true RADV_CYAN_PREAMBLE235=true VK_DRIVER_FILES="$PWD/round391/4700s.json"
export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
ulimit -c 0
