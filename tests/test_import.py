import pandas as pd
import pytest

from src.data_import import parse_wide_csv, suggest_time_column


def test_csv_import_and_missing_measurement():
    text = """Time (h),A1,A2
0,0.10,0.20
1,not-a-number,0.22
"""
    wide, long = parse_wide_csv(text, "Time (h)", "hours")
    assert len(wide) == 2
    assert pd.isna(long.loc[1, "OD600_raw"])


def test_duplicate_time_is_rejected():
    text = "Time (h),A1\n0,0.1\n0,0.2\n"
    with pytest.raises(ValueError, match="Duplicate time"):
        parse_wide_csv(text, "Time (h)", "hours")


def test_invalid_well_is_rejected():
    text = "Time (h),I1\n0,0.1\n"
    with pytest.raises(ValueError, match="Invalid plate well"):
        parse_wide_csv(text, "Time (h)", "hours")


def test_suggests_unusual_time_header_when_it_is_the_only_non_well_column():
    assert suggest_time_column(["Elapsed minutes", "A1", "B2"]) == "Elapsed minutes"
