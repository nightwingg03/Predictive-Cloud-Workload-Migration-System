# Project summary and publication / patent assessment

Date: 2026-12-12. Based on reading all source and docs, re-running `src/optimized_pipeline_google.py` unmodified, and a separate audit against simple baselines. The patent sections are research, not legal advice.

## Correction (2026-12-14)

A later check found a more basic problem than any listed below. **The usage readings on each row mostly belong to a different time than the event.** Run `python src/audit_data.py` to reproduce.

| Measure (timed rows, i.e. `time` not 0 or MAXINT) | Value |
| --- | --- |
| Usage window starts after the event: all rows / `FAIL` rows | 42.1% / 55.8% |
| `FAIL` rows with a window ending within 1 hour before the failure | 1.0% |
| Median gap between `FAIL` event and its window | 63.5 h |
| `FAIL` rows timed outside the trace window | 37,082 of 92,678 |
| Task instances with a single row | 82.4% |

Consequences:
- No model trained on this file can be shown to predict failures from CPU or memory. The data must be rebuilt from the official trace.
- `FAIL` is defined by Google as a user program failure (for example a segfault or exceeding requested memory), so migration is not expected to prevent it.
- The "honest" rerun figures in section 4 (PR-AUC 0.383 and 0.409) use the same misaligned readings. **Withdrawn.**
- "Group by `(collection_id, instance_index)`" in section 5 will not work on this file.

## Verdict

| Question | Answer |
| --- | --- |
| Journal, as it stands | **No.** The main claims do not survive checking, and a simple baseline beats the model. |
| Journal or conference after rework | **Realistic.** Needs a redesigned evaluation. |
| Patent | **Not recommended.** A granted Microsoft patent covers almost the same architecture, and the work has been public since June 2026. |

## 1. What the project does

Goal: predict failures in a cloud cluster early enough to move workloads first.

1. **Clean** (`data_cleaner.py`): unpack CPU/memory values from the raw Borg CSV.
2. **Features** (29): CPU/memory level, moving averages, MACD, velocity, acceleration, peak-to-average ratio, past failure rate, and "cluster transport" proxies.
3. **Label**: 1 if any of the next 3 rows in the same `collection_id` has `failed = 1`.
4. **Models**: XGBoost on the current row; a 32-unit LSTM on the last 15 rows.
5. **Gating**: a hand-set volatility formula weights the two scores (XGBoost 0.2 to 0.8).
6. **Decision**: F2-tuned threshold, two consecutive alerts (hysteresis), then risk vs. handoff cost.

It is an offline classifier. No migration is executed or simulated.

## 2. Data

| File | Content |
| --- | --- |
| `dataset_raw.csv` (328 MB) | 2019 Google Borg trace extract, 405,894 events |
| `dataset_clean.csv` (174 MB) | Same rows, 33 columns, 22.8% `failed` |
| `google_borg_safe_sample.csv` (3 MB) | 81,179 rows, 6 columns. It lacks the usage columns the main pipeline needs, so the documented fallback cannot work. |

The clean file covers 4,057 collections, 96,174 machines, 898 users and 8 clusters. `failed = 1` exactly when the event is `FAIL`: a **task** failing, not a node crash or an SLA breach.

The older scripts (`data_pipeline.py`, `model_training_*.py`) expect a different, Alibaba-style file that is not present. They use randomly generated priorities and partly random labels, so their results are not usable as evidence.

## 3. Results: documented vs. reproduced

| Metric | README | `print_metrics.py` / figures | Re-run today |
| --- | --- | --- | --- |
| AUC-ROC | 0.9100 | 0.8968 | 0.9075 |
| PR-AUC | 0.7828 | 0.7605 | 0.7690 |
| False alert rate | 11.55% | 21.54% | 12.83% |
| Failures caught (recall) | > 93% | 91.4% | **74.2%** |
| Alerts suppressed by cost rule | 37.45% | n/a | 29.51% |

- AUC and PR-AUC roughly reproduce. The LSTM is unseeded, so small differences are expected.
- **The > 93% capture claim does not reproduce.** The final decision misses 25.8% of failures.
- The figures are drawn from typed-in numbers, not model output. Their F2 of 0.8710 also contradicts their own confusion matrix, which gives 0.819.
- "Up to 15 ticks ahead" is wrong: the label looks 3 rows ahead; 15 is the LSTM's look-back.

## 4. Problems a reviewer would find

1. **A simple baseline beats the system.** On the pipeline's own test rows:

   | Predictor | AUC | PR-AUC |
   | --- | --- | --- |
   | Full system | 0.908 | 0.769 |
   | Past failure rate of the job name (one existing feature, no model) | **0.962** | **0.859** |
   | Share of the last 3 events that failed (no model) | 0.935 | **0.879** |

   Failures come in bursts within a job: 72% of positive test rows (66% of all positive rows) are already on a failing row. Much of the task is noticing ongoing failure, not forecasting it.

2. **The sequences are not machine histories.** `collection_id` is a job, spread over 96 machines on average. Only 1.9% of consecutive rows are the same machine. "Velocity", "acceleration" and the LSTM window therefore compare different tasks on different machines.

3. **The split is not chronological.** Data is re-sorted by `collection_id` before `shuffle=False`, so the split is by job ID. 46.9% of training rows are later than the median test row.

4. **The cleaner corrupts data.** The regex drops exponents, so `9.5367e-07` becomes `9.5367`. This affects 15.6% of average-memory and 4.5% of average-CPU values. Fix: `[0-9.]+(?:[eE][-+]?[0-9]+)?`.

5. **Network features are not measured.** Packet loss, jitter, frame drop and handoff delay are formulas over CPU and memory columns. The trace has no such measurements.

6. **"Focal loss" for XGBoost is not focal loss.** The gradient lacks the correct derivative terms and weights positives like negatives.

7. **Missing evidence.** Crash cost (100) and base cost (15) are arbitrary. Gating is normalised over the whole test set, which a live system could not do. There is no gating ablation, no repeated seeds, no published-method comparison and no migration simulation.

An earlier rerun with a time split and per-instance sequences is withdrawn (see the correction above).

## 5. Journal prospects

The area is crowded:
- A Bi-LSTM for task/job failure on Google traces was published in 2019 ([paper](https://www.cs.virginia.edu/~hs6ms/publishedPaper/Conference/2020/Bigdata19_2019-CameraReady.pdf)).
- A 2022 study compares XGBoost, forests and LSTMs ([J. Cloud Computing](https://link.springer.com/doi/10.1186/s13677-022-00327-0)).
- A 2026 paper uses hybrid ML on the full 2019 trace, all eight cells ([Computing](https://link.springer.com/article/10.1007/s00607-026-01718-w)). Read this one first; only its abstract was seen here.
- Microsoft's Narya predicts failures and chooses mitigations in production, reporting 26% fewer VM interruptions ([Azure](https://azure.microsoft.com/en-us/blog/advancing-failure-prediction-and-mitigation-introducing-narya/)).

"XGBoost + LSTM on Borg" is therefore not a contribution by itself. Two angles are stronger:

- **A. Evaluation pitfalls (recommended).** Show how job-level grouping, pseudo-chronological splits and missing persistence baselines inflate failure-prediction results. The evidence above is a start; it needs testing on published methods and a fuller novelty search.
- **B. Cost-aware migration.** Keep the controller, but prove it in a simulator (e.g. CloudSim) with measured migration costs, against reactive and always-migrate policies.

### Work needed
1. Rebuild the data from the official trace with time-aligned features, then split by time. (The parser is fixed in code; `dataset_clean.csv` has not been regenerated.)
2. Predict the *first* failure only, excluding rows already failing.
3. Report persistence, metadata-only, logistic regression, XGBoost, LSTM and one published method.
4. Ablate gating, hysteresis and the cost rule; use at least 5 seeds with confidence intervals.
5. Validate on a second trace (Alibaba, or Borg 2011).
6. Remove or clearly label the synthetic network features; generate figures from real output.

### Where to submit
Start with a conference such as IEEE CLOUD, CCGrid or FiCloud (apparent venue of the Borg paper this project cites). Then extend to *Cluster Computing* or *Journal of Cloud Computing*. The latter charges a fee: sources disagree, and [DOAJ](https://www.doaj.org/toc/2192-113X) lists up to EUR 1,490. *FGCS* and *IEEE TCC* are stretch targets. Check current fees and scope on the publishers' sites.

## 6. Patent prospects

### Prior art: the main obstacle
[US 12,216,552 B2](https://patents.google.com/patent/US12216552B2/en) (Microsoft, priority 2018, granted February 2025, active):

| This project | Microsoft patent |
| --- | --- |
| XGBoost snapshot model + LSTM | Spatial model (random forest) + temporal model (LSTM) |
| Gated combination of two scores | Ranking model over both outputs |
| F2 threshold, cost rule | Threshold minimising false-positive/false-negative cost ratio |
| Migrate to a healthy node | Migrate VMs from faulty to healthy nodes |

[US 11,567,795 B2](https://patents.google.com/patent/US11567795B2/en) (also Microsoft) scores migration impact and describes forgoing a migration on that basis. What remains is the volatility-based gating formula and the two-tick debounce. Both look like routine techniques, and no benefit has been shown for either.

Claim 1 of each patent was read through a summary, not verbatim. A commercial product using this design should get a freedom-to-operate check.

### Your own publication
The first repository has been public on GitHub since **2026-06-13** and the second since 2026-08-19.

| Region | Effect |
| --- | --- |
| India | No general grace period. [Section 31](https://www.intepat.com/blog/grace-period-under-section-31-of-the-patents-act-in-india) covers narrow cases such as notified exhibitions and learned-society papers; GitHub most likely does not qualify. |
| Europe | [Article 55](https://www.epo.org/law-practice/legal-texts/html/epc/2020/e/ar55.html) covers only abuse and official exhibitions. What was disclosed is lost. |
| US | [One-year grace period](https://www.uspto.gov/web/offices/pac/mpep/s2153.html) for an inventor's own disclosure. Safe deadline: before **2027-06-13**. |

### Eligibility
- India's [2025 CRI guidelines](https://www.aippi.org/news/decoding-cri-guidelines-2025/) require a demonstrated technical effect to escape the Section 3(k) algorithm exclusion. With no migration performed, there is none to show.
- In the US, [Recentive v. Fox (2025)](https://www.gtlaw.com/en/insights/2025/4/federal-circuit-machine-learning-patents-ineligible-in-recentive-analytics-inc-v-fox-corp) held that applying generic ML to a new environment is not eligible.

### If you still want a patent
It would need something **new and not yet public**, such as a working migration mechanism with measured downtime reduction. Keep it out of the public repository and speak to a patent attorney before disclosing it.

## 7. Where the data came from

`dataset_raw.csv` (328,310,714 bytes) is the same size as `borg_traces_data.csv` in the Kaggle upload [Google 2019 Cluster sample](https://www.kaggle.com/datasets/derrickmwiti/google-2019-cluster-sample) (Derrick Mwiti, 2022, **CC BY-NC-SA 4.0**). Contents were not compared. The upload's description does not say how usage was joined to events. The committed sample's rows all match this file, so the public repository is redistributing data under a non-commercial, share-alike licence.

At least one other public project reads a file of this name ([AQUA-SLA](https://github.com/mishaurooj/AQUA-SLA), [preparation script](https://github.com/mishaurooj/AQUA-SLA/blob/main/Code/03_prepare_dataset.py)). Its results and any time-alignment handling were not checked in full, and no peer-reviewed use has been established.

## 8. Source check (2026-12-14)

"Text checked" means the relevant passage was searched and read in a free copy, not that the whole paper was read.

| Source | Checked | What it supports, and its limit |
| --- | --- | --- |
| [Google trace format v3](https://drive.google.com/file/d/10r6cnJ5cJ89fPWCgj7j4LtLBqYN9RiI9/view) | Text | Timestamps, 5-minute usage windows, event definitions |
| [Borg, Verma et al. 2015](https://research.google.com/pubs/archive/43438.pdf) | Text | Preempted tasks are re-queued, not migrated. Says nothing about migration elsewhere |
| [Kapoor & Narayanan 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856/) | Text | Temporal leakage is a listed leakage type |
| [Lyu et al. 2021](https://doi.org/10.1145/3447876) | **Abstract only** (publisher refused access) | Time-based splits reduce leakage on AIOps tasks. No numbers checked |
| [Saito & Rehmsmeier 2015](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) | Abstract | PR plots are more informative on imbalanced data |
| [van den Goorbergh et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395/) | Text | Imbalance correction miscalibrated logistic regression. Not shown for XGBoost |
| [Kim et al. 2022](https://arxiv.org/abs/2109.05257) | Text | A random score can look state of the art under a flawed protocol. About anomaly detection, so only an analogy |
| [Bouthillier et al. 2021](https://arxiv.org/abs/2103.03098) | Text | Randomise sources of variation and report intervals. The "5 seeds" and block bootstrap are our choices |
| [Grinsztajn et al. 2022](https://arxiv.org/abs/2207.08815) | Text | Trees beat deep models on medium-sized tabular data. Not sequence data |
| [Wang et al. 2020](https://arxiv.org/abs/1908.01672) | Title and abstract | Derivatives are needed for focal loss in XGBoost. The error in this project's gradient is shown numerically by the audit script |
| [Elkan 2001](https://www.ijcai.org/proceedings/2001/133) | Text | Threshold follows from costs, given good probabilities |
| [Aupy et al.](https://arxiv.org/abs/1302.3752) | Text | A prediction too late to act on counts as missed |
| [Clark et al. 2005](https://www.usenix.org/legacy/event/nsdi05/tech/full_papers/clark/clark.pdf) | Text | VM downtime of 60 to 210 ms. Not containers, not total migration time |
| [Sirbu & Babaoglu 2015](https://arxiv.org/abs/1505.04935) | Text | Machine failures separated from updates by a 2-hour downtime threshold (2,298 of 8,957 REMOVE events) on the earlier trace; TPR 27 to 88% at 5% FPR |
| [Bashir et al. 2021](https://research.google/pubs/pub50175/) | Text | Released an [open-source simulator](https://github.com/googleinterns/cluster-resource-forecast) for peak prediction on the 2019 trace. Repository not opened |
| [REFORMS](https://arxiv.org/abs/2308.07832) | Text | 32-item reporting checklist |
| [CloudSim Plus](https://cloudsimplus.org/) | Web page | Fault injection and non-live migration. No live migration mentioned |

Not rechecked: the prior-work links in section 5, the journal fee, and the patent claims (still read only through summaries).

