# Research & Analysis Tools

Offline reverse-engineering scripts and small runtime probe utilities accumulated during the AMD 4700S bring-up.

## Layout

| Directory | Contents |
|---|---|
| `runtime-tests/` | Small host-side SMU/RPC runtime probes (`queue_table_stock_test.py`, `rpc_secure_preconfig.py`). |
| `analysis-scripts/` | Python, shell, and Ghidra Java scripts used to analyze UEFI modules, APCB/UMA placement, PSP/SMU mailboxes, ABL3, Xtensa firmware, and SPI dumps (plus `requirements-analysis.txt`). |

## Notes

- Many scripts in `analysis-scripts/` are historical offline analyzers from the investigation phase and expect extracted firmware images or Ghidra projects that are **not** redistributed in this repository.
- Scripts referencing local paths have been sanitized to `/home/user/...`.
- For the actual step-by-step live hardware bring-up workflow, use:
  1. [`bios/patch_c03_uma256.py`](../bios/patch_c03_uma256.py)
  2. [`smu-wake/run.sh`](../smu-wake/run.sh)
  3. [`driver/`](../driver/README.md)
