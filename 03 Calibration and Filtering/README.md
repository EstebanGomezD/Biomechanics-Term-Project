# Chapter 03 — Calibration and Filtering

Use Python 3.11 or later. The run for these files used NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and Matplotlib 3.10.8.

```text
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 matplotlib==3.10.8
python filter_squat_coordinates.py --coordinates Cinematica_preliminar_YOLO_sentadilla.csv --windows Ventanas_repeticiones_sentadilla.csv --output-dir chapter03 --reference-report
```

Run from the folder containing the script and the two CSV inputs, or pass their full paths. On an updated extraction, omit `--reference-report`. The written summary refers to the December 2026 recordings and extraction. Check the cutoff and tracking flags again after any corrections.

The report shows the left-side coordinate plots. The CSV includes all eight keypoints. Original image coordinates and frame times are retained. The filter labels and edge flags are explained in the report.

## Metric calibration

Measure a known length in the sagittal plane of the tracked landmarks. Verify the scale and image alignment for both recordings. For each video the JSON object must contain:

| Field | Value |
| --- | --- |
| Video key | The exact video filename from the CSV, including its extension |
| `p1_px`, `p2_px` | Measured reference endpoints as pairs [u, v] in original-frame pixels |
| `length_m` | Physical distance between those endpoints in metres |
| `origin_px` | A fixed origin [u0, v0] in original-frame pixels |
| `source` | Description of the measured reference and where it lies relative to the subject |

Pass the JSON with `--calibration calibration.json` after verifying each reference. Under a uniform-scale, aligned image-plane model the export adds filtered metric columns with X right and Y up. The plots remain in pixels for traceability. If camera roll or perspective requires rectification, rectify separately before relying on this conversion.

If the video has shifted, the reference is out of plane, or the physical distance is unknown, retain pixels until calibration can be established. The included PDF describes the remaining tracking issues in the loaded clip.
