# Documentation Index

## Recommended Starting Docs (Humans & AI)
- [`STEP_BY_STEP_GUIDE.md`](STEP_BY_STEP_GUIDE.md) — **Start here.** Gradual Stage 0–5 reproduction guide with checkpoints and expected outputs.
- [`ARCHITECTURE_AND_TIMELINE.md`](ARCHITECTURE_AND_TIMELINE.md) — Technical overview from stock 4700S to all 20 WGP locations verified in Round 133.
- [`../AGENTS.md`](../AGENTS.md) — AI-assistant briefing with ground-truth tables and hard safety rules.

## Deep-Dive Technical Reports
| File | Topic |
|---|---|
| `FINAL_REPORT.md` | Full offline + hardware investigation report (pre-Round-133 historical synthesis) |
| `RESEARCH_README.md` | Original research workspace README |
| `GPU_INITIALIZATION.md` | GPU init register sequences and comparisons |
| `GPU_STARTUP_PLAN.md` | Early startup roadmap |
| `COMPUTE_MINIMUM.md` | Minimum requirements for compute execution |
| `LINUX_DRIVER_ANALYSIS.md` | Linux `amdgpu` driver expectations vs 4700S |
| `SMU_PSP_ANALYSIS.md` | SMU/PSP firmware, mailboxes, and command handlers |
| `REGISTER_MAP.md` | Register offsets and bitfields |
| `FIRMWARE_COMPARISON.md` | 4700S vs 4800S vs BC-250 firmware differences |
| `PCB_COMPARISON.md` | 4700S PCB/VRM hardware comparison (`NCP302045` / `NCP81022`) |
| `PCD_CORRECTION.md` | PCD configuration corrections |
| `PERFORMANCE.md` / `PERFORMANCE_ANALYSIS.md` | Architecture & performance estimates |
| `EXPERIMENT_PLAN.md` / `HYPOTHESES.md` / `LIVE_EXPERIMENT_PLAYBOOK.md` | Historical experiment plans & playbooks |
| `SOURCES.md` / `ACQUISITION_CHECKLIST.md` | Source references and acquisition notes |
| `PROGRESS.md` | Full chronological log (~795 KB — grep selectively rather than loading whole) |

## Subdirectories
- [`smu-uefi-audit/`](smu-uefi-audit/) — Function-level UEFI/SMU module diffs and C03 audits.
- [`key-logs/`](key-logs/) — High-signal compact logs (`rlc-power.txt`, `abl/`, `pcd-uma-handoff.txt`, `pci-exposure-verified-delta.txt`, etc.).
