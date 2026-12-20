"""Blank correction and time-zero normalization."""

import numpy as np
import pandas as pd


def apply_blank_correction(
    long: pd.DataFrame,
    metadata: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Subtract the mean of selected blank wells independently at every time point."""
    blank_wells = set(
        metadata.loc[metadata["role"].str.lower().eq("blank"), "Well"].tolist()
    )
    processed = long.copy()
    processed["OD600_blank_corrected"] = np.nan
    blank_summary = pd.DataFrame(columns=["Time", "Blank_mean", "Blank_count"])

    if not blank_wells:
        return processed, blank_summary

    for time_value, frame in processed.groupby("Time", sort=True):
        blank_values = frame.loc[
            frame["Well"].isin(blank_wells), "OD600_raw"
        ].dropna()
        blank_mean = float(blank_values.mean()) if not blank_values.empty else np.nan
        blank_summary.loc[len(blank_summary)] = {
            "Time": time_value,
            "Blank_mean": blank_mean,
            "Blank_count": int(blank_values.count()),
        }
        for index in frame.index:
            raw = frame.loc[index, "OD600_raw"]
            if pd.isna(raw) or pd.isna(blank_mean):
                continue
            processed.loc[index, "OD600_blank_corrected"] = float(raw - blank_mean)

    return processed, blank_summary


def normalize_values(
    processed: pd.DataFrame,
    method: str,
    baseline_time: float,
) -> tuple[pd.DataFrame, dict]:
    """Normalize corrected values using subtraction or a relative baseline ratio."""
    normalized = processed.copy()
    normalized["OD600_normalized"] = np.nan
    issues = {}

    if method not in {"baseline subtraction", "relative to baseline"}:
        raise ValueError("Normalization method must be recognized.")

    for well, frame in normalized.groupby("Well", sort=False):
        baseline_rows = frame[np.isclose(frame["Time"], baseline_time)]
        if baseline_rows.empty:
            issues[well] = "Baseline time point is missing."
            continue
        baseline_values = baseline_rows["OD600_blank_corrected"].dropna()
        if baseline_values.empty:
            issues[well] = "Baseline value is missing."
            continue

        baseline = float(baseline_values.iloc[0])
        if method == "relative to baseline" and (not np.isfinite(baseline) or baseline <= 0):
            issues[well] = "Relative normalization requires a positive, non-zero baseline."

        for index in frame.index:
            corrected = frame.loc[index, "OD600_blank_corrected"]
            if pd.isna(corrected):
                continue
            if method == "baseline subtraction":
                normalized.loc[index, "OD600_normalized"] = float(corrected - baseline)
            elif np.isfinite(baseline) and baseline > 0:
                normalized.loc[index, "OD600_normalized"] = float(corrected / baseline)

    return normalized, issues
