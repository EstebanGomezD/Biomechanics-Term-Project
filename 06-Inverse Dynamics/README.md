# 06 Inverse Dynamics

NTUST Biomechanics Term Project. This package reproduces bilateral sagittal joint reaction forces and net moments for a 77 kg participant squatting with a 20 kg barbell and then with 50 kg including plates. It uses the 748 frames in the 11 selected 30 fps repetition windows and the revised Chapter 04 angles.

## Run the calculation

Extract the ZIP and open a terminal in the extracted folder. The scripts were verified with Python 3.12 and the dependencies below.

```text
python -m pip install -r requirements.txt
python inverse_dynamics.py
python plot_kinetics.py
```

The package includes the input CSVs, so the calculations run without the original videos or pose model. Use `python inverse_dynamics.py --help` and `python plot_kinetics.py --help` for alternative input and output directories.

## Input provenance

| File in `inputs/` | Source |
| --- | --- |
| `04_Angular_Kinematics.csv` | Chapter 04 reproducibility package, updated with reviewed 50 kg hip, knee and trunk inputs |
| `Landmark_and_Trunk_Handoff.csv` | Chapter 05 package, `Data/`. Projected joint landmarks and trunk check |
| `Barbell_Trajectory.csv` | Chapter 05 package, `Data/`. Filtered bar midpoint and tracking geometry |
| `Video_Scale.csv` | Chapter 05 package, `Data/`. Nominal and sensitivity scales |
| `Model_Parameters.csv` | Chapter 05 package, `Data/`. Masses, dimensions, centres of mass and inertial parameters |

The frame keys are `video`, `condition`, `repetition` and `frame_index`. `barbell_only` corresponds to `barra_sola` and `barbell_plus_plates` to `barra_con_discos`. Frame indices are zero-based on the original video. Time is in physical seconds for differentiation. The percentage is relative to each complete original repetition window.

## Calculation

- Use Chapter 04 absolute angular fits and their analytic angular derivatives. Reconstruct each rigid link from the moving ankle and add the ankle translation to the segment COM accelerations.
- Use the Chapter 05 4 Hz filtered ankle and bar midpoint. The nominal case obtains the position and second derivative from a local cubic over 13 samples at 30 fps. Include body and bar gravity as well as bar acceleration.
- Solve top-down. The hip cut includes HAT and bar. The knee cut adds the thighs and the ankle cut adds the shanks. X is posterior and Y is up. Positive moment is counterclockwise. The reaction and net moment act from the distal side on the proximal side. The resultants apply to both legs under the symmetry assumption. The 2.233 kg foot pair is outside the ankle cut.
- Retain the 748 rows for traceability. Use 418 rows for the nominal peak comparison by removing the nine source filter-edge frames plus six additional frames at either end. The extra margin keeps the full centred differentiation window within the source interior. The median curves and interquartile bands share the 26–74% interval across all repetitions.
- The sensitivity cases vary scale and plate thickness jointly, offset the 50 kg trunk angle by ±3.6°, vary the differentiation and edge treatment, fix the ankle for comparison, or use pooled projected thigh and shank lengths. The length sensitivity recalculates link inertia. The geometry sensitivity recalculates the projected bar midpoint and filtering for both recordings.

## Results

| File in `results/` | Content |
| --- | --- |
| `06_Frame_Kinetics.csv` | Nominal forces, moments, positions, accelerations and `use_for_peaks` by frame |
| `06_Repetition_Peaks.csv` | Peaks and their times for each joint, trial and calculation scenario. `signed_peak_moment_Nm` is the signed value at the largest absolute moment |
| `06_Condition_Summary.csv` | Median of repetition peaks and interquartile ranges for both loads and each scenario |
| `06_Condition_Curves.csv` | Pointwise median and interquartile band on the common interior phase grid. Covers horizontal, vertical and resultant forces and net moments |
| `06_Worked_Example.csv` | Force, moment-arm and spin terms in the 50 kg repetition 3 at the lowest estimated bar position |
| `06_Numerical_Checks.json` | Chapter 05 static benchmark, 0.10 m bar-offset sign check and maximum dynamic free-body residuals |
| `06_Joint_Reaction_Curves.png` | Signed horizontal and vertical force curves |
| `06_Net_Moment_Curves.png` | Signed net joint moment curves |
| `06_Knee_Free_Body.png` | Knee free-body diagram for the worked frame |

These estimates use a stature-based image scale, nominal anthropometry and a reconstructed bar path. A bilateral symmetry assumption supports the use of the left-side motion for both legs. The static and free-body tests verify the numerical equations. Experimental validation of the forces and moments would require independent measurements.
