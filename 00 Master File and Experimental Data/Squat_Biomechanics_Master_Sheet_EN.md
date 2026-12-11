# Squat biomechanics project master sheet

**Project:** Biomechanics Final Project, NTUST  
**Working title in English:** Biomechanical comparison of squats with barbell only and barbell plus plates  
**Version:** 0.1  
**Date:** December 11, 2026  
**Coordination lead:** Esteban Gómez  
**Status:** Videos and a preliminary YOLO extraction are available. Metric calibration, final processing, and dynamics have not yet been finalized.

## 1 Purpose and rules of use

This master sheet brings together the common data and definitions needed to continue the project across chats 00 and 02–07. Each chat must start from this version and return its decisions, results, and pending items for incorporation here.

The sheet distinguishes between observations made in the files, information provided by the user, and proposed approaches. It is not a complete verbatim reproduction of chat 02. The division of work among chats and the definitions that remain open retain their status as proposals.

| Status | Meaning |
| --- | --- |
| Confirmed | Information provided by the user or required by the assignment. |
| Verified in file | Content checked against the assignment, ZIP, or CSV. This does not imply experimental validation of the method. |
| Preliminary | A result or delineation that requires review before the final analysis. |
| Proposed | A convention or working method that still needs to be finalized in the corresponding chat. |
| Pending | Information, a decision, or a verification is missing. |

**Common rules**

- Do not fill in unknown data with assumed values without identifying them and justifying their use.
- Do not present a raw YOLO angle as a filtered result or a model-derived force as a measured force.
- Keep the original data, corrections, and results of each stage separate.
- Record versions, units, parameters, and input files for each result.
- Any change to tracking or calibration must be propagated to all subsequent stages for both conditions.

## 2 Current objective and scope

Compare kinematics and the estimated reaction forces and net joint moments during squats under two external loading conditions.

| Item | Current definition | Status |
| --- | --- | --- |
| Activity | Bilateral squat, descent and ascent | Confirmed |
| Condition A | Barbell only, identifier `barra_sola` | Confirmed and recorded in CSV |
| Condition B | Barbell with plates, identifier `barra_con_discos` | Confirmed and recorded in CSV |
| Delineated repetitions | 6 in A and 5 in B | Verified in CSV, preliminary windows |
| Tracking | YOLO Pose with OpenCV and ONNX Runtime | Verified in ZIP |
| Model requirement | 2D dynamic model with at least three body segments | Confirmed by the assignment |
| Main kinematic results | Knee flexion; hip motion and trunk inclination once shoulder tracking is validated | Scope of work contingent on data quality |
| Kinetic results | Reaction forces and net joint moments from the model | Required; pending |

**The current comparison replaces the initial proposal of no load, light load, and heavy load. Barbell only involves an external load: it must not be labeled as an unweighted squat.** The difference in mass between conditions still needs to be measured or confirmed.

It is not assumed that both recordings have identical squat depth, speed, camera position, or fatigue levels. These differences must be checked and reported. Repetitions from the same participant will not be treated as independent participants.

## 3 Files and traceability

**User's working folder reported in the retrieved context**

`C:\Users\Esteban Gomez\Desktop\NTUST\Biomechanics\Term Project`

| File | Purpose | Status |
| --- | --- | --- |
| `IMG_2006.mp4` | Barbell-only video | Identified; technical metadata to be checked |
| `IMG_2008.mp4` | Barbell-with-plates video | Identified; technical metadata to be checked |
| `YOLO_OpenCV_Sentadillas.zip` | Current extraction package | Contents inspected, saved revision 1 |
| `sentadilla_opencv.py` | Script included in the current package | Name and logic verified |
| `yolov8n-pose.onnx` | Pose model used by the script | Present in ZIP |
| `Ventanas_repeticiones_sentadilla.csv` | Approximate start, bottom, and end of 11 repetitions | Contents verified; preliminary delineation |
| `Cinematica_preliminar_YOLO_sentadilla.csv` | Pixel coordinates, confidence scores, and raw left knee flexion | A preliminary version exists; it is also an output of the script |
| `IMG_2006_yolo.mp4` and `IMG_2008_yolo.mp4` | Annotated video output filenames | Defined by the package; not regenerated when creating this sheet |
| `Term Project.docx` | Professor's requirements | Read for this sheet |

The inspected package contains `sentadilla_opencv.py`; the name `squat_opencv.py` mentioned in another exchange is not adopted as the canonical name. If a local modification with that name exists, it must be recorded as another revision and compared before replacing the current version.

There are previous references to different frame counts. The README mentions 748, but this sheet does not certify that number as the output of a new run. The definitive count must be obtained from the CSV and the execution log, grouped by video and repetition. Do not establish 741 or 748 as the final count without that verification.

**Timing precaution:** The script concatenates the frames from the selected windows in each annotated video. The rest periods between repetitions disappear. Analysis time must be retained from `fotograma` and `tiempo_s` in the original video, not from the temporal position in the annotated video.

## 4 Preliminary repetition windows

Source: `Ventanas_repeticiones_sentadilla.csv`, declared method `revision_visual_preliminar`. The CSV records 30 FPS. This does not replace verification of the actual FPS and presentation timestamps of the original videos.

| Video | Condition | Repetition | Approximate start (s) | Approximate bottom (s) | Approximate end (s) |
| --- | --- | --- | --- | --- | --- |
| IMG_2006.mp4 | barra_sola | 1 | 6.50 | 7.75 | 9.00 |
| IMG_2006.mp4 | barra_sola | 2 | 10.50 | 11.75 | 13.00 |
| IMG_2006.mp4 | barra_sola | 3 | 14.00 | 15.00 | 16.00 |
| IMG_2006.mp4 | barra_sola | 4 | 17.00 | 18.00 | 19.25 |
| IMG_2006.mp4 | barra_sola | 5 | 20.25 | 21.50 | 22.50 |
| IMG_2006.mp4 | barra_sola | 6 | 23.75 | 24.75 | 25.75 |
| IMG_2008.mp4 | barra_con_discos | 1 | 8.25 | 9.50 | 10.75 |
| IMG_2008.mp4 | barra_con_discos | 2 | 11.25 | 12.25 | 13.50 |
| IMG_2008.mp4 | barra_con_discos | 3 | 14.00 | 15.00 | 16.25 |
| IMG_2008.mp4 | barra_con_discos | 4 | 16.75 | 18.00 | 19.00 |
| IMG_2008.mp4 | barra_con_discos | 5 | 19.75 | 20.75 | 21.75 |

Review the start, transition, and end using the trajectory and video. The script uses the start and end times to extract frames; the bottom time is a visual reference and is not used in the current script's selection process. Record each correction without deleting the initial windows. Before filtering, ensure sufficient temporal margins or document the handling of boundary effects.

## 5 Current extraction from chat 02

| Parameter | Inspected value |
| --- | --- |
| Model | YOLOv8n Pose, `yolov8n-pose.onnx` |
| Inference engine | ONNX Runtime, CPU according to the README |
| Video reading and annotation | OpenCV |
| Model input | 640 × 640, preserving aspect ratio through padding |
| Person detection threshold | `score > 0.25`, in addition to bounding box and position constraints |
| Keypoint threshold for knee flexion | Each left hip, knee, and ankle keypoint with confidence `>= 0.50` |
| Side used for the angle and quality label | Left |
| Sides stored | Left and right |
| Keypoints saved | Shoulder, hip, knee, and ankle on both sides |
| Coordinates saved | Pixels of the original frame, after reversing the scaling and padding of the model input |
| Script time | `fotograma / FPS` obtained by OpenCV; zero-based frame index |
| Region of interest | Horizontal crop equivalent to x = 315–605 for a reference width of 910 pixels, scaled to the input width |
| Calculated quality | `confianza_suficiente` or `revisar`, based on the availability of the left knee angle |
| Displayed angular value | Unfiltered 2D left knee flexion, in degrees |

The region of interest is configured for these recordings. Do not automatically reuse it for a recording with different framing. The automatic selection of the person and anatomical side must be reviewed visually.

**Occluded shoulder:** The package highlights the estimated left shoulder in yellow in the barbell-with-plates condition. This marker does not demonstrate that the keypoint is reliable. The leg's `confianza_suficiente` label does not validate the shoulder, trunk, or dynamic model.

The indices exported by the script are left/right shoulder 5/6, hip 11/12, knee 13/14, and ankle 15/16. Heel and forefoot are not among the exported keypoints. Do not derive an ankle angle that requires foot orientation without adding valid references.

**Dependencies declared by the package**

```text
numpy>=1.26,<3
opencv-python-headless==4.11.0.86
onnxruntime==1.23.2
```

Record the versions actually installed on the computer separately. According to the README, the script can be run with `python sentadilla_opencv.py` and, when the videos are in another folder, with `--videos-dir`. This describes the existing procedure; it does not certify a new run.

## 6 Data and angle conventions

### 6.1 Verified original data

- Pixels: `u` increases toward the right and `v` toward the bottom of the image.
- Coordinates: suffix `_x_px` or `_y_px`; confidence for each keypoint is stored separately.
- Time: seconds from the start of the original video.
- Identifiers `video`, `condicion`, `repeticion`, and `fotograma` must be retained in all derived tables.
- A frame with no detection retains its timestamp and missing values. Do not compress the time scale by deleting rows.

The script's raw flexion is:

`a = hip − knee`, `b = ankle − knee`

`flexion_knee_deg = 180 − degrees(atan2(abs(a_x*b_y − a_y*b_x), dot(a,b)))`

An extended knee is approximately 0°. This definition is an unsigned magnitude retained as a reference for the script, not a validation of anatomical accuracy.

### 6.2 Proposed conventions for subsequent stages

| Item | Working convention | Finalization |
| --- | --- | --- |
| Units | m, kg, s, rad; degrees only for tables and graphs | Chats 03–06 |
| Metric coordinates | `X = s_x*(u-u0)`; `Y = s_y*(v0-v)`; X toward the right of the image, Y upward | Chat 03, after calibration |
| Scale | `s_x`, `s_y` in m/pixel; a common scale only with geometric justification | Chat 03 |
| Origin | Fixed point identified and documented for each video | Chat 03 |
| Anatomical reference | Do not automatically equate the right of the image with the anterior direction of the subject | Chats 03–04 |
| Absolute segment angle | `atan2(ΔY, ΔX)` with the endpoints and their order recorded | Chat 04 |
| Final knee flexion | Recalculate using filtered positions, retaining zero at extension | Chat 04 |
| Hip and trunk | Zero references, signs, and anatomical keypoints to be established after validating the shoulder | Chat 04 |
| Sagittal moment | Proposed: positive counterclockwise in X–Y; also record whether it represents proximal or distal action | Chats 05–06 |

**Three distinct layers:** 1) raw angle from the original CSV; 2) angle calculated from filtered coordinates, which the assignment calls angular position before fitting; 3) angle smoothed by the polynomial. Do not use the first layer in place of the second when checking the professor's requirement.

## 7 Biomechanical model to be finalized in chat 05

Baseline proposal carried over from the initial approach: sagittal rigid-body model with three equivalent segments, assuming bilateral symmetry.

| Equivalent segment | Representation | Required information |
| --- | --- | --- |
| HAT | Entire head, arms, and trunk | Mass, center of mass, inertia, and relative arm posture |
| Thighs | Left and right thighs grouped together | Length, masses, centers of mass, and inertias |
| Shanks | Left and right shanks grouped together | Length, masses, centers of mass, and inertias |
| External load | Barbell and, in B, plates | Actual mass, position of its center of mass, and treatment of its inertia |

The HAT is not counted twice. Grouping both sides requires justification of symmetrical kinematics and load distribution. If the HAT and load are combined as an equivalent rigid body, their combined center of mass and inertia must be recalculated, and the load and arms must be checked to ensure that they remain sufficiently fixed relative to the trunk. If this condition is not met, review the representation of the upper system.

The current leg kinematics are insufficient to claim that the HAT has been validated. Shoulder tracking, its occlusion by the plates, and the anthropometric definition of the HAT are blockers to finalizing upper-body dynamics.

**Dynamic approach still to be selected:**

- With measured external forces: document sensors, components, center of pressure, synchronization, and contact model.
- With video only: propose top-down dynamics from the HAT plus load to the professor. The resultant forces for each leg require an explicit symmetry assumption; they are not directly measured using a single camera.

A model that ends at the ankle does not, by itself, provide foot orientation or a measured plantar pressure distribution. If a foot segment is added, update its references, masses, inertias, and contact requirements.

## 8 Processing pipeline and completion criteria

| Stage | Input | Output and required verification | Current status |
| --- | --- | --- | --- |
| Extraction | Original videos and windows | Keypoints, confidence, frames, and review video using the same implementation in A and B | Package inspected; definitive run still to be recorded |
| Quality control | Keypoints and original frames | Report on occlusions, anatomical side, jumps, and apparent lengths; list of corrected/excluded frames | Pending |
| Calibration | Geometric reference and video | Metric coordinates, origin, scale, and justification of the plane | Pending |
| Filtering | Series with consistent timestamps | Filtered positions and comparison with original positions; documented cutoff, order, and boundary treatment | Pending |
| Angular kinematics | Filtered positions | Absolute and relative angles with defined signs and units | Pending as final analysis |
| Polynomial fitting | Angular trajectories before fitting | Polynomials, degree, and error; graphical comparison before/after fitting | Pending |
| Derivatives | Polynomials in physical time | Angular velocities and accelerations; trajectory and acceleration of each center of mass | Pending |
| Inverse dynamics | Kinematics, anthropometry, and finalized external-force conditions | Reaction forces and net moments, with diagrams and units | Pending |
| Comparison | Valid repetitions from A and B | Curves and descriptive measures by condition, without treating repetitions as independent subjects | Pending |

The dual-pass Butterworth filter is a proposed processing method, not an operation already performed by the extraction script. The cutoff frequency, order per pass, and effective cutoff must be selected and justified. Neither a frequency nor a polynomial degree is fixed before examining the data.

Review gaps and timestamps before filtering. Interpolate only short gaps according to a documented rule; do not fill long occlusions as though they were measurements. Retain margins outside each repetition whenever possible, and do not filter across discontinuities between concatenated windows.

Compare polynomials based on goodness of fit, shape, and stability of their derivatives. If time is normalized to `τ = (t-t0)/T`, apply `dθ/dt = (dθ/dτ)/T` and `d²θ/dt² = (d²θ/dτ²)/T²`. Normalize to 0–100% for curve comparison only after preserving the physical time required for dynamics.

The dynamics will use `ΣF = m*a_COM` and `ΣM_COM = I*α`, with consistent diagrams and sign conventions. Differentiating angles alone is not enough: linear accelerations of centers of mass and external loads must also be included. First verify a static case, consistency of units, and action–reaction relationships; this internal check is not equivalent to experimental validation.

## 9 Pending data blocking quantitative results

| Data or decision | Status and required action |
| --- | --- |
| Participant identity and correspondence between videos | Record whether the same participant appears in both videos and the necessary protocol characteristics |
| Body mass and segment measurements | Obtain the participant's values during the study; do not use old weight measurements from another conversation |
| Mass of the barbell and additional elements | Measure or confirm the barbell, plates, and accessories in both conditions |
| Metric scale | Identify a known length in the plane and justify its use for each video |
| Original metadata | Confirm resolution, FPS, orientation, duration, and stability of the time base |
| Camera position and plane | Check comparability, perspective, and out-of-plane motion |
| Shoulder and load | Validate or correct occluded keypoints and locate the load for the upper system |
| Anthropometric tables | Choose the reference and record the masses, COM locations, and inertias of each segment |
| Contact and external forces | Confirm measurement availability and the accepted dynamic method |
| Included repetitions | Validate windows and inclusion/exclusion criteria, retaining a record of the initial 6 and 5 repetitions |
| Processing parameters | Select the filter, gap-handling rule, and polynomials using common criteria for A and B |

Review and preliminary angular curves can proceed without a metric scale, provided their geometric limitations are stated. Final dynamic results require the above data and assumptions to be finalized.

## 10 Organization across chats

The following division of work was retrieved as a working proposal; individual assignments and completion of each block still need to be recorded.

| Chat | Responsibility | Deliverable to the next stage |
| --- | --- | --- |
| 00 Coordination | Maintain the master sheet, scope, data, and changes | Current version and open decisions |
| 02 YOLO and extraction | Videos, model, keypoints, confidence, and detection review | Original CSV, visual review, metadata, and execution log |
| 03 Calibration and filtering | Scale, axes, timestamps, gaps, and filter | Filtered metric coordinates and parameters |
| 04 Kinematics and polynomials | Angles, fits, and derivatives | Curves, coefficients, errors, and conventions |
| 05 2D model | Segments, anthropometry, COM, inertias, and diagrams | Finalized model and parameters with sources |
| 06 Inverse dynamics | Forces, moments, and verification checks | Dynamic results and sensitivity |
| 07 Results and presentation | Comparison, figures, interpretation, and presentation | Final report and materials in English |

Each deliverable must specify the version of this master sheet, exact inputs, parameters, units, files produced, verification checks, and pending items. An unverified result remains preliminary.

## 11 Final deliverables and comparison criteria

1. Description of the two conditions and actual masses.
2. 2D dynamic diagram with at least three segments and defined external forces.
3. Joint trajectories, calibration, and tracking review.
4. Justification of the filter and graphs showing its effect.
5. Angles before fitting and overlaid polynomials, with errors and degree.
6. Velocities, accelerations, and treatment of centers of mass.
7. Estimated reaction forces and net joint moments for the joints in the finalized model.
8. Comparison of curves, peaks, and timing between conditions, including variability across repetitions and limitations.
9. Explanation of each stage by the team members, as required by the assignment.

Do not automatically interpret a greater moment as an injury or convert a net reaction force into a bone contact force or an individual muscle force. Do not claim that all moments will increase with the plates: this must emerge from the analysis and the observed movement strategy.

## 12 Next specific deliverable

**First finalize the chat 02 deliverable:** A reference run of the current package on both videos, frame counts per repetition, review of the left side and shoulders, original metadata, and the complete CSV. Then chat 03 can establish the calibration and filtering procedures, while chat 05 gathers masses, lengths, and the representation of the upper system.

Do not consider the project complete upon obtaining the annotated video or knee flexion: these are inputs to the final analysis.

## 13 Sources and version control

Sources consulted for this version:

- `Term Project.docx`: Professor's requirements, read from the project copy.
- `YOLO_OpenCV_Sentadillas.zip`: Saved revision 1; inspection of the code, README, dependencies, model, and windows. The detector was not rerun for this task.
- `Ventanas_repeticiones_sentadilla.csv`: 11 rows of windows and condition labels, cross-checked against the file inside the ZIP.
- `Cinematica_preliminar_YOLO_sentadilla.csv`: Review of the available schema and preliminary data. Its final count and equivalence to a new run were not certified.
- Retrieved context from the December work on the two videos, the Windows folder, and the proposed division of work among chats.
- Earlier November proposal: used only as background for the three-segment model, not as the current definition of the loading conditions.

**Identification of the inspected files**

```text
model_file = yolov8n-pose.onnx
model_sha256 = 04f6d2416266f2aba6c5ba8b26de33ed9eba3279f972ac02e33f9f1366547586
script_file = sentadilla_opencv.py
script_sha256 = caf036b0ad852bc864841d9f9de538e60a4c1bc4f11c3c15bdb41f2414bc9eb7
```

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-11 | Initial master sheet with barbell-only/barbell-with-plates comparison, 11 preliminary windows, inspected current package, separate conventions and pending items, and proposed division of work among chats |

To update: retain this file as the master document, increment the internal version, and record which information changed and the supporting evidence. Do not change a pending item to confirmed without recording its source.
