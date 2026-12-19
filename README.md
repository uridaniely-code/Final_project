# Phage–Bacteria Growth Assay Analyzer

> **Project brief for implementation:** Build a local Python application for importing, processing, visualizing, and analyzing bacterial growth assays measured as OD₆₀₀ time series in 96-well plates. The application should automatically suggest meaningful curve features, while letting the researcher inspect and correct those suggestions directly on the graph.

## Project context

This is a final project for **Programming in Python with AI**. It is based on growth-assay analysis in this folder: plate-reader measurements, existing analysis spreadsheets, and plots comparing bacterial strains and conditions. The current experiments include wild-type (WT) and mutant bacteria, phage-present and phage-absent conditions, and strains such as OPF107, OPF118, and OPF120.

The app should be useful for these experiments without being hard-coded to their exact strain names, plate layout, or workbook filenames. A user should be able to analyze a new compatible experiment by uploading its data and describing the plate layout.

## Goal

Create a clear, reproducible workflow that takes raw plate-reader OD₆₀₀ readings to:

1. Import and inspect the measurements.
2. Correct readings using blank wells.
3. Normalize measurements to the selected time-zero baseline.
4. Detect and summarize growth-curve features automatically.
5. Let the user correct feature locations on an interactive graph.
6. Compare biological groups and export processed data, measurements, and figures.

The app is a scientific analysis aid, not a black-box classifier. It must show how each value was calculated and preserve the original measurements.

## Intended users

Researchers or students analyzing bacterial growth and phage infection assays who need to:

- Process OD₆₀₀ data from a 96-well plate reader.
- Compare bacterial strains or genotypes, phage conditions, and biological replicates.
- Review unusual growth, inhibition, or lysis-like patterns.
- Inspect and correct automated curve-feature detection.
- Save results in formats suitable for further analysis and reporting.

## Core workflow and requirements

### 1. Import and validate data

- Accept plate-reader data from Excel (`.xlsx`) and CSV files.
- Support common 96-well layouts (A1–H12) and time-series tables. Show a preview and ask the user to confirm or map columns when the format is ambiguous.
- Accept elapsed time as numeric values with units, or parse a time column when units are provided.
- Allow the user to assign each well its sample metadata, including:
  - Strain / bacterial isolate.
  - Genotype or group (for example, WT or mutant).
  - Phage condition (for example, present or absent).
  - Replicate identifier and replicate type (biological or technical, if known).
  - Well role: sample, blank, or unused.
- Make it possible to define or edit this metadata in the app rather than requiring a specially named workbook.
- Validate missing or duplicate time points, non-numeric readings, missing well assignments, and missing blank or baseline data. Give a clear, actionable error or warning instead of silently dropping data.
- Keep imported raw values unchanged and available for review.

### 2. Blank correction

- Calculate the blank correction at each time point from the blank wells selected by the user:

  `blank-corrected OD(t) = sample OD(t) - mean(blank OD at t)`

- Show which wells were used as blanks and the blank mean over time.
- Allow the user to select blank wells and recalculate.
- Do not silently clamp negative corrected values to zero. Preserve them in the processed data, explain what they mean for downstream calculations, and flag metrics that are not valid for those values.
- If blanks are not available or cannot be matched to the time points, explain that blank correction cannot be completed and let the user resolve the input.

### 3. Time-zero normalization

- Let the user select the time-zero measurement (normally the first valid measurement) for each well.
- Provide clearly labeled normalization choices, because “normalize to time zero” can mean different operations:
  - **Baseline subtraction (default):** `normalized OD(t) = blank-corrected OD(t) - blank-corrected OD(t0)`.
  - **Relative to baseline (optional):** `normalized OD(t) = blank-corrected OD(t) / blank-corrected OD(t0)`, only when the baseline is valid and non-zero.
- Display the chosen method, time-zero point, and equations in the interface and in exported results.
- Do not mix normalized and unnormalized values in calculations or label a normalized value as raw OD₆₀₀.
- Allow the user to inspect blank-corrected and normalized curves separately.

### 4. Automatic curve analysis

Analyze each sample well first, then summarize replicate groups. Automatically suggest the following features where the data support them:

- **Maximum OD₆₀₀** and its time.
- **Minimum OD₆₀₀** and its time, with the analysis interval and whether it is the overall minimum or a post-peak minimum made explicit.
- **Maximum growth rate** and the time interval where it occurs. Calculate rate from the slope of OD₆₀₀ against elapsed time, and state whether it is a point-to-point or smoothed estimate.
- **Time to maximum growth rate**.
- **Area under the curve (AUC)** over a user-visible selected interval.
- **Net change** between the selected start and end points.
- **Peak-to-minimum drop** and its interval, when a post-peak decline is detected.

These are proposed initial metrics; keep definitions visible and easy to change as the project's assay-specific analysis is finalized. Do not infer infection, lysis, or a biological mechanism from a curve feature alone.

For each automatically detected feature:

- Show the detected point or interval on the growth curve.
- Explain the detection rule and the data points used.
- Flag ambiguous or low-confidence detections; do not imply that every curve has a meaningful peak, minimum, or lysis event.
- Recalculate dependent metrics whenever the user changes a relevant point or interval.

### 5. Interactive graph review and manual correction

This is a central feature of the application.

- Plot OD₆₀₀ against elapsed time with interactive zoom, pan, hover values, and group selection.
- Show individual replicate curves as well as a group summary. If displaying a mean and variability band, identify the statistic used (for example, mean ± standard deviation) and the number of replicates.
- Distinguish groups with a readable legend and stable colors. Support filtering and comparing strains, WT/mutant groups, and phage conditions.
- Show automatically detected points/intervals as editable markers on the graph (for example, peak, minimum, growth-rate interval, or analysis-window boundaries).
- Let the user drag a marker to a valid time point, or otherwise select its replacement point directly on the graph. Clearly show the currently selected point and its OD₆₀₀/time values.
- Update the relevant reported metrics and graph immediately after an edit.
- Provide **undo/reset to automatic detection** and visibly distinguish manually adjusted results from automatic results.
- Keep manual edits separate from raw data. Save edits with the sample/well identity, feature name, selected time point, and normalization settings so results can be reproduced.
- If a feature is not biologically or mathematically defined for the selected curve, disable or explain the edit rather than producing a misleading value.

### 6. Results and export

- Present a results table with one row per sample well and a separate replicate/group summary.
- Include sample metadata, analysis settings, metric values, units, and whether each value was automatic or manually adjusted.
- Export processed data and results to CSV and Excel.
- Export plots as PNG and provide a publication/report-friendly figure with labeled axes, units, legends, and replicate information.
- Include raw readings, blank values, blank-corrected values, normalized values, and feature annotations in exports where applicable.
- Ensure that exported values match the settings currently shown in the app.

## User experience

Organize the app into a straightforward sequence:

1. **Upload data**
2. **Map wells and metadata**
3. **Choose blanks and normalization**
4. **Review curves and detected features**
5. **Compare groups**
6. **Export results**

Show the active file, selected samples/groups, blank wells, normalization method, and analysis interval at all times. Use plain-language validation messages and avoid requiring users to edit Python code to change a plate layout or correct a marker.

## Suggested implementation

Use Python and a lightweight local web app so the project is easy to run and demonstrate:

- **Streamlit** for the user interface.
- **Pandas** and **NumPy** for importing and transforming data.
- **Plotly** for interactive growth curves and editable feature markers.
- **SciPy**, only where needed, for numerical integration or optional smoothing.
- **openpyxl** for Excel support when required by the chosen Pandas engine.

Keep the processing and metric calculations in testable Python functions separate from the UI. Prefer deterministic calculations with documented parameters over opaque AI-generated measurements. No external API or cloud service should be required for the core analysis.

## Scientific and data-integrity principles

- Never overwrite or modify raw input data.
- Make blank selection, baseline selection, normalization, smoothing, and analysis intervals visible and reproducible.
- State the units of time and the units/interpretation of every metric.
- Do not calculate a relative-to-baseline value when its denominator is zero or invalid.
- Avoid claiming that OD₆₀₀ alone measures viable cell number or proves phage lysis.
- Treat technical and biological replicates distinctly when the metadata provides that information.
- Show individual data alongside summaries so that replicate variation and outliers are not hidden.
- Record user corrections and settings in exported outputs.

## Minimum viable version

The first working version should:

1. Load a compatible plate-reader Excel or CSV time series.
2. Let the user assign wells as samples or blanks and enter basic group metadata.
3. Blank-correct and apply one clearly identified time-zero normalization method.
4. Plot individual curves and identify peak, minimum, and maximum-slope features automatically.
5. Allow the user to correct at least the peak and minimum by moving their markers on the graph.
6. Recalculate affected metrics and export a results table and figure.

Additional comparison tools, metric choices, and formatting can follow once this workflow is reliable.

## Acceptance criteria

The project is complete when a user can:

- Run the app locally using the documented setup instructions.
- Load an example assay without changing source code.
- Verify the raw data, well assignments, blank correction, and selected normalization.
- See automatic feature suggestions on the correct curves.
- Move a feature marker and see its displayed time/value and dependent results update.
- Reset a manual adjustment to the automatic result.
- Export processed data and a results table that preserve the chosen settings and manual edits.

Calculations should have focused tests for blank subtraction, both normalization options, time-aware slope/AUC calculations, invalid baselines, and manual feature-point updates. Include a small, non-sensitive example dataset or clear instructions for preparing one so the app can be demonstrated without relying on the full research folder.

## Setup and running

The implementation should replace this section with the exact commands once the application structure is created. For example:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Document supported input layouts, the meaning of each metric, and any known limitations alongside the final run instructions.
