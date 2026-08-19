"""Shared filesystem locations for the Cloud Project repo."""
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parent

DATA_DIR = ROOT / "data"
DATA_RAW_DIR = DATA_DIR / "raw"
DATA_PROCESSED_DIR = DATA_DIR / "processed"
DATA_SAMPLES_DIR = DATA_DIR / "samples"
FIGURES_DIR = ROOT / "figures"

DATA_RAW = DATA_RAW_DIR / "dataset_raw.csv"
DATA_CLEAN = DATA_PROCESSED_DIR / "dataset_clean.csv"
DATA_SAMPLE = DATA_SAMPLES_DIR / "google_borg_safe_sample.csv"
MACHINE_USAGE_RAW = DATA_RAW_DIR / "machine_usage_days_1_to_8_grouped_300_seconds.csv"
PROCESSED_MACHINE = DATA_PROCESSED_DIR / "cloud_machinery_processed_data.csv"
LSTM_PROBS = DATA_PROCESSED_DIR / "lstm_test_probs.npy"


def resolve_pipeline_input() -> Path:
    """Prefer the full cleaned Borg dump; fall back to the committed sample."""
    if DATA_CLEAN.exists():
        return DATA_CLEAN
    if DATA_SAMPLE.exists():
        print(
            "WARNING: dataset_clean.csv not found; using google_borg_safe_sample.csv. "
            "Sample runs are not the reported 40,590-row chronological test fold."
        )
        return DATA_SAMPLE
    raise FileNotFoundError(
        f"No input CSV found. Place dataset_clean.csv at {DATA_CLEAN} "
        f"or keep the sample at {DATA_SAMPLE}."
    )
