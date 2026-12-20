"""Streamlit application for the Phage-Bacteria Growth Assay Analyzer."""

from io import BytesIO, StringIO
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_import import (
    detect_well_columns,
    parse_wide_csv,
    parse_wide_excel,
    suggest_time_column,
)
from src.preprocessing import apply_blank_correction, normalize_values
from src.curve_analysis import analyze_growth_curve
from src.corrections import apply_manual_point, reset_manual_point, undo_latest
from src.visualization import create_curve_figure
from src.export import export_csv, export_excel, export_figure_png


st.set_page_config(page_title="Growth Assay Analyzer", layout="wide")
st.title("Phage-Bacteria Growth Assay Analyzer")
st.caption("Transparent OD600 processing and manual growth-curve review")


def init_state():
    defaults = {
        "raw_wide": None,
        "long": None,
        "metadata": None,
        "blank_summary": None,
        "processed": None,
        "normalized": None,
        "normalization_issues": {},
        "corrections": {},
        "correction_history": [],
        "active_file": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()

with st.sidebar:
    st.header("Workflow")
    st.markdown("1. Upload or paste\n2. Assign wells\n3. Preprocess\n4. Review\n5. Export")
    if st.session_state.active_file:
        st.success(f"Active: {st.session_state.active_file}")
    st.divider()
    st.markdown("**Blank correction**")
    st.caption("Mean of selected blank wells at every time point.")
    st.markdown("**No biological claim**")
    st.caption("OD600 features do not by themselves prove infection or lysis.")


tab_import, tab_metadata, tab_process, tab_review, tab_compare, tab_export = st.tabs(
    ["1. Import", "2. Wells", "3. Preprocess", "4. Review", "5. Compare", "6. Export"]
)

with tab_import:
    col_paste, col_file = st.columns([1.25, 1])
    with col_paste:
        st.subheader("Paste CSV")
        csv_text = st.text_area(
            "Wide-format CSV",
            height=260,
            placeholder="Time (h),A1,A2,A3\n0,0.05,0.06,0.05\n1,0.08,0.09,0.07",
        )
    with col_file:
        st.subheader("Upload file")
        uploaded = st.file_uploader("CSV or Excel", type=["csv", "xlsx"])
        excel_sheet_name = None
        if uploaded is not None and uploaded.name.lower().endswith(".xlsx"):
            try:
                excel_sheet_name = st.selectbox(
                    "Worksheet",
                    pd.ExcelFile(BytesIO(uploaded.getvalue())).sheet_names,
                )
            except Exception as exc:
                st.error(f"Could not inspect Excel workbook: {exc}")

    input_columns = []
    try:
        if uploaded is not None:
            if uploaded.name.lower().endswith(".csv"):
                input_columns = pd.read_csv(
                    StringIO(uploaded.getvalue().decode("utf-8-sig")),
                    nrows=0,
                ).columns.tolist()
            elif excel_sheet_name is not None:
                input_columns = pd.read_excel(
                    BytesIO(uploaded.getvalue()),
                    sheet_name=excel_sheet_name,
                    nrows=0,
                ).columns.tolist()
        elif csv_text.strip():
            input_columns = pd.read_csv(StringIO(csv_text), nrows=0).columns.tolist()
    except Exception as exc:
        st.error(f"Could not read the input column headers: {exc}")

    if input_columns:
        suggested_time_column = suggest_time_column(input_columns)
        default_index = (
            input_columns.index(suggested_time_column)
            if suggested_time_column in input_columns
            else 0
        )
        time_column = st.selectbox(
            "Time column",
            input_columns,
            index=default_index,
            help="Choose the elapsed-time column. Other columns must use plate well names such as A1 or H12.",
        )
    else:
        time_column = st.text_input("Time column name", value="Time (h)")

    time_unit = st.selectbox("Time unit", ["hours", "minutes", "seconds"])

    if st.button("Import data", type="primary"):
        try:
            if uploaded is not None:
                if uploaded.name.lower().endswith(".csv"):
                    raw_wide, long = parse_wide_csv(
                        uploaded.getvalue().decode("utf-8-sig"),
                        time_column,
                        time_unit,
                    )
                else:
                    xlsx_bytes = uploaded.getvalue()
                    raw_wide, long = parse_wide_excel(
                        xlsx_bytes,
                        excel_sheet_name,
                        time_column,
                        time_unit,
                    )
                active_file = uploaded.name
            elif csv_text.strip():
                raw_wide, long = parse_wide_csv(csv_text, time_column, time_unit)
                active_file = "Pasted CSV"
            else:
                raise ValueError("Paste CSV data or upload a file.")

            wells = detect_well_columns(raw_wide)
            metadata = pd.DataFrame([
                {
                    "Well": well,
                    "strain": "",
                    "genotype": "",
                    "phage": "absent",
                    "biological_replicate": "",
                    "technical_replicate": "",
                    "replicate_type": "unknown",
                    "role": "sample",
                }
                for well in wells
            ])
            st.session_state.raw_wide = raw_wide
            st.session_state.long = long
            st.session_state.metadata = metadata
            st.session_state.active_file = active_file
            st.session_state.processed = None
            st.session_state.normalized = None
            st.session_state.corrections = {}
            st.session_state.correction_history = []
            st.success(f"Imported {len(wells)} wells and {len(raw_wide)} time points.")
        except Exception as exc:
            st.error(str(exc))

    if st.session_state.raw_wide is not None:
        st.subheader("Imported preview")
        st.dataframe(st.session_state.raw_wide.head(20), use_container_width=True)


with tab_metadata:
    if st.session_state.metadata is None:
        st.info("Import a dataset first.")
    else:
        st.subheader("Plate metadata")
        st.caption("Assign roles and group information; all fields are editable.")
        edited_metadata = st.data_editor(
            st.session_state.metadata,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            column_config={
                "role": st.column_config.SelectboxColumn(
                    "Well role",
                    options=["sample", "blank", "unused"],
                    required=True,
                ),
                "replicate_type": st.column_config.SelectboxColumn(
                    "Replicate type",
                    options=["unknown", "biological", "technical"],
                ),
                "phage": st.column_config.SelectboxColumn(
                    "Phage condition",
                    options=["absent", "present", "unknown"],
                ),
            },
        )
        st.session_state.metadata = edited_metadata


with tab_process:
    if st.session_state.raw_wide is None:
        st.info("Import a dataset and assign plate metadata first.")
    else:
        blank_wells = st.session_state.metadata[
            st.session_state.metadata["role"].str.lower().eq("blank")
        ]["Well"].tolist()
        st.subheader("Blank correction")
        if blank_wells:
            st.write("Selected blank wells: " + ", ".join(blank_wells))
        else:
            st.warning("No blank wells selected. Blank correction cannot be completed.")

        processed, blank_summary = apply_blank_correction(
            st.session_state.long,
            st.session_state.metadata,
        )
        st.session_state.processed = processed
        st.session_state.blank_summary = blank_summary

        if not blank_summary.empty:
            st.dataframe(blank_summary, use_container_width=True)

        st.subheader("Time-zero normalization")
        available_times = sorted(processed["Time"].dropna().unique().tolist())
        method = st.selectbox(
            "Normalization method",
            ["baseline subtraction", "relative to baseline"],
            help="Baseline subtraction is OD(t)-OD(t0). Relative normalization is OD(t)/OD(t0).",
        )
        baseline_time = st.selectbox("Baseline time (h)", available_times)
        normalized, issues = normalize_values(processed, method, float(baseline_time))
        st.session_state.normalized = normalized
        st.session_state.normalization_issues = issues
        st.session_state.normalization_method = method
        st.session_state.baseline_time = float(baseline_time)

        st.code(
            "Baseline subtraction: OD_normalized(t) = OD_corrected(t) - OD_corrected(t0)"
            if method == "baseline subtraction"
            else "Relative: OD_normalized(t) = OD_corrected(t) / OD_corrected(t0)",
            language="text",
        )
        if issues:
            for well, message in issues.items():
                st.warning(f"{well}: {message}")


with tab_review:
    if st.session_state.normalized is None:
        st.info("Complete preprocessing first.")
    else:
        metadata = st.session_state.metadata
        sample_wells = metadata[metadata["role"].str.lower().eq("sample")]["Well"].tolist()
        if not sample_wells:
            st.warning("No wells are assigned the sample role.")
        else:
            col_well, col_rep = st.columns([1, 2])
            selected_well = col_well.selectbox("Well", sample_wells)
            representation = col_rep.radio(
                "Curve representation",
                ["normalized", "blank-corrected"],
                horizontal=True,
            )

            available_times = sorted(st.session_state.normalized["Time"].unique())
            c1, c2 = st.columns(2)
            start_time = c1.selectbox(
                "Analysis start (h)",
                available_times,
                index=0,
                key="analysis_start",
            )
            end_time = c2.selectbox(
                "Analysis end (h)",
                available_times,
                index=len(available_times) - 1,
                key="analysis_end",
            )
            if float(start_time) > float(end_time):
                st.error("Analysis start must be earlier than or equal to analysis end.")
                st.stop()

            column = "OD600_normalized" if representation == "normalized" else "OD600_blank_corrected"
            frame = st.session_state.normalized[
                st.session_state.normalized["Well"].eq(selected_well)
            ].sort_values("Time")
            result = analyze_growth_curve(
                frame["Time"].to_numpy(),
                frame[column].to_numpy(),
                float(start_time),
                float(end_time),
            )
            results = {selected_well: result}

            st.markdown(
                f"**Current settings:** {st.session_state.normalization_method} | "
                f"baseline {st.session_state.baseline_time:g} h | "
                f"interval {float(start_time):g}-{float(end_time):g} h"
            )

            fig = create_curve_figure(
                st.session_state.normalized,
                metadata,
                [selected_well],
                representation,
                float(start_time),
                float(end_time),
                results,
                st.session_state.corrections,
            )
            st.plotly_chart(fig, use_container_width=True)

            m1, m2, m3 = st.columns(3)
            m1.metric("Maximum", "N/A" if result.maximum_value is None else f"{result.maximum_value:.6g}",
                      help=f"Time: {result.maximum_time:g} h" if result.maximum_time is not None else None)
            m2.metric("Minimum", "N/A" if result.minimum_value is None else f"{result.minimum_value:.6g}",
                      help=f"Time: {result.minimum_time:g} h" if result.minimum_time is not None else None)
            m3.metric("Maximum μ (h⁻¹)",
                      "N/A" if result.maximum_mu is None else f"{result.maximum_mu:.6g}",
                      help=f"{result.maximum_mu_start:g}-{result.maximum_mu_end:g} h"
                      if result.maximum_mu is not None else None)

            st.write({
                "AUC": result.auc,
                "Net change": result.net_change,
                "Post-peak minimum": result.post_peak_minimum_value,
                "Post-peak minimum time": result.post_peak_minimum_time,
                "Peak-to-minimum drop": result.peak_to_minimum_drop,
            })
            if result.warning:
                st.warning(result.warning)

            st.subheader("Manual feature correction")
            feature = st.selectbox("Feature", ["maximum", "minimum"])
            measured = frame[
                (frame["Time"] >= float(start_time))
                & (frame["Time"] <= float(end_time))
                & frame[column].notna()
            ]
            if measured.empty:
                st.info("No valid measured points are available in this interval.")
            else:
                measured_labels = [
                    f"{float(row['Time']):g} h | {float(row[column]):.6g}"
                    for _, row in measured.iterrows()
                ]
                label_to_row = {
                    label: row for label, row in zip(measured_labels, measured.to_dict("records"))
                }
                chosen = st.selectbox("Replacement measured point", measured_labels)
                row = label_to_row[chosen]
                correction_key = (selected_well, feature)
                if st.button("Apply correction"):
                    automatic_time = result.maximum_time if feature == "maximum" else result.minimum_time
                    automatic_value = result.maximum_value if feature == "maximum" else result.minimum_value
                    if automatic_time is not None:
                        previous = st.session_state.corrections.get(correction_key)
                        st.session_state.correction_history.append({
                            "key": correction_key,
                            "had_previous": previous is not None,
                            "previous_record": previous,
                        })
                        st.session_state.corrections = apply_manual_point(
                            st.session_state.corrections,
                            selected_well,
                            feature,
                            float(row["Time"]),
                            float(row[column]),
                            float(automatic_time),
                            float(automatic_value),
                            st.session_state.normalization_method,
                            float(start_time),
                            float(end_time),
                        )
                        st.success("Manual correction applied.")
                        st.rerun()

            b1, b2, b3 = st.columns(3)
            if b1.button("Reset selected feature"):
                st.session_state.corrections = reset_manual_point(
                    st.session_state.corrections,
                    selected_well,
                    feature,
                )
                st.rerun()
            if b2.button("Undo latest correction"):
                st.session_state.corrections, st.session_state.correction_history = undo_latest(
                    st.session_state.corrections,
                    st.session_state.correction_history,
                )
                st.rerun()


with tab_compare:
    if st.session_state.normalized is None:
        st.info("Complete preprocessing first.")
    else:
        metadata = st.session_state.metadata
        sample_wells = metadata[metadata["role"].str.lower().eq("sample")]["Well"].tolist()
        selected_wells = st.multiselect("Wells/groups to compare", sample_wells, default=sample_wells)

        strain_filter = st.multiselect(
            "Strain",
            sorted(set(metadata["strain"].dropna().astype(str).replace("", "Unassigned"))),
        )
        genotype_filter = st.multiselect(
            "Genotype",
            sorted(set(metadata["genotype"].dropna().astype(str).replace("", "Unassigned"))),
        )
        phage_filter = st.multiselect(
            "Phage condition",
            sorted(set(metadata["phage"].dropna().astype(str))),
        )

        filtered = metadata[
            metadata["Well"].isin(selected_wells)
        ].copy()
        if strain_filter:
            filtered = filtered[
                filtered["strain"].fillna("").astype(str).replace("", "Unassigned").isin(strain_filter)
            ]
        if genotype_filter:
            filtered = filtered[
                filtered["genotype"].fillna("").astype(str).replace("", "Unassigned").isin(genotype_filter)
            ]
        if phage_filter:
            filtered = filtered[filtered["phage"].isin(phage_filter)]

        wells = filtered["Well"].tolist()
        start_time = st.session_state.get("analysis_start", float(st.session_state.normalized["Time"].min()))
        end_time = st.session_state.get("analysis_end", float(st.session_state.normalized["Time"].max()))

        if wells:
            column = "OD600_normalized"
            results = {}
            rows = []
            for well in wells:
                frame = st.session_state.normalized[
                    st.session_state.normalized["Well"].eq(well)
                ].sort_values("Time")
                result = analyze_growth_curve(
                    frame["Time"].to_numpy(),
                    frame[column].to_numpy(),
                    float(start_time),
                    float(end_time),
                )
                results[well] = result
                meta = metadata.set_index("Well").loc[well].to_dict()
                rows.append({
                    "Well": well,
                    "Strain": meta.get("strain", ""),
                    "Genotype": meta.get("genotype", ""),
                    "Phage": meta.get("phage", ""),
                    "Biological replicate": meta.get("biological_replicate", ""),
                    "Technical replicate": meta.get("technical_replicate", ""),
                    "Maximum": result.maximum_value,
                    "Time to maximum": result.maximum_time,
                    "Minimum": result.minimum_value,
                    "Time to minimum": result.minimum_time,
                    "Maximum μ": result.maximum_mu,
                    "AUC": result.auc,
                    "Net change": result.net_change,
                    "Peak-to-minimum drop": result.peak_to_minimum_drop,
                })

            fig = create_curve_figure(
                st.session_state.normalized,
                metadata,
                wells,
                "normalized",
                float(start_time),
                float(end_time),
                results,
                st.session_state.corrections,
            )
            st.plotly_chart(fig, use_container_width=True)

            individual = pd.DataFrame(rows)
            st.subheader("Individual well results")
            st.dataframe(individual, use_container_width=True)

            st.subheader("Group summary (mean ± standard deviation)")
            group_columns = ["Strain", "Genotype", "Phage"]
            metric_columns = [
                "Maximum", "Minimum", "Maximum μ", "AUC",
                "Net change", "Peak-to-minimum drop",
            ]
            if not individual.empty:
                summary_rows = []
                for keys, frame in individual.groupby(
                    group_columns,
                    dropna=False,
                ):
                    row = dict(zip(group_columns, keys))
                    row["Number of wells"] = len(frame)
                    row["Number of biological replicates"] = frame["Biological replicate"].replace("", pd.NA).nunique()
                    for metric in metric_columns:
                        values = frame[metric].dropna()
                        row[f"{metric} mean"] = float(values.mean()) if not values.empty else None
                        row[f"{metric} SD"] = float(values.std(ddof=1)) if len(values) > 1 else None
                    summary_rows.append(row)
                st.session_state.group_summary = pd.DataFrame(summary_rows)
                st.dataframe(st.session_state.group_summary, use_container_width=True)
        else:
            st.info("No wells match the selected filters.")


with tab_export:
    if st.session_state.normalized is None:
        st.info("Complete preprocessing before exporting.")
    else:
        st.subheader("Export analysis")
        start_time = st.session_state.get("analysis_start", float(st.session_state.normalized["Time"].min()))
        end_time = st.session_state.get("analysis_end", float(st.session_state.normalized["Time"].max()))
        metadata = st.session_state.metadata
        sample_wells = metadata[metadata["role"].str.lower().eq("sample")]["Well"].tolist()

        well_rows = []
        results = {}
        column = "OD600_normalized"
        for well in sample_wells:
            frame = st.session_state.normalized[
                st.session_state.normalized["Well"].eq(well)
            ].sort_values("Time")
            result = analyze_growth_curve(
                frame["Time"].to_numpy(),
                frame[column].to_numpy(),
                float(start_time),
                float(end_time),
            )
            results[well] = result
            meta = metadata.set_index("Well").loc[well].to_dict()
            correction_status = {}
            for feature in ("maximum", "minimum"):
                correction_status[feature] = "Manual" if (well, feature) in st.session_state.corrections else "Automatic"
            well_rows.append({
                "Well": well,
                "Strain": meta.get("strain", ""),
                "Genotype": meta.get("genotype", ""),
                "Phage": meta.get("phage", ""),
                "Maximum relative OD": result.maximum_value,
                "Time to maximum": result.maximum_time,
                "Minimum relative OD": result.minimum_value,
                "Time to minimum": result.minimum_time,
                "Maximum μ": result.maximum_mu,
                "Maximum μ start": result.maximum_mu_start,
                "Maximum μ end": result.maximum_mu_end,
                "AUC": result.auc,
                "Net change": result.net_change,
                "Peak-to-minimum drop": result.peak_to_minimum_drop,
                "Maximum status": correction_status["maximum"],
                "Minimum status": correction_status["minimum"],
            })
        well_results = pd.DataFrame(well_rows)
        group_summary = st.session_state.get("group_summary", pd.DataFrame())

        manual_edits = pd.DataFrame(
            list(st.session_state.corrections.values())
        ) if st.session_state.corrections else pd.DataFrame(
            columns=[
                "Well", "Feature", "Automatic time", "Automatic value",
                "Manual time", "Manual value", "Normalization",
                "Analysis start", "Analysis end", "Status",
            ]
        )
        settings = pd.DataFrame([{
            "Normalization method": st.session_state.normalization_method,
            "Baseline time (h)": st.session_state.baseline_time,
            "Analysis start (h)": float(start_time),
            "Analysis end (h)": float(end_time),
            "Source": st.session_state.active_file,
        }])

        processed_csv, results_csv = export_csv(
            st.session_state.normalized,
            well_results,
        )
        st.download_button(
            "Download processed measurements CSV",
            processed_csv,
            file_name="processed_measurements.csv",
            mime="text/csv",
        )
        st.download_button(
            "Download well results CSV",
            results_csv,
            file_name="well_results.csv",
            mime="text/csv",
        )

        try:
            workbook = export_excel(
                st.session_state.raw_wide,
                metadata,
                st.session_state.blank_summary if st.session_state.blank_summary is not None else pd.DataFrame(),
                st.session_state.processed,
                st.session_state.normalized,
                well_results,
                group_summary,
                manual_edits,
                settings,
            )
            st.download_button(
                "Download Excel workbook",
                workbook,
                file_name="growth_assay_analysis.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        except Exception as exc:
            st.error(f"Could not build Excel workbook: {exc}")

        fig = create_curve_figure(
            st.session_state.normalized,
            metadata,
            sample_wells,
            "normalized",
            float(start_time),
            float(end_time),
            results,
            st.session_state.corrections,
        )
        st.plotly_chart(fig, use_container_width=True)
        try:
            png = export_figure_png(fig)
            st.download_button(
                "Download figure PNG",
                png,
                file_name="growth_curves.png",
                mime="image/png",
            )
        except RuntimeError as exc:
            st.info(str(exc))
