"""CSV, Excel, and PNG export helpers."""

from io import BytesIO

import pandas as pd
import plotly.graph_objects as go


def export_excel(
    raw_wide: pd.DataFrame,
    metadata: pd.DataFrame,
    blank_summary: pd.DataFrame,
    processed: pd.DataFrame,
    normalized: pd.DataFrame,
    well_results: pd.DataFrame,
    group_summary: pd.DataFrame,
    manual_edits: pd.DataFrame,
    analysis_settings: pd.DataFrame,
) -> bytes:
    """Create a complete analysis workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        raw_wide.to_excel(writer, sheet_name="Raw Data", index=False)
        metadata.to_excel(writer, sheet_name="Plate Metadata", index=False)
        blank_summary.to_excel(writer, sheet_name="Blank Correction", index=False)
        processed.to_excel(
            writer,
            sheet_name="Blank Correction",
            index=False,
            startrow=len(blank_summary) + 3,
        )
        normalized.to_excel(writer, sheet_name="Normalized Data", index=False)
        well_results.to_excel(writer, sheet_name="Well Results", index=False)
        group_summary.to_excel(writer, sheet_name="Group Summary", index=False)
        manual_edits.to_excel(writer, sheet_name="Manual Edits", index=False)
        analysis_settings.to_excel(writer, sheet_name="Analysis Settings", index=False)
    return output.getvalue()


def export_csv(
    processed: pd.DataFrame,
    well_results: pd.DataFrame,
) -> tuple[bytes, bytes]:
    """Create processed-measurements and individual-results CSV files."""
    return (
        processed.to_csv(index=False).encode("utf-8"),
        well_results.to_csv(index=False).encode("utf-8"),
    )


def export_figure_png(fig: go.Figure) -> bytes:
    """Export a Plotly figure as PNG through Kaleido."""
    try:
        return fig.to_image(format="png", width=1400, height=800, scale=2)
    except Exception as exc:
        raise RuntimeError(
            "PNG export requires Plotly/Kaleido. Install the requirements and retry."
        ) from exc
