# Predictive Cloud Workload Migration System
## Master project report and codebase audit

> **Results withdrawn (December 2026).** This document describes the intended design. The dataset behind it pairs each event with CPU/memory readings from a different time, so no performance, lead-time or leakage-safety claim here holds. See [PUBLICATION_ASSESSMENT.md](PUBLICATION_ASSESSMENT.md).

## 1. EXECUTIVE SUMMARY
This document is the architectural map for the **Predictive Cloud Workload Migration System**. It is a machine-learning pipeline for critical cloud and cluster infrastructure: forecast SLA violations before server dropout, then migrate live workloads to a healthy node. The design combines a tabular snapshot model with 15-step sequence analysis, adaptive kinematic gating, and signal debouncing so alarms stay rare enough to act on.

---

## 2. EXHAUSTIVE FILE & CODEBASE INVENTORY

### A. Foundational Constraints & Dataset Matrices
*   **[arXiv:2308.02358](https://arxiv.org/abs/2308.02358)**: The foundational Google Borg 2019 tracing blueprint from which the mathematical surrogate equations scaling cloud failures into cluster infrastructure constraints were born. (PDF is not stored in this repository.)
*   **data/samples/google_borg_safe_sample.csv**: Small committed extract for parser and pipeline smoke tests (~3 MB).
*   **data/raw/dataset_raw.csv**: Unfiltered extraction dump for parser development (local only; gitignored).
*   **data/processed/dataset_clean.csv**: The massive (405,000+ operations) baseline. Heavily sanitized, correctly cast, and functionally structured to support rolling sequence generation (local only; gitignored).
*   **figures/**: Patent-style diagrams (`patent_fig1_confusion_matrix.png`, `patent_fig2_validation_metrics.png`, `patent_fig3_hysteresis_logic.png`).

### B. Legacy Development Scripts (Proof of Evolution)
*   **src/data_cleaner.py & src/data_pipeline.py**: Foundational ingestion codeframes built to address NaN structures prior to full-stack integration.
*   **src/model_training_xgb.py / src/model_training_lstm.py / src/model_training_ensemble.py**: Iterative, isolated proving-grounds utilized to test the structural boundaries of Decision Trees against 1D Vectors and LSTMs against Sequence Tensors independently.
*   **catboost_info/**: Categorical boosting directory logs (deprecated globally for Multi-Threading Hist-based XGBoost; gitignored runtime artifact).
*   **src/experimental_tuning.py & src/experiment_pipeline.py**: Crucial ablation testing suites. Used formally to measure the explicit mathematical impact of F2-optimization, Hysteresis toggling, Focal Loss functions, and Deep Burstiness feature tracking.
*   **src/paths.py**: Shared resolver for `data/raw`, `data/processed`, `data/samples`, and `figures/`.

### C. The Final Patent Core & Master Logic Systems
*   **docs/data_and_features_guide.md**: The dictionary explicitly outlining Proxy Variables, Physical Kinematics, "Cloud MACD" mechanics, Cluster Transport Protocol Features, and Cost-Aware Controllers.
*   **docs/pipeline_summary.md**: The Stage-by-Stage architectural flow outlining how data travels from ingestion down through Adaptive Kinematic Gating and Cost-Aware Decision constraints.
*   **src/optimized_pipeline_google.py**: The definitive, hyper-optimized production pipeline. Combines the feature pipeline, custom Focal Loss boundaries, Multi-Threading processing, Adaptive Kinematic Gating, and Hysteresis optimization on a held-out test fold.

---

## 3. LEAKAGE CONTROLS AND THEIR LIMITS
The code shifts the label forward, groups rolling features by `collection_id`, fits the scaler on training rows and tunes the threshold on validation rows. These steps do not make it leakage-free: usage readings can postdate the event, and the split is ordered by job ID rather than time.

---

## 4. STAGE-BY-STAGE OPERATIONAL PIPELINE (src/optimized_pipeline_google.py)

### STAGE 1: Temporal Engineering & Constraints Base
*   **Volatile Ingestion Compression:** Re-casts high-density variables downward into RAM-safe float16 and int8. 
*   **Physical Tracking Mapping:** Integrates infrastructural velocities, Dual-Span divergence logic (MACD), Latency acceleration, Cluster Transport Protocol features, and algorithmic Peak-to-Average (PAR) anomaly calculations alongside longitudinal user fault behavioral shifting.

### STAGE 2: Tabular Processing Matrix (XGBoost)
*   **Methodology:** Snapshots the entirety of Stage 1 arrays at a discrete point in time utilizing hyper-parallelized Multi-Core Histograms.
*   **Custom Objective Loss:** Instead of traditional BCELoss, implements Alpha-Gamma Focal Loss to penalize simple majority classification, mathematically diverting gradient training to hard, anomalous positive classes. 

### STAGE 3: Temporal Sequencing Core (PyTorch LSTM)
*   **Methodology:** Tracks the cascading trajectory of usage for 15 historical ticks using `CloudMachineryLSTM`.
*   **Optimization Defense:** Sidesteps massive initial 3-dimensional array mapping. A localized PyTorch structural DataLoader slices temporal arrays exactly on-the-fly, reducing operating RAM load immensely.

### STAGE 4: Adaptive Kinematic Gating & Cost-Aware Decision Controller
*   **Mechanic:** Dynamic Kinematic Gating modulates XGBoost vs LSTM weights based on instantaneous system volatility $\alpha_{\text{XGB}}(t)$.
*   **Cost-Aware Decision Controller:** Evaluates expected risk of inaction ($R_{\text{Inaction}}(t) = P_{\text{Ensemble}}(t) \cdot C_{\text{Crash}} \cdot \text{Proxy\_TaskPriority}(t)$) against physical handoff cost ($C_{\text{Handoff}}(t)$), triggering handoffs iff Hysteresis is active and $R_{\text{Inaction}}(t) > C_{\text{Handoff}}(t)$.

---

## 5. RESULTS

Withdrawn. See the notice at the top.
