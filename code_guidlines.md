# Phage–Bacteria Growth Assay Analyzer

## Project Overview

A local Python application for importing, processing, visualizing, and analyzing bacterial growth assays measured as OD₆₀₀ time series in 96-well plates.

The application is designed to analyze bacterial growth and phage infection experiments, including comparisons between wild-type (WT) and mutant bacteria, phage-present and phage-absent conditions, and different bacterial strains such as OPF107, OPF118, and OPF120.

The application should be adaptable to new experiments without being hard-coded to specific strain names, plate layouts, or workbook filenames.

It should serve as a scientific analysis tool rather than a black-box classifier. Automated calculations must be transparent, reproducible, and open to manual inspection and correction.

## Project Goals

The application should provide a complete workflow that allows a researcher to:

1. Paste raw plate-reader CSV data into the application.
2. Inspect and validate the measurements.
3. Assign metadata to individual wells.
4. Correct measurements using blank wells.
5. Normalize measurements relative to their time-zero baseline.
6. Automatically detect and calculate growth-curve features.
7. Inspect and correct detected features directly on interactive graphs.
8. Compare bacterial strains, genotypes, phage conditions, and replicates.
9. Export processed measurements, analysis results, and figures.

The application should prioritize scientific accuracy, usability, reproducibility, and modular code.

---

# 1. Input Data and Validation

## 1.1 Input format

The MVP should accept CSV data pasted directly into a text area within the application.

The researcher should not need to upload a file or modify the source code to import an experiment.

The expected input format is **wide format**, with:
- One row per time point.
- One column containing elapsed time.
- One column per well (A1–H12).
- One measurement per well at each time point.

Example:

| Time (h) | A1 | A2 | A3 | A4 | ... |
|---:|---:|---:|---:|---:|---|
| 0.00 | 0.05 | 0.06 | 0.05 | 0.04 | ... |
| 0.45 | 0.08 | 0.09 | 0.07 | 0.05 | ... |
| 0.90 | 0.15 | 0.16 | 0.13 | 0.06 | ... |
| 1.35 | 0.28 | 0.30 | 0.24 | 0.07 | ... |

The application should:
- Parse comma-separated values.
- Recognize common well identifiers (A1–H12).
- Allow the user to identify the time column if it is not automatically recognized.
- Allow the user to specify the time unit (seconds, minutes, or hours).
- Convert elapsed time internally to hours.
- Display a preview before processing.
- Detect malformed rows, non-numeric measurements, missing values, duplicate time points, and invalid well identifiers.

The application should not silently discard problematic measurements.

It should provide clear validation messages explaining what needs to be corrected.

The initial implementation should focus on one plate-reader dataset at a time. Multiple independent experiments can be analyzed in separate sessions.

Excel import may be added in a later version.

## 1.2 Internal data structure

Regardless of the original input, the application should convert measurements into a standardized internal long-format Pandas DataFrame.

Required columns:

| Column | Description |
|---|---|
| Time | Elapsed time in hours |
| Well | Well identifier |
| OD600_raw | Original imported measurement |
| OD600_blank_corrected | Blank-corrected measurement |
| OD600_normalized | Normalized measurement |

Sample metadata should be stored separately and linked to measurements through the well identifier.

This separation is important: raw measurements must never be modified by subsequent calculations.

## 1.3 Well metadata

Allow the researcher to assign metadata to individual wells through the interface.

Each well should have:

- Strain / bacterial isolate.
- Genotype or group (e.g., WT or mutant).
- Phage condition (present or absent).
- Biological replicate identifier, if applicable.
- Technical replicate identifier, if applicable.
- Replicate type (biological or technical, if known).
- Well role:
  - Sample.
  - Blank.
  - Unused.

Metadata should be editable at any time.

The application should support assigning metadata to multiple wells simultaneously to make plate annotation efficient.

It should not require predefined strain names or a fixed experimental design.

---

# 2. Blank Correction

Blank correction should be performed independently at every time point.

For each time point:

**Blank-corrected OD:**

OD_corrected(t) = OD_sample(t) - mean(OD_blank(t))

The blank mean should be calculated from all valid blank wells selected by the researcher.

The application should:

- Display the selected blank wells.
- Plot the mean blank OD over time.
- Display the number of blank measurements contributing to each time point.
- Allow the user to add or remove blank wells.
- Recalculate all dependent measurements when blank selection changes.
- Flag missing or incomplete blank measurements.

Missing blank values should not be silently interpolated or extrapolated.

Negative blank-corrected values must be preserved. They should not be automatically converted to zero.

The application should flag negative measurements and prevent calculations that mathematically require positive OD values.

If no suitable blank wells are available, the application should explain that blank correction cannot be performed and allow the researcher to resolve the issue.

---

# 3. Time-Zero Normalization

The default normalization method should be **relative to the blank-corrected time-zero measurement**.

For each sample well:

OD_relative(t) = OD_corrected(t) / OD_corrected(t0)

Where:
- OD_corrected(t) is the blank-corrected OD at time t.
- OD_corrected(t0) is the blank-corrected OD at the selected baseline time point.

The expected value at time zero is 1.

This representation allows direct comparison of relative growth trajectories between wells with different initial OD measurements.

## 3.1 Normalization settings

Allow the researcher to:

- Select the time-zero measurement.
- Use the first valid measurement by default.
- Select another available time point if necessary.
- Inspect blank-corrected and normalized curves separately.

The application should display the selected baseline and the normalization equation.

Relative normalization is mathematically valid only when the baseline is positive and non-zero.

If the baseline is zero, negative, or otherwise invalid, the application must flag the well and prevent relative normalization for that well.

Do not silently substitute another baseline.

## 3.2 Optional alternative normalization

Include baseline subtraction as an optional alternative:

OD_subtracted(t) = OD_corrected(t) - OD_corrected(t0)

The application must clearly distinguish this representation from relative normalization.

The user should always be able to identify which normalization method is currently active.

All dependent calculations and exported results must reflect the selected method.

---

# 4. Automatic Growth-Curve Analysis

The application should analyze individual sample wells first and subsequently summarize replicate groups.

All automatically detected features should be visible on the corresponding growth curve.

The application should display the calculation method, the selected data points, and the time interval used for each metric.

## 4.1 Initial growth-curve features

The initial feature set should include:

| Feature | Definition |
|---|---|
| Maximum relative OD | Maximum value of the normalized curve within the selected analysis interval |
| Time to maximum OD | Time point at which maximum relative OD occurs |
| Minimum relative OD | Minimum value of the normalized curve within the selected interval |
| Time to minimum OD | Time point at which minimum relative OD occurs |
| Maximum specific growth rate (μ) | Maximum valid slope of ln(OD) against elapsed time |
| Time to maximum μ | Time interval in which maximum specific growth rate occurs |
| AUC | Area under the selected growth curve over the selected interval |
| Net change | Difference between the normalized values at the selected start and end points |
| Peak-to-minimum drop | Difference between maximum relative OD and the minimum relative OD following the peak |

These definitions should be modular and easy to modify as the experimental analysis develops.

## 4.2 Specific growth rate (μ)

The eventual objective is to calculate the conventional specific growth rate rather than the absolute increase in OD per unit time.

The specific growth rate is defined as:

μ = d(ln(OD))/dt

For discrete measurements, calculate the point-to-point estimate:

μᵢ = [ln(ODᵢ₊₁) - ln(ODᵢ)] / [tᵢ₊₁ - tᵢ]

Units: h⁻¹.

The application should:

- Calculate μ only where both OD measurements are positive and valid.
- Use elapsed time in hours.
- Display the time interval associated with each estimate.
- Identify the maximum valid μ and its corresponding interval.
- Display the maximum μ on the growth curve.
- Distinguish between point-to-point and optional smoothed estimates.

The initial implementation should use point-to-point estimates without smoothing.

Smoothing and alternative growth-rate estimation methods can be added later.

The application should not confuse absolute OD increase per hour with specific growth rate.

## 4.3 Maximum and minimum detection

For the initial implementation:

- Maximum OD is the global maximum within the selected analysis interval.
- Minimum OD is the global minimum within the selected analysis interval.
- Post-peak minimum is the global minimum after the detected maximum.
- Peak-to-minimum drop is calculated using the maximum and post-peak minimum.

The application should explicitly distinguish an overall minimum from a post-peak minimum.

It should not automatically interpret every maximum followed by a decrease as a phage-induced lysis event.

A curve feature alone cannot establish a biological mechanism.

Ambiguous detections should be flagged rather than presented as definitive biological events.

## 4.4 AUC and net change

AUC should initially be calculated using the trapezoidal integration method:

AUC = Σ [(ODᵢ + ODᵢ₊₁) / 2] × (tᵢ₊₁ - tᵢ)

The user should be able to select the analysis start and end times.

The application must display the selected interval and the data representation used for integration.

Net change should be calculated as:

Net change = OD_normalized(end) - OD_normalized(start)

Units: dimensionless for relative normalization.

The application should clearly distinguish these metrics from calculations performed on blank-corrected OD.

## 4.5 Analysis intervals

Provide a user-visible global analysis interval.

The user should be able to select its start and end times.

All applicable features should be recalculated when this interval changes.

Feature-specific intervals should also be supported when necessary, particularly for post-peak minimum detection.

The selected interval should be visible on the graph and included in exported results.

---

# 5. Interactive Growth-Curve Visualization

Interactive graph review is one of the central features of the application.

Use Plotly to display growth curves with:

- Time on the x-axis (hours).
- OD₆₀₀ or the selected normalized representation on the y-axis.
- Interactive zooming and panning.
- Hover information showing time and measurement values.
- Readable legends.
- Stable colors for experimental groups.
- Individual replicate curves.
- Group mean and variability bands.

Group summaries should identify the statistic used, such as mean ± standard deviation, and the number of contributing wells at each time point.

Individual measurements must remain accessible even when group summaries are displayed.

## 5.1 Curve selection and comparison

Allow the user to:

- Select one or more strains.
- Filter by genotype.
- Filter by phage condition.
- Select individual wells or replicate groups.
- Display multiple groups simultaneously.
- Hide or show individual curves.
- Compare blank-corrected and normalized measurements.

The application should use consistent colors for the same groups throughout the session.

## 5.2 Automatic feature annotations

Display detected features directly on the relevant curves.

Examples include:

- Maximum relative OD.
- Minimum relative OD.
- Maximum μ interval.
- Post-peak minimum.
- Analysis-window boundaries.

Markers should be visually distinguishable from the underlying measurements.

Selecting a feature should display its value, time point, and calculation method.

## 5.3 Manual feature correction

The user must be able to correct automatically detected feature locations directly through the graph.

For the MVP, implement click-to-correct functionality rather than drag-and-drop markers.

Workflow:

1. The user selects a feature, such as maximum OD.
2. The application highlights the currently detected point.
3. The user clicks another measured point on the curve.
4. The application assigns that time point as the new feature location.
5. The relevant metrics are recalculated immediately.
6. The graph and results table update.

Manual selections must correspond to actual measured time points.

The application should support at least manual correction of maximum and minimum OD in the MVP.

Other features can support manual correction in subsequent versions.

## 5.4 Manual correction records

Manual edits must be stored separately from raw measurements.

For every correction, record:

- Well identifier.
- Feature name.
- Original automatically detected time point.
- Original automatically detected value.
- Manually selected time point.
- Manually selected value.
- Normalization method.
- Analysis interval.
- Correction status (automatic or manual).

The interface should visibly distinguish manually adjusted features from automatically detected ones.

Provide:
- Reset to automatic detection.
- Undo the latest correction.
- A way to review all manual corrections.

Corrections should persist during the session and be included in exported results.

The application should also support exporting and reimporting correction records so that an analysis can be reproduced.

---

# 6. Replicate and Group Analysis

The application should distinguish biological and technical replicates whenever this information is available.

The intended metadata hierarchy is:

Strain → Genotype → Phage condition → Biological replicate → Technical replicate.

For the MVP:

- Display individual well curves.
- Calculate group means.
- Display standard deviation.
- Report the number of contributing wells at each time point.
- Preserve individual measurements alongside group summaries.

Technical replicates must not be treated as independent biological replicates.

If technical and biological replicate identifiers are available, the application should display this distinction and avoid presenting a pooled technical-replicate count as the number of independent biological replicates.

Hierarchical averaging and more advanced statistical comparisons can be implemented in a later version.

---

# 7. Results and Export

Present two main results tables.

## 7.1 Individual well results

One row per sample well.

Include:

- Well identifier.
- Strain.
- Genotype.
- Phage condition.
- Replicate identifiers and types.
- Maximum relative OD and its time.
- Minimum relative OD and its time.
- Maximum μ and its interval.
- Time to maximum μ.
- AUC.
- Net change.
- Peak-to-minimum drop.
- Analysis settings.
- Automatic/manual status of each feature.

## 7.2 Group summary

Summarize the selected experimental groups.

Include:

- Group identifiers.
- Number of wells.
- Number of biological replicates, when known.
- Mean and standard deviation of relevant metrics.
- Relevant replicate information.

## 7.3 Export formats

Support:

- CSV for processed measurements and results.
- Excel for a complete analysis workbook.
- PNG for individual and comparison plots.

The exported Excel workbook should contain separate worksheets:

| Worksheet | Contents |
|---|---|
| Raw Data | Original imported measurements |
| Plate Metadata | Well assignments and sample descriptions |
| Blank Correction | Blank means and blank-corrected OD |
| Normalized Data | Normalized measurements |
| Well Results | Individual well metrics |
| Group Summary | Group-level statistics |
| Manual Edits | Automatic and manually selected features |
| Analysis Settings | Normalization, intervals and other parameters |

Exported figures should have:

- Clearly labeled axes.
- Units.
- Readable legends.
- Group identification.
- Replicate information.
- Appropriate figure dimensions.

Exports must always reflect the settings and manual corrections currently displayed in the application.

Raw measurements must be included unchanged.

---

# 8. User Interface and Workflow

Organize the application into a straightforward sequence:

1. **Paste data:** Paste CSV measurements and inspect the imported table.
2. **Assign wells:** Define sample, blank, and unused wells; enter experimental metadata.
3. **Preprocess:** Select blank wells and normalization settings.
4. **Analyze:** Automatically calculate growth-curve features.
5. **Review:** Inspect individual curves and manually correct feature locations.
6. **Compare:** Compare strains, genotypes, phage conditions, and replicates.
7. **Export:** Download processed measurements, results, and figures.

The interface should always make the following information accessible:

- Active dataset.
- Selected wells and groups.
- Blank wells.
- Normalization method.
- Selected baseline.
- Analysis interval.
- Current curve representation.
- Manual corrections.

Use clear labels and plain-language validation messages.

The application should not require the user to edit Python code to modify experimental metadata, plate assignments, or feature locations.

---

# 9. Technical Architecture

Use Python and Streamlit to build a lightweight local web application.

No external API or cloud service should be required for core functionality.

Recommended libraries:

| Library | Purpose |
|---|---|
| Streamlit | User interface |
| Pandas | Data handling and transformation |
| NumPy | Numerical calculations |
| Plotly | Interactive growth curves |
| SciPy | Numerical integration and optional smoothing |
| openpyxl | Excel export support |

## 9.1 Code organization

Keep scientific calculations separate from the user interface.

Recommended project structure:

```text
phage-growth-analyzer/
│
├── app.py
│
├── src/
│   ├── data_import.py
│   ├── preprocessing.py
│   ├── curve_analysis.py
│   ├── visualization.py
│   ├── corrections.py
│   └── export.py
│
├── tests/
│   ├── test_import.py
│   ├── test_preprocessing.py
│   ├── test_curve_analysis.py
│   └── test_corrections.py
│
├── examples/
│   └── example_assay.csv
│
├── requirements.txt
│
├── README.md
│
└── SPECIFICATION.md
```

Responsibilities:

- `app.py`: Main Streamlit interface and workflow.
- `data_import.py`: CSV parsing, validation, and internal data conversion.
- `preprocessing.py`: Blank correction and normalization.
- `curve_analysis.py`: Feature detection, growth-rate calculations, and AUC.
- `visualization.py`: Plotly figures and feature annotations.
- `corrections.py`: Manual feature selection, undo, and reset.
- `export.py`: CSV, Excel, and PNG export.

All scientific calculations should be implemented as independent, testable Python functions.

For example:

```python
results = analyze_growth_curve(
    time=times,
    od=normalized_od,
    start_time=0,
    end_time=24
)
```

The function should return structured results containing metric values, corresponding time points or intervals, and relevant validity information.

The calculation functions must not depend on Streamlit or Plotly.

Use Streamlit session state to preserve current settings, selections, and manual corrections between application reruns.

---

# 10. Testing and Validation

Scientific calculations must be tested independently of the user interface.

Create synthetic datasets with known expected results.

Include focused tests for:

- CSV parsing and validation.
- Blank subtraction.
- Missing blank measurements.
- Relative-to-baseline normalization.
- Baseline-subtraction normalization.
- Zero and negative baselines.
- Negative blank-corrected measurements.
- Time-aware AUC calculations.
- Specific growth-rate calculations.
- Invalid logarithmic inputs.
- Maximum and minimum detection.
- Post-peak minimum detection.
- Analysis interval changes.
- Manual feature-point corrections.
- Resetting manual corrections to automatic detection.

The example dataset should include:

- At least two bacterial strains.
- WT and mutant groups.
- Phage-present and phage-absent conditions.
- Biological or technical replicates.
- Multiple blank wells.
- A clear growth curve with a peak and subsequent decline.
- A curve without a clear peak.
- A curve with an unusual or invalid baseline.

The example dataset should be small enough to demonstrate the entire application quickly.

All automated calculations should have documented definitions and deterministic results.

---

# 11. Scientific and Data-Integrity Principles

The following principles must be maintained throughout development:

1. Never modify or overwrite raw input measurements.
2. Keep blank correction and normalization as separate, traceable operations.
3. Never mix normalized and unnormalized values without explicitly identifying the representation.
4. Preserve negative blank-corrected measurements.
5. Do not calculate logarithmic growth rates from non-positive OD values.
6. Do not calculate relative-to-baseline values from invalid baselines.
7. Make analysis intervals and calculation parameters visible.
8. Preserve automatic detections alongside manual corrections.
9. Distinguish technical and biological replicates.
10. Show individual measurements alongside group summaries.
11. Do not interpret OD₆₀₀ as a direct measurement of viable cell number.
12. Do not infer phage infection or lysis solely from growth-curve features.
13. Include analysis settings and manual edits in exported results.

---

# 12. Development Priorities

Implement the application incrementally. Do not attempt to generate the entire application in one step.

## Minimum Viable Product (MVP)

The first working version must:

1. Accept pasted CSV data in wide format.
2. Validate and preview the measurements.
3. Allow assignment of wells as samples, blanks, or unused.
4. Allow basic sample metadata assignment.
5. Perform blank correction.
6. Apply relative-to-baseline normalization.
7. Plot individual normalized growth curves.
8. Automatically detect maximum OD, minimum OD, and maximum specific growth rate where mathematically valid.
9. Display the detected features on the graph.
10. Allow click-to-correct of maximum and minimum features.
11. Recalculate affected metrics immediately.
12. Allow resetting corrections to automatic detection.
13. Export individual well results and processed measurements.
14. Export figures as PNG.

## Subsequent improvements

After the MVP is functional and tested, implement:

- Alternative baseline-subtraction normalization.
- Additional growth-curve metrics.
- Group comparison and summary plots.
- More advanced replicate handling.
- Manual correction of additional features.
- Export and reimport of correction records.
- Excel import and comprehensive Excel export.
- Optional smoothing and alternative growth-rate estimation methods.
- More advanced statistical comparisons.
- Drag-and-drop feature editing, if useful.

Do not prioritize additional features over the reliability of the MVP.

---

# 13. Development Instructions for GitHub Copilot

When implementing this project:

- Read both `README.md` and `SPECIFICATION.md` before making changes.
- Follow the modular architecture.
- Implement and test scientific calculation functions before building the complete interface.
- Use clear variable names and document calculation methods.
- Do not hard-code strain names, well assignments, or experimental conditions.
- Do not silently discard invalid measurements.
- Do not introduce unnecessary dependencies.
- Do not rewrite functioning modules when implementing new features unless necessary.
- Preserve existing tests and functionality.
- Run relevant tests after every implementation stage.
- When an implementation decision is ambiguous, explain the alternatives and choose the simplest scientifically valid solution.
- Do not claim that a feature is implemented until it has been tested.

The project should be developed in stages, with each stage functioning and passing its tests before the next one begins.

---

# 14. Setup and Running

The final application should run locally using:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Document the supported CSV format, data-entry procedure, metric definitions, and known limitations.

The application is considered complete when a researcher can paste a compatible dataset, assign the plate layout, process and normalize the measurements, inspect and correct automatically detected features, compare experimental groups, and export a reproducible analysis without modifying the source code.
