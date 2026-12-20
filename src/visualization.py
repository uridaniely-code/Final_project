"""Plotly visualizations for growth curves and feature annotations."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go


def create_curve_figure(
    processed: pd.DataFrame,
    metadata: pd.DataFrame,
    selected_wells: list[str],
    representation: str,
    start_time: float,
    end_time: float,
    results: dict,
    corrections: dict,
    show_mean: bool = True,
) -> go.Figure:
    """Create an individual/group growth-curve figure."""
    fig = go.Figure()
    column = (
        "OD600_normalized"
        if representation == "normalized"
        else "OD600_blank_corrected"
    )
    y_label = (
        "Normalized OD600 (dimensionless)"
        if representation == "normalized"
        else "Blank-corrected OD600"
    )

    meta = metadata.set_index("Well")
    palette = [
        "#3569b1", "#d95f02", "#1b9e77", "#7570b3",
        "#e7298a", "#66a61e", "#e6ab02", "#a6761d",
    ]
    group_keys = {}

    for well in selected_wells:
        frame = processed[(processed["Well"] == well)].sort_values("Time")
        row = meta.loc[well] if well in meta.index else {}
        strain = str(row.get("strain", "Unassigned")) if isinstance(row, pd.Series) else "Unassigned"
        genotype = str(row.get("genotype", "Unassigned")) if isinstance(row, pd.Series) else "Unassigned"
        phage = str(row.get("phage", "Unassigned")) if isinstance(row, pd.Series) else "Unassigned"
        group = f"{strain} | {genotype} | phage={phage}"
        if group not in group_keys:
            group_keys[group] = len(group_keys)
        color = palette[group_keys[group] % len(palette)]

        fig.add_trace(go.Scatter(
            x=frame["Time"],
            y=frame[column],
            mode="lines+markers",
            name=well,
            legendgroup=group,
            line={"color": color, "width": 2},
            hovertemplate="Well %{text}<br>Time %{x:.4g} h<br>Value %{y:.6g}<extra></extra>",
            text=[well] * len(frame),
        ))

        result = results.get(well)
        if result:
            peak_correction = corrections.get((well, "maximum"))
            if peak_correction:
                peak_time = peak_correction["Manual time"]
                peak_value = peak_correction["Manual value"]
                peak_label = "Maximum (manual)"
                peak_symbol = "diamond"
            else:
                peak_time = result.maximum_time
                peak_value = result.maximum_value
                peak_label = "Maximum (automatic)"
                peak_symbol = "circle"
            if peak_time is not None:
                fig.add_trace(go.Scatter(
                    x=[peak_time], y=[peak_value],
                    mode="markers", name=peak_label,
                    legendgroup=group, marker={"symbol": peak_symbol, "size": 12, "color": "red"},
                    hovertemplate=f"{peak_label}<br>Time %{{x:.4g}} h<br>Value %{{y:.6g}}<extra></extra>",
                ))

            minimum_correction = corrections.get((well, "minimum"))
            if minimum_correction:
                minimum_time = minimum_correction["Manual time"]
                minimum_value = minimum_correction["Manual value"]
                minimum_label = "Minimum (manual)"
                minimum_symbol = "diamond"
            else:
                minimum_time = result.minimum_time
                minimum_value = result.minimum_value
                minimum_label = "Minimum (automatic)"
                minimum_symbol = "square"
            if minimum_time is not None:
                fig.add_trace(go.Scatter(
                    x=[minimum_time], y=[minimum_value],
                    mode="markers", name=minimum_label,
                    legendgroup=group, marker={"symbol": minimum_symbol, "size": 12, "color": "#173f5f"},
                    hovertemplate=f"{minimum_label}<br>Time %{{x:.4g}} h<br>Value %{{y:.6g}}<extra></extra>",
                ))

    fig.add_vrect(
        x0=start_time, x1=end_time,
        fillcolor="rgba(50, 180, 120, 0.08)",
        line_width=0,
        annotation_text="Analysis interval",
        annotation_position="top left",
    )
    fig.update_layout(
        title="OD600 Growth Curves",
        xaxis_title="Elapsed time (h)",
        yaxis_title=y_label,
        hovermode="closest",
        legend={"orientation": "h", "y": -0.25},
        template="plotly_white",
        height=560,
    )
    fig.update_xaxes(showgrid=True)
    fig.update_yaxes(showgrid=True)
    return fig
