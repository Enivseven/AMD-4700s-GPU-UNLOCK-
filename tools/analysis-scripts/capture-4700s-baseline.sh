#!/usr/bin/env bash
# Read-only Linux baseline collector for a physical AMD 4700S. No register writes.
set -u
umask 077
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out=""
want_vulkan=0
want_amd_smi=0
for arg in "$@"; do
  case "$arg" in
    --vulkan) want_vulkan=1 ;;
    --amd-smi) want_amd_smi=1 ;;
    -* ) printf 'unknown option: %s\n' "$arg" >&2; exit 2 ;;
    * )
      if [ -n "$out" ]; then
        printf 'only one output directory may be supplied\n' >&2
        exit 2
      fi
      out="$arg"
      ;;
  esac
done
if [ -z "$out" ]; then out="$root/logs/4700s-baseline-$(date +%F-%H%M%S)"; fi
if [ -e "$out" ]; then
  printf 'refusing to overwrite existing output path: %s\n' "$out" >&2
  exit 2
fi
mkdir -p -- "$(dirname -- "$out")"
if ! mkdir -- "$out"; then
  printf 'could not create new output directory: %s\n' "$out" >&2
  exit 2
fi
run() {
  local file="$1"; shift
  {
    printf '$'; printf ' %q' "$@"; printf '\n'
    if command -v "$1" >/dev/null 2>&1; then "$@"; else printf 'unavailable: %s not installed\n' "$1"; fi
  } >"$out/$file" 2>&1 || true
}
{
  date --iso-8601=seconds
  uname -a
  awk -F ': ' '/^model name[[:space:]]*:/ {print "cpu_model=" $2; exit}' /proc/cpuinfo
  for field in /proc/sys/kernel/random/boot_id /sys/class/dmi/id/{board_name,bios_version,bios_date} /sys/module/amdgpu/parameters/discovery; do
    value=$(cat "$field" 2>/dev/null) || value=unavailable
    printf '%s=%s\n' "${field##*/}" "$value"
  done
  if [ -r /etc/os-release ]; then cat /etc/os-release; fi
  if command -v dmidecode >/dev/null 2>&1; then
    printf '\n== BIOS version/date only (no serial fields) ==\n'
    dmidecode -s bios-version 2>&1 || true
    dmidecode -s bios-release-date 2>&1 || true
  fi
} >"$out/system.txt" 2>&1
{
  printf '== PCI devices ==\n'
  if command -v lspci >/dev/null 2>&1; then lspci -Dnnk; else echo 'unavailable: lspci not installed'; fi
  printf '\n== PCI topology ==\n'
  if command -v lspci >/dev/null 2>&1; then lspci -Dtvnn; else echo 'unavailable: lspci not installed'; fi
  printf '\n== PCI resources, bridge/link and capabilities ==\n'
  if command -v lspci >/dev/null 2>&1; then lspci -Dvvnn; else echo 'unavailable: lspci not installed'; fi
} >"$out/pci.txt" 2>&1 || true
{
  printf 'BDF\tvendor\tdevice\tclass\tsubvendor\tsubdevice\trevision\tenable\tdriver\tresource\n'
  for d in /sys/bus/pci/devices/*; do
    [ -d "$d" ] || continue
    val() { [ -r "$d/$1" ] && tr '\n' ' ' <"$d/$1" || printf '?'; }
    driver='-'
    [ -L "$d/driver" ] && driver="$(basename "$(readlink -f "$d/driver")")"
    resource='-'
    [ -r "$d/resource" ] && resource="$(tr '\n' ';' <"$d/resource")"
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
      "$(basename "$d")" "$(val vendor)" "$(val device)" "$(val class)" \
      "$(val subsystem_vendor)" "$(val subsystem_device)" "$(val revision)" \
      "$(val enable)" "$driver" "$resource"
  done
} >"$out/pci-sysfs.tsv" 2>&1 || true
{
  printf 'BDF\tdie\tip_node\tinstance\thw_id\tmajor\tminor\trevision\tharvest\tnum_instance\tnum_base_addresses\tbase_addr\n'
  found=0
  for d in /sys/bus/pci/devices/*/ip_discovery/die/*/*/*; do
    [ -d "$d" ] || continue
    found=1
    device_dir="${d%%/ip_discovery/*}"
    bdf="$(basename "$device_dir")"
    die="$(basename "$(dirname "$(dirname "$d")")")"
    ip_node="$(basename "$(dirname "$d")")"
    instance="$(basename "$d")"
    val() { [ -r "$d/$1" ] && tr '\n\t' '  ' <"$d/$1" || printf '?'; }
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
      "$bdf" "$die" "$ip_node" "$instance" "$(val hw_id)" "$(val major)" \
      "$(val minor)" "$(val revision)" "$(val harvest)" "$(val num_instance)" \
      "$(val num_base_addresses)" "$(val base_addr)"
  done
  [ "$found" -eq 1 ] || echo '# no readable AMDGPU ip_discovery sysfs records found'
} >"$out/ip-discovery-sysfs.tsv" 2>&1 || true
{
  for d in /sys/class/drm/card[0-9]* /sys/class/drm/renderD*; do
    [ -e "$d" ] || continue
    dev="$(readlink -f "$d/device" 2>/dev/null || true)"
    drv='-'
    [ -L "$d/device/driver" ] && drv="$(basename "$(readlink -f "$d/device/driver")")"
    printf '%s\tdevice=%s\tdriver=%s\tvendor=%s\tdevice_id=%s\n' \
      "$(basename "$d")" "${dev##*/}" "$drv" \
      "$(cat "$d/device/vendor" 2>/dev/null || echo -)" \
      "$(cat "$d/device/device" 2>/dev/null || echo -)"
  done
} >"$out/drm-sysfs.tsv" 2>&1 || true
if command -v journalctl >/dev/null 2>&1; then
  journalctl -k -b --no-pager 2>/dev/null \
    | rg -i 'amdgpu|radeon|drm|gfx|smu|psp|vcn|sdma|pci.*(BAR|resource|bridge|link)|failed to assign|not enough.*bus|firmware' \
    | sed -E 's/root=UUID=[^ ]+/root=UUID=<redacted>/g' >"$out/kernel-gpu-pci.txt" || true
else
  echo 'unavailable: journalctl not installed' >"$out/kernel-gpu-pci.txt"
fi
acpi_out="$out/acpi-tables"
mkdir -p "$acpi_out"
if [ -r /sys/firmware/acpi/tables ]; then
  copied=0
  for f in /sys/firmware/acpi/tables/*; do
    [ -f "$f" ] || continue
    cp -- "$f" "$acpi_out/$(basename "$f")" 2>/dev/null && copied=1 || true
  done
  if [ "$copied" -eq 1 ]; then
    (cd "$out" && sha256sum acpi-tables/* >acpi-table-sha256.txt)
  else
    echo 'unavailable: ACPI tables not readable' >"$out/acpi-table-sha256.txt"
  fi
else
  echo 'unavailable: /sys/firmware/acpi/tables not readable' >"$out/acpi-table-sha256.txt"
fi
run amdgpu-module.txt modinfo amdgpu
if [ "$want_amd_smi" -eq 1 ]; then
  run amd-smi-list.txt amd-smi list
else
  echo "not run: pass --amd-smi explicitly after reviewing the passive baseline" >"$out/amd-smi-list.txt"
fi
if [ "$want_vulkan" -eq 1 ]; then
  run vulkan-summary.txt vulkaninfo --summary
else
  echo "not run: pass --vulkan after endpoint/driver baseline review" >"$out/vulkan-summary.txt"
fi
{
  printf '== Vulkan ICD metadata ==\n'
  for f in /usr/share/vulkan/icd.d/*.json /etc/vulkan/icd.d/*.json; do
    [ -r "$f" ] || continue
    echo "== $f =="
    cat "$f"
  done
  printf '\n== GPU firmware debugfs, if already mounted/readable ==\n'
  found=0
  for f in /sys/kernel/debug/dri/*/amdgpu_firmware_info; do
    [ -r "$f" ] || continue
    found=1; echo "== $f =="; cat "$f" 2>&1 || true
  done
  [ "$found" -eq 1 ] || echo 'unavailable: no readable amdgpu_firmware_info file'
} >"$out/driver-firmware.txt" 2>&1 || true

script_path="$(readlink -f -- "${BASH_SOURCE[0]}" 2>/dev/null || printf '%s' "${BASH_SOURCE[0]}")"
{
  printf 'collector_path=%s\n' "$script_path"
  if command -v sha256sum >/dev/null 2>&1 && [ -r "$script_path" ]; then
    sha256sum -- "$script_path"
  else
    echo 'collector_sha256=unavailable'
  fi
} >"$out/collector-version.txt"
(
  cd -- "$out" || exit 1
  find . -type f ! -name 'capture-SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum
) >"$out/capture-SHA256SUMS" 2>&1 || echo 'manifest generation failed; inspect capture-SHA256SUMS' >"$out/capture-SHA256SUMS"
printf 'Read-only baseline saved to %s. Check system.txt and pci-sysfs.tsv for board identity.\n' "$out"
