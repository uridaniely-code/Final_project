import numpy as np
import pandas as pd

from src.preprocessing import apply_blank_correction, normalize_values


def make_long():
    return pd.DataFrame([
        {"Time": 0, "Well": "A1", "OD600_raw": 0.3, "OD600_blank_corrected": None, "OD600_normalized": None},
        {"Time": 0, "Well": "C1", "OD600_raw": 0.1, "OD600_blank_corrected": None, "OD600_normalized": None},
        {"Time": 1, "Well": "A1", "OD600_raw": 0.5, "OD600_blank_corrected": None, "OD600_normalized": None},
        {"Time": 1, "Well": "C1", "OD600_raw": 0.2, "OD600_blank_corrected": None, "OD600_normalized": None},
    ])


def test_blank_subtraction():
    processed, summary = apply_blank_correction(
        make_long(),
        pd.DataFrame([{"Well": "C1", "role": "blank"}]),
    )
    assert np.isclose(processed.loc[0, "OD600_blank_corrected"], 0.2)
    assert np.isclose(processed.loc[2, "OD600_blank_corrected"], 0.3)


def test_relative_and_subtraction_normalization():
    processed, _ = apply_blank_correction(
        make_long(),
        pd.DataFrame([{"Well": "C1", "role": "blank"}]),
    )
    relative, issues = normalize_values(processed, "relative to baseline", 0)
    subtracted, _ = normalize_values(processed, "baseline subtraction", 0)
    assert "C1" in issues
    assert np.isclose(relative.loc[0, "OD600_normalized"], 1)
    assert np.isclose(relative.loc[2, "OD600_normalized"], 1.5)
    assert np.isclose(subtracted.loc[2, "OD600_normalized"], 0.1)


def test_relative_rejects_zero_and_negative_baselines():
    processed = pd.DataFrame([
        {"Time": 0, "Well": "A1", "OD600_blank_corrected": 0, "OD600_raw": 0.1},
        {"Time": 1, "Well": "A1", "OD600_blank_corrected": 0.2, "OD600_raw": 0.3},
    ])
    _, issues = normalize_values(processed, "relative to baseline", 0)
    assert "positive" in issues["A1"]
