# 04 Kinematics and polynomials

This is the revised angular-analysis stage of the NTUST biomechanics squat project. It covers 748 frames at 30 fps across 11 repetitions. The five 50 kg repetitions use the Chapter 05 hip and knee review and its provisional trunk trajectory.

The reported setup is in `inputs/Experimental_Parameters.json`. The participant was 77 kg and the external load was 20 kg with the barbell alone and 50 kg with two 15 kg plates. The reported camera-to-subject distance was 2 m. Metric conversion requires a known length in the plane of motion or a calibrated camera and verified plane geometry.

## Reproduce

From the extracted folder, use Python 3.11 or newer.

```text
python -m pip install -r requirements.txt
python kinematics_polynomial.py
python build_report.py
```

The first script regenerates the CSVs in `results/`. The second regenerates the chapter PDF and a PNG of the knee comparison. Both scripts accept alternative paths with `--help`. The PDF describes this dataset and its quality observations.

## Angular model

The original Chapter 02 landmarks use the Chapter 03 confidence threshold, short-gap rule and two-pass Butterworth filter. The cutoff recheck on those landmarks selected 4 Hz. The revised 50 kg hip and knee have already been filtered at 4 Hz in Chapter 05. The pipeline joins them by video, condition, repetition and frame and checks the times, filter-edge flags and ankle coordinates before fitting.

Coordinates use X to image right and Y upward. Segment orientations are measured counterclockwise from +X for ankle → knee (shank) and knee → hip (thigh). Trunk orientation uses hip → shoulder at 20 kg and the Chapter 05 hip-to-bar estimate at 50 kg. Hip flexion is the wrapped trunk minus thigh angle. Knee flexion is the magnitude of the wrapped shank minus thigh angle. These are projected 2D angles.

For each repetition, set `z = 2*(t - t0)/T - 1` with video time `t`, start time `t0` and elapsed duration `T` in seconds. Evaluate `theta = a0 + a1*z + ... + a4*z**4` in degrees. The time derivatives use the factors `2/T` and `(2/T)**2`. The program tests degrees 3–9 and selects the smallest mean blocked holdout RMSE relative to each curve's range. Knee fitting constrains the polynomial to be nonnegative on the complete window up to floating-point tolerance.

## Files

| File | Content |
| --- | --- |
| `inputs/Landmark_and_Trunk_Handoff.csv` | Exact `Data/Landmark_and_Trunk_Handoff.csv` from `05-2D model.zip`, with reviewed coordinates and trunk orientation |
| `03_Filtered_Coordinates_02_Reference.csv` | Original YOLO reference tracks, 4 Hz filtered points in pixels, confidence and filter flags |
| `04_Angular_Kinematics.csv` | One row per video frame with the pre-fit angle, fitted angle, analytic angular velocity and analytic angular acceleration |
| `04_Polynomial_Coefficients.csv` | One row per angle and repetition, with `t0_video_s`, `duration_s` and power-basis coefficients in ascending order |
| `04_Fit_Metrics.csv` | Curve residuals, observed and fitted extrema, peak timing and signed derivative ranges in the usable interior |
| `04_Cutoff_Recheck.csv` | Chapter 03 cutoff sensitivity applied to the current raw export |
| `04_Degree_Comparison.csv` and `04_Degree_Summary.csv` | Per-curve and pooled candidate degree diagnostics |
| `04_Condition_Summary.csv` and `04_Knee_Flexion_Comparison.png` | Descriptive comparison by condition |

In the frame CSV, `hip_knee_source` and `trunk_angle_source` identify the inputs to each fit. Historical YOLO diagnostics such as the raw knee angle and hip jumps are included for traceability. `*_filter_edge` marks samples near window boundaries and `*_fit_only` marks estimates where a pre-fit angle is missing.

For Chapter 06, use the fitted absolute segment orientations and the corresponding `*_omega_rad_s` and `*_alpha_rad_s2` columns with the Chapter 05 model landmarks, bar trajectory and scale scenarios. The 50 kg hip track and bar-based trunk orientation are estimates, and the hip-flexion trajectory inherits that uncertainty.
