"""Reproduce the known problems with the current dataset and pipeline.

Read-only: it loads the local CSVs and prints numbers. It trains nothing and writes nothing.

    python src/audit_data.py
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from data_cleaner import parse_resource_field
from paths import DATA_CLEAN, DATA_RAW

MAXINT_TIME = 9e18          # the trace marks "after the window" as 2**63 - 1
MICROS_PER_HOUR = 3.6e9
INSTANCE = ['cluster', 'collection_id', 'instance_index']


def section(title):
    print(f"\n=== {title} ===")


def timestamp_alignment(df):
    """Does each row's usage window describe the time of the row's event?"""
    section("1. Event time vs. usage window")
    outside = (df['time'] == 0) | (df['time'] > MAXINT_TIME)
    for name, rows in (('all rows', df), ('FAIL rows', df[df['event'] == 'FAIL'])):
        timed = rows[(rows['time'] > 0) & (rows['time'] < MAXINT_TIME)]
        lead = timed['time'] - timed['end_time']
        print(f"{name}: {len(rows):,} total, {len(rows) - len(timed):,} timed outside the trace window")
        print(f"  usage window starts AFTER the event:     {(timed['start_time'] > timed['time']).mean():6.1%}")
        print(f"  window ends within 1 h before the event: {lead.between(0, MICROS_PER_HOUR).mean():6.1%}")
        print(f"  median |event time - window end|:        {lead.abs().median() / MICROS_PER_HOUR:6.1f} h")
    windows = df[~outside].groupby(INSTANCE + ['start_time']).agg(
        times=('time', 'nunique'), cpu=('average_usage_cpus', 'nunique'), rows=('time', 'size'))
    reused = windows[windows['times'] > 1]
    print(f"Usage windows attached to several event times: {len(reused):,} "
          f"({int(reused['rows'].sum()):,} rows), identical CPU value in {(reused['cpu'] == 1).mean():.2%}")


def sequence_lengths(df):
    section("2. Is there a time series per task instance?")
    sizes = df.groupby(INSTANCE).size()
    print(f"Instances: {len(sizes):,} | single-row: {(sizes == 1).mean():.1%} | "
          f"15 or more rows: {(sizes >= 15).mean():.2%}")
    print(f"Distinct machines per collection (mean): "
          f"{df.groupby('collection_id')['machine_id'].nunique().mean():.0f}")


def baselines(df):
    """Rebuild the pipeline's label and test rows, then score predictors that use no model."""
    section("3. No-model baselines on the pipeline's own test rows")
    d = df[['time', 'collection_id', 'collection_name', 'failed']].copy()
    d = d.sort_values(by=['time']).reset_index(drop=True)           # same order as the pipeline
    by_name = d.groupby('collection_name')['failed']
    d['past_rate'] = (by_name.cumsum() - d['failed']) / (by_name.cumcount() + 1)
    d = d.sort_values(by=['collection_id', 'time']).reset_index(drop=True)

    job = d.groupby('collection_id')['failed']
    d['label'] = ((job.shift(-1).fillna(0) + job.shift(-2).fillna(0) + job.shift(-3).fillna(0)) >= 1).astype(int)
    d['last3'] = job.transform(lambda s: s.rolling(3, min_periods=1).mean())

    n_train = len(d) - int(np.ceil(len(d) * 0.2))                   # train_test_split(test_size=0.2)
    test_size = int(np.ceil((len(d) - n_train) * 0.5))
    train, test = d.iloc[:n_train], d.iloc[-test_size:]

    print(f"Test rows: {len(test):,} | positive: {test['label'].mean():.1%}")
    for name, column in (('past failure rate of job name', 'past_rate'),
                         ('share of last 3 events that failed', 'last3')):
        print(f"  {name:36s} AUC {roc_auc_score(test['label'], test[column]):.3f}  "
              f"PR-AUC {average_precision_score(test['label'], test[column]):.3f}")
    print(f"Positive test rows already on a failing row: {test.loc[test['label'] == 1, 'failed'].mean():.0%}")
    print(f"Training rows later than the median test row: {(train['time'] > test['time'].median()).mean():.1%}")


def parser_damage():
    """Share of raw values that the old regex `[0-9.]+` cut at the exponent."""
    section("4. Values corrupted by the old parser")
    for column in ('average_usage', 'maximum_usage'):
        raw = pd.read_csv(DATA_RAW, usecols=[column])[column]
        for key in ('cpus', 'memory'):
            new = parse_resource_field(raw, key)
            old = pd.to_numeric(raw.str.extract(rf"'{key}':\s*([0-9.]+)", expand=False), errors='coerce')
            wrong = new.notna() & ~np.isclose(new, old, rtol=1e-9, atol=0)
            print(f"  {column}_{key:7s} {wrong.mean():6.1%} of rows were wrong")


def focal_loss_gradient():
    """Compare the pipeline's custom XGBoost gradient with a numerical derivative of focal loss."""
    section("5. Custom 'focal loss' gradient (gamma = 2)")

    def loss(label, z):
        p = 1 / (1 + np.exp(-z))
        pt = p if label == 1 else 1 - p
        return -(1 - pt) ** 2 * np.log(pt)

    def pipeline_gradient(label, z):    # as in optimized_pipeline_google.py
        p = 1 / (1 + np.exp(-z))
        return p * (1 - p) ** 2 * (p - label)

    step = 1e-5
    print("  label  raw score   pipeline     true")
    for label in (1, 0):
        for z in (-3, 0, 3):
            true = (loss(label, z + step) - loss(label, z - step)) / (2 * step)
            print(f"  {label:5d}  {z:+9d}  {pipeline_gradient(label, z):+9.4f}  {true:+7.4f}")


def main():
    for path in (DATA_CLEAN, DATA_RAW):
        if not path.exists():
            raise SystemExit(f"Missing {path}. See data/README.md.")
    df = pd.read_csv(DATA_CLEAN, usecols=INSTANCE + [
        'machine_id', 'collection_name', 'event', 'failed', 'time', 'start_time', 'end_time',
        'average_usage_cpus'])
    timestamp_alignment(df)
    sequence_lengths(df)
    baselines(df)
    parser_damage()
    focal_loss_gradient()


if __name__ == '__main__':
    main()
