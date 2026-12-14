import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_cleaner import parse_resource_field  # noqa: E402


def test_keeps_the_exponent():
    s = pd.Series(["{'cpus': 9.5367431640625e-07, 'memory': 0.0144}"])
    assert parse_resource_field(s, "cpus").iloc[0] == 9.5367431640625e-07
    assert parse_resource_field(s, "memory").iloc[0] == 0.0144


def test_none_and_missing_become_nan():
    s = pd.Series(["{'cpus': 0.004, 'memory': None}", np.nan])
    assert parse_resource_field(s, "memory").isna().all()
    assert parse_resource_field(s, "cpus").iloc[0] == 0.004
