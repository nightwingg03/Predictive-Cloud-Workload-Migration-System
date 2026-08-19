# Predictive Cloud Workload Migration System

A machine-learning early-warning system that forecasts SLA risk on cloud nodes and triggers **workload migration before a crash**, instead of reacting after a load balancer threshold is already breached.

The system scores each machine from a current telemetry snapshot (XGBoost) and a 15-step usage history (LSTM), then decides whether a handoff is worth the cost. Transient spikes are filtered with hysteresis so operators are not flooded with false alarms.

## Why it exists

In production clusters, a node eviction or hardware collapse can drop live containers and violate SLAs. Reactive autoscaling and load balancing act too late. This project treats CPU, memory, and related Borg-style telemetry as kinematics (velocity, acceleration, MACD-style divergence, burstiness) so orchestration can move work to a healthy node with a short lead time.

## Results (chronological held-out test fold)

Reported on 40,590 out-of-sample events using a 2019 Google Borg surrogate (see [docs/PROJECT_MASTER_REPORT.md](docs/PROJECT_MASTER_REPORT.md)):

| Metric | Value |
| --- | --- |
| AUC-ROC | 0.9100 |
| PR-AUC | 0.7828 |
| False alert rate | 11.55% |
| Cost-matrix suppression | 37.45% of low-utility alerts |
| Threat capture | > 93% of impending hardware/SLA crashes, up to 15 ticks ahead |

`src/print_metrics.py` still prints an older fold snapshot (AUC-ROC 0.8968, PR-AUC 0.7605). Use the table above for the numbers in the write-up.

![Confusion matrix on the test fold](figures/patent_fig1_confusion_matrix.png)

![Validation metrics](figures/patent_fig2_validation_metrics.png)

![Hysteresis / signal debouncing](figures/patent_fig3_hysteresis_logic.png)

## How it works

1. **Leakage-safe prep** — lags and derivatives stay inside each `collection_id`; chronological 80/10/10 split; scalers fit on train only.
2. **Snapshot model** — XGBoost with a focal-loss objective on the current state.
3. **Sequence model** — LSTM over 15-step windows that cannot cross machines.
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
├── docs/                 # architecture, features, full audit
└── figures/              # evaluation diagrams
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
python src/print_metrics.py
python src/generate_diagrams.py
python src/optimized_pipeline_google.py
```

The production pipeline loads `data/processed/dataset_clean.csv` when present; otherwise it falls back to `data/samples/google_borg_safe_sample.csv` and warns that sample runs are not the 40,590-row test fold.
