# 04 Kinematics and polynomials

This is the angular-analysis stage of the NTUST biomechanics squat project. It uses the final Chapter 02 YOLO export and the original repetition windows. The included input contains 748 frames at 30 fps in 11 repetitions, with six barbell-only and five barbell-plus-plates repetitions.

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

The latest Chapter 02 landmarks were filtered with the Chapter 03 confidence threshold, short-gap rule and double-pass Butterworth filter. The effective cutoff was rechecked on the latest export and remained 4 Hz. The bundled Chapter 03 filter accepts the rechecked cutoff as an argument.

Coordinates use X to image right and Y upward. Segment orientations are measured counterclockwise from +X for ankle → knee (shank), knee → hip (thigh) and hip → shoulder (trunk). Relative hip flexion is the wrapped trunk orientation minus thigh orientation. Knee flexion is the magnitude of the wrapped shank orientation minus thigh orientation. These are projected 2D angles.

For each repetition, set `z = 2*(t - t0)/T - 1` with video time `t`, start time `t0` and elapsed duration `T` in seconds. Evaluate `theta = a0 + a1*z + ... + a4*z**4` in degrees. The time derivatives use the factors `2/T` and `(2/T)**2`. The program tests degrees 3–9 and selects the smallest mean blocked holdout RMSE relative to each curve's range. Knee fitting constrains the polynomial to be nonnegative on the complete window up to floating-point tolerance.

## Files

| File | Content |
| --- | --- |
| `03_Filtered_Coordinates_02_Reference.csv` | YOLO points, 4 Hz filtered points in pixels, confidence and filter flags |
| `04_Angular_Kinematics.csv` | One row per video frame with the pre-fit angle, fitted angle, analytic angular velocity and analytic angular acceleration |
| `04_Polynomial_Coefficients.csv` | One row per angle and repetition, with `t0_video_s`, `duration_s` and power-basis coefficients in ascending order |
| `04_Fit_Metrics.csv` | Curve residuals, observed and fitted extrema, peak timing and signed derivative ranges in the usable interior |
| `04_Cutoff_Recheck.csv` | Chapter 03 cutoff sensitivity applied to the current raw export |
| `04_Degree_Comparison.csv` and `04_Degree_Summary.csv` | Per-curve and pooled candidate degree diagnostics |
| `04_Condition_Summary.csv` and `04_Knee_Flexion_Comparison.png` | Descriptive comparison by condition |

The angular CSV retains the original video, condition, repetition and frame identifiers. `*_prefit_deg` comes from filtered coordinates. The `knee_yolo_unfiltered_deg` column preserves the raw knee angle from the Chapter 02 export. `*_filter_edge` marks samples near filter boundaries. `*_fit_only` marks polynomial estimates where a pre-fit observation is missing. The loaded shoulder and the raw left-hip jump flags are carried through. The fitted angle, velocity and acceleration columns in radians are available for the later link-segment model.

Loaded shoulder estimates and left-hip jumps limit the anatomical accuracy of these trajectories. The recording scale remains unverified. Use the absolute segment orientations for the link-segment model together with reviewed landmark tracks and metric calibration.
