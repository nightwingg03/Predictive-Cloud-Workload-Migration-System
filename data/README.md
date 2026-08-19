# Data

Large Borg extracts exceed GitHub’s 100 MB file limit and are **not** committed. Only a small sample is in git.

This folder supports the **Predictive Cloud Workload Migration System**.

## Committed

| File | Location | Approx. size |
| --- | --- | --- |
| `google_borg_safe_sample.csv` | `data/samples/` | ~3 MB |

Use this file to smoke-test parsers and `src/optimized_pipeline_google.py`. It is **not** the evaluation set behind the reported 40,590-row test fold.

## Local only (gitignored)

| File | Place at | Approx. size | Role |
| --- | --- | --- | --- |
| `dataset_raw.csv` | `data/raw/dataset_raw.csv` | ~328 MB | Unfiltered dump for `src/data_cleaner.py` |
| `dataset_clean.csv` | `data/processed/dataset_clean.csv` | ~174 MB | Sanitized Borg-style table used by the production pipeline and ablation scripts |
| `machine_usage_days_1_to_8_grouped_300_seconds.csv` | `data/raw/` | (optional) | Input to the legacy `src/data_pipeline.py` Alibaba-style path |

Generated files also stay local:

- `data/processed/cloud_machinery_processed_data.csv` — written by `src/data_pipeline.py`
- `data/processed/lstm_test_probs.npy` — written by `src/model_training_lstm.py`

## How to build `dataset_clean.csv`

1. Copy your raw extract to `data/raw/dataset_raw.csv`.
2. From the repo root:

```bash
python src/data_cleaner.py
```

The cleaner writes `data/processed/dataset_clean.csv`.

## Source traces

This project uses **2019 Google Borg cluster traces** as a surrogate for overloaded, latency-sensitive cloud machinery (methodology: [arXiv:2308.02358](https://arxiv.org/abs/2308.02358)). Full traces are not redistributed here; obtain them from the original Borg / Google cluster-data releases and map columns as described in [docs/data_and_features_guide.md](../docs/data_and_features_guide.md).
