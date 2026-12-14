# Predictive Cloud Workload Migration System

A research prototype that aims to forecast failures in a cloud cluster early enough to **move workloads before they are lost**.

> **Status (December 2026): earlier results are withdrawn.** The dataset used here cannot support failure prediction. Do not rely on any performance figure previously published in this repository.

## Results

None at present. The earlier table (AUC-ROC 0.91, PR-AUC 0.78, "> 93%" of failures caught "up to 15 ticks ahead") and the figures are withdrawn:

- **Features are not aligned with events.** For 56% of timed `FAIL` rows, the CPU/memory readings were taken *after* the failure. Only 1.0% have readings from the hour before it.
- **A predictor with no model did better.** The share of failures among a job's last 3 events scored PR-AUC 0.88 on the same test rows.
- **The split was not chronological.** Rows were re-sorted by job ID before splitting.
- **`FAIL` is a software fault** (for example a segfault or exceeding the memory limit), not a machine crash, so moving the task is not expected to prevent it.
- The "> 93%" figure did not reproduce (74% on rerun), and the figures were drawn from typed-in numbers.

Reproduce the data checks with `python src/audit_data.py`. Details and the plan for fixing this: [docs/PUBLICATION_ASSESSMENT.md](docs/PUBLICATION_ASSESSMENT.md).

## Why it exists

In production clusters, a node eviction or hardware collapse can drop live containers and violate SLAs. Reactive autoscaling and load balancing act too late. This project explores whether CPU, memory and related Borg-style telemetry can give enough warning to act first. That has not yet been shown.

## Design of the current prototype

This describes what the code does, not what it has been shown to achieve. No migration is executed or simulated.

1. **Prep** — lags and derivatives stay inside each `collection_id` (a job, not a machine); 80/10/10 split ordered by job ID; scalers fit on train only.
2. **Snapshot model** — XGBoost with a focal-loss objective on the current state.
3. **Sequence model** — LSTM over 15-row windows that cannot cross jobs (they do span machines).
4. **Migration controller** — mix the two scores by volatility, apply an F2 threshold tuned on validation, require two consecutive ticks (hysteresis), then compare inaction risk vs handoff cost.

Details: [docs/pipeline_summary.md](docs/pipeline_summary.md) · [docs/data_and_features_guide.md](docs/data_and_features_guide.md) · [docs/PROJECT_MASTER_REPORT.md](docs/PROJECT_MASTER_REPORT.md)

Borg trace methodology: [arXiv:2308.02358](https://arxiv.org/abs/2308.02358).

## Repository layout

```
.
├── src/                  # pipeline, experiments, and figure generation
├── data/
│   ├── samples/          # committed: google_borg_safe_sample.csv (~3 MB)
│   ├── raw/              # local only: dataset_raw.csv
│   └── processed/        # local only: dataset_clean.csv
├── docs/                 # design notes and assessment
├── tests/                # parser tests
└── figures/              # withdrawn diagrams
```

## Setup

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Place large CSVs as described in [data/README.md](data/README.md). Run scripts from the repository root:

```bash
python src/audit_data.py
python -m pytest tests
python src/optimized_pipeline_google.py
```

The pipeline and audit need `data/processed/dataset_clean.csv`; the audit also needs `data/raw/dataset_raw.csv`. The committed sample lacks the columns the pipeline uses, so it cannot run on it.
