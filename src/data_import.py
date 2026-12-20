"""Import and validate wide-format plate-reader time-series data."""

from io import BytesIO, StringIO
import re
from typing import Iterable, Optional

import pandas as pd


WELL_PATTERN = re.compile(r"^[A-H](?:[1-9]|1[0-2])$")


def parse_wide_csv(
    text: str,
    time_column: str,
    time_unit: str = "hours",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse CSV text and return a raw wide table and standardized long table."""
    if not text or not text.strip():
        raise ValueError("Paste CSV data before importing.")

    try:
        wide = pd.read_csv(StringIO(text))
    except Exception as exc:
        raise ValueError(f"Could not parse CSV: {exc}") from exc

    return validate_and_convert_wide(wide, time_column, time_unit)


def parse_wide_excel(
    file_bytes: bytes,
    sheet_name: Optional[str],
    time_column: str,
    time_unit: str = "hours",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse an Excel workbook and convert the selected sheet to long format."""
    try:
        kwargs = {} if sheet_name is None else {"sheet_name": sheet_name}
        sheets = pd.read_excel(BytesIO(file_bytes), **kwargs)
    except Exception as exc:
        raise ValueError(f"Could not read Excel workbook: {exc}") from exc

    if isinstance(sheets, dict):
        if sheet_name not in sheets:
            raise ValueError("The selected Excel worksheet could not be found.")
        wide = sheets[sheet_name]
    else:
        wide = sheets

    return validate_and_convert_wide(wide, time_column, time_unit)


def validate_and_convert_wide(
    wide: pd.DataFrame,
    time_column: str,
    time_unit: str = "hours",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate a wide plate table and return raw wide and standardized long data."""
    if wide is None or wide.empty:
        raise ValueError("The dataset is empty.")
    wide = wide.copy()
    wide.columns = [str(column).strip() for column in wide.columns]
    time_column = str(time_column).strip()
    if time_column not in wide.columns:
        raise ValueError(f"Time column '{time_column}' was not found.")

    unit = time_unit.lower()
    factors = {"seconds": 1 / 3600, "minutes": 1 / 60, "hours": 1}
    if unit not in factors:
        raise ValueError("Time unit must be seconds, minutes, or hours.")

    duplicate_columns = wide.columns[wide.columns.duplicated()].tolist()
    if duplicate_columns:
        raise ValueError(f"Duplicate column names are not allowed: {duplicate_columns}")

    invalid_wells = [
        str(column).strip()
        for column in wide.columns
        if str(column).strip() != time_column and not WELL_PATTERN.fullmatch(str(column).strip())
    ]
    if invalid_wells:
        raise ValueError(
            "Invalid plate well identifiers: "
            + ", ".join(invalid_wells)
            + ". Expected identifiers from A1 through H12."
        )

    numeric_times = pd.to_numeric(wide[time_column], errors="coerce")
    if numeric_times.isna().any():
        bad_rows = (numeric_times.isna()).sum()
        raise ValueError(f"The time column contains {bad_rows} non-numeric or missing value(s).")
    if numeric_times.duplicated().any():
        duplicates = numeric_times[numeric_times.duplicated()].tolist()
        raise ValueError(f"Duplicate time points detected: {duplicates}")

    well_columns = [
        column for column in wide.columns
        if str(column).strip() != time_column
    ]
    if not well_columns:
        raise ValueError("No well measurement columns were found.")

    clean = wide.copy()
    time_hours = pd.to_numeric(clean[time_column], errors="coerce") * factors[unit]

    if (time_hours.diff().dropna() < 0).any():
        raise ValueError("Elapsed time must be non-decreasing.")
    if (time_hours < 0).any():
        raise ValueError("Elapsed time cannot contain negative values.")

    records = []
    problems = []
    for well in well_columns:
        values = pd.to_numeric(clean[well], errors="coerce")
        missing = int(values.isna().sum())
        if missing:
            problems.append(f"{well}: {missing} missing/non-numeric measurement(s)")
        for time_value, raw_value in zip(time_hours, values):
            records.append({
                "Time": float(time_value),
                "Well": str(well).strip(),
                "OD600_raw": None if pd.isna(raw_value) else float(raw_value),
                "OD600_blank_corrected": None,
                "OD600_normalized": None,
            })

    long = pd.DataFrame(records)
    validation = {
        "warnings": problems,
        "invalid_wells": invalid_wells,
    }
    return clean, long


def detect_well_columns(wide: pd.DataFrame) -> list[str]:
    """Return recognized well columns from a wide table."""
    return [
        str(column).strip()
        for column in wide.columns
        if WELL_PATTERN.fullmatch(str(column).strip())
    ]


def suggest_time_column(columns: Iterable[str]) -> Optional[str]:
    """Suggest a time column from its label or from a sole non-well column."""
    column_names = [str(column).strip() for column in columns]
    time_labels = {
        "time",
        "time (h)",
        "time (hour)",
        "time (hours)",
        "time (min)",
        "time (minute)",
        "time (minutes)",
        "time (s)",
        "time (sec)",
        "time (seconds)",
        "elapsed time",
        "elapsed time (h)",
        "elapsed time (hours)",
        "elapsed time (min)",
        "elapsed time (minutes)",
        "elapsed time (s)",
        "elapsed time (seconds)",
    }

    for column in column_names:
        normalized = re.sub(r"\s+", " ", column.lower()).strip()
        if normalized in time_labels:
            return column

    non_well_columns = [
        column for column in column_names
        if not WELL_PATTERN.fullmatch(column)
    ]
    return non_well_columns[0] if len(non_well_columns) == 1 else None
