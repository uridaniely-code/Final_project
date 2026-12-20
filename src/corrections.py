"""Manual correction records for detected curve features."""

from typing import Iterable


def apply_manual_point(
    corrections: dict,
    well: str,
    feature: str,
    selected_time: float,
    selected_value: float,
    automatic_time: float,
    automatic_value: float,
    normalization_method: str,
    start_time: float,
    end_time: float,
) -> dict:
    """Store or replace a manual feature correction."""
    updated = dict(corrections)
    updated[(well, feature)] = {
        "Well": well,
        "Feature": feature,
        "Automatic time": automatic_time,
        "Automatic value": automatic_value,
        "Manual time": selected_time,
        "Manual value": selected_value,
        "Normalization": normalization_method,
        "Analysis start": start_time,
        "Analysis end": end_time,
        "Status": "Manual",
    }
    return updated


def reset_manual_point(corrections: dict, well: str, feature: str) -> dict:
    """Reset one feature to automatic detection."""
    updated = dict(corrections)
    updated.pop((well, feature), None)
    return updated


def undo_latest(corrections: dict, history: list) -> tuple[dict, list]:
    """Undo the latest correction using a small in-memory history."""
    if not history:
        return corrections, history
    previous = history[-1]
    updated = dict(corrections)
    key = previous["key"]
    if previous["had_previous"]:
        updated[key] = previous["previous_record"]
    else:
        updated.pop(key, None)
    return updated, history[:-1]
