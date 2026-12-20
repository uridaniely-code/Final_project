"""Deterministic growth-curve feature calculations."""

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class CurveResult:
    maximum_value: Optional[float]
    maximum_time: Optional[float]
    minimum_value: Optional[float]
    minimum_time: Optional[float]
    maximum_mu: Optional[float]
    maximum_mu_start: Optional[float]
    maximum_mu_end: Optional[float]
    auc: Optional[float]
    net_change: Optional[float]
    post_peak_minimum_value: Optional[float]
    post_peak_minimum_time: Optional[float]
    peak_to_minimum_drop: Optional[float]
    warning: str


def _valid_points(time: np.ndarray, od: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mask = np.isfinite(time) & np.isfinite(od)
    order = np.argsort(time[mask])
    return time[mask][order], od[mask][order]


def analyze_growth_curve(
    time,
    od,
    start_time: float,
    end_time: float,
) -> CurveResult:
    """Calculate growth features within a selected time interval."""
    time_array = np.asarray(time, dtype=float)
    od_array = np.asarray(od, dtype=float)
    time_values, od_values = _valid_points(time_array, od_array)
    mask = (time_values >= start_time) & (time_values <= end_time)
    time_values = time_values[mask]
    od_values = od_values[mask]

    if len(time_values) == 0:
        return CurveResult(None, None, None, None, None, None, None, None, None,
                           None, None, None, "No valid measurements in the selected interval.")

    maximum_index = int(np.argmax(od_values))
    minimum_index = int(np.argmin(od_values))
    maximum_value = float(od_values[maximum_index])
    maximum_time = float(time_values[maximum_index])
    minimum_value = float(od_values[minimum_index])
    minimum_time = float(time_values[minimum_index])

    auc = float(np.trapezoid(od_values, time_values)) if len(time_values) >= 2 else None
    net_change = float(od_values[-1] - od_values[0]) if len(time_values) >= 2 else None

    positive_mask = od_values > 0
    maximum_mu = None
    maximum_mu_start = None
    maximum_mu_end = None
    if len(time_values) >= 2:
        mu_values = []
        mu_intervals = []
        for left in range(len(time_values) - 1):
            dt = time_values[left + 1] - time_values[left]
            if dt > 0 and positive_mask[left] and positive_mask[left + 1]:
                mu = (np.log(od_values[left + 1]) - np.log(od_values[left])) / dt
                if np.isfinite(mu):
                    mu_values.append(float(mu))
                    mu_intervals.append((float(time_values[left]), float(time_values[left + 1])))
        if mu_values:
            maximum_mu_index = int(np.argmax(mu_values))
            maximum_mu = mu_values[maximum_mu_index]
            maximum_mu_start, maximum_mu_end = mu_intervals[maximum_mu_index]

    post_peak_minimum_value = None
    post_peak_minimum_time = None
    peak_to_minimum_drop = None
    post_peak = time_values >= maximum_time
    post_peak_values = od_values[post_peak]
    post_peak_times = time_values[post_peak]
    if len(post_peak_values) > 0:
        post_index = int(np.argmin(post_peak_values))
        post_peak_minimum_value = float(post_peak_values[post_index])
        post_peak_minimum_time = float(post_peak_times[post_index])
        peak_to_minimum_drop = float(maximum_value - post_peak_minimum_value)

    warnings = []
    if len(time_values) < 2:
        warnings.append("AUC and time-aware slope are not defined for fewer than two points.")
    if maximum_mu is None:
        warnings.append("No valid positive-OD interval is available for specific growth rate.")
    if not warnings:
        warning = ""
    else:
        warning = " ".join(warnings)

    return CurveResult(
        maximum_value=maximum_value,
        maximum_time=maximum_time,
        minimum_value=minimum_value,
        minimum_time=minimum_time,
        maximum_mu=maximum_mu,
        maximum_mu_start=maximum_mu_start,
        maximum_mu_end=maximum_mu_end,
        auc=auc,
        net_change=net_change,
        post_peak_minimum_value=post_peak_minimum_value,
        post_peak_minimum_time=post_peak_minimum_time,
        peak_to_minimum_drop=peak_to_minimum_drop,
        warning=warning,
    )
