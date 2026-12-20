# Phage-Bacteria Growth Assay Analyzer

A local Streamlit application for importing, validating, blank-correcting, normalizing, analyzing, reviewing, and exporting 96-well OD600 growth assays.

## Setup

From this folder in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit. No external API or cloud service is required.

## Supported input

Use a wide-format CSV or Excel worksheet:

- One row per elapsed time point.
- One `Time` column.
- One column per recognized well from A1 through H12.
- CSV values may be pasted in the app or loaded with the file uploader.
- A common time column name is `Time (h)`. Select the actual time-column name and units in the app.
- Supported time units are seconds, minutes, and hours. Internally, time is converted to hours.

Example:

```csv
Time (h),A1,A2,C1
0,0.050,0.051,0.045
1,0.080,0.082,0.045
```

A demonstration data set is available at [examples/example_assay.csv](./examples/example_assay.csv).

## Workflow

1. Paste CSV or upload CSV/XLSX data and confirm the time column/unit.
2. Assign each well as a sample, blank, or unused in the Wells tab.
3. Select blank wells and a normalization method/baseline time.
4. Review curves and apply peak/minimum corrections by choosing an actual measured point.
5. Reset or undo corrections and compare individual wells or group metadata.
6. Export processed measurements, results, settings, manual edits, and the Plotly figure.

## Processing definitions

- **Blank correction:** `OD_corrected(t) = OD_raw(t) - mean(blank OD(t))`.
- **Baseline subtraction:** `OD_normalized(t) = OD_corrected(t) - OD_corrected(t0)`.
- **Relative normalization:** `OD_normalized(t) = OD_corrected(t) / OD_corrected(t0)`. This is only valid for a positive, non-zero baseline.
- **Maximum/minimum:** Global maximum/minimum within the selected analysis interval.
- **Specific growth rate:** `mu = [ln(OD(t2)) - ln(OD(t1))] / (t2-t1)`, in h^-1, using positive values and elapsed time in hours.
- **AUC:** Trapezoidal area under the selected curve.
- **Net change:** `normalized(end) - normalized(start)`.
- **Peak-to-minimum drop:** Maximum value minus the first post-peak global minimum after the detected maximum.

Negative corrected values are preserved. Relative normalization and logarithmic growth-rate calculations are blocked or flagged where their required values are invalid.

## Scientific limitations

OD600 alone does not directly measure viable cell number. This application does not infer infection or lysis from a curve feature alone. Technical and biological replicates are kept distinct when metadata is supplied. The group summary reports mean +/- sample standard deviation and the number of contributing wells.

## Tests

```powershell
pytest -q
```

Focused tests cover CSV and well validation, blank subtraction, normalization, invalid baselines, AUC, peak/minimum detection, point-to-point growth rate, and invalid logarithmic inputs.

## Export

The Excel workbook contains separate worksheets for raw data, plate metadata, blank correction, normalized data, individual well results, group summaries, manual edits, and analysis settings. CSV exports contain normalized processed measurements and individual results. Plot export requires Kaleido.
