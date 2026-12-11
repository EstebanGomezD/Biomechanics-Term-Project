"""Filter the chapter 02 YOLO coordinates and export the chapter 03 data and plots."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd
from scipy import signal


KEY = ["video", "condicion", "repeticion"]
POINTS = [f"{side}_{joint}" for side in ("left", "right")
          for joint in ("shoulder", "hip", "knee", "ankle")]
LEFT_LEG = ["left_hip", "left_knee", "left_ankle"]
FPS = 30.0
PAD = 9
CONFIDENCE_MIN = 0.50
SHORT_GAP_MAX = 2
HIP_STEP_REVIEW_PX = 15.0
CHOSEN_CUTOFF = 4.0
CONDITIONS = {"barra_sola": "Barbell only", "barra_con_discos": "Barbell plus plates"}
INK, BLUE, RED, GREY = "#102a43", "#00749b", "#b84332", "#697987"


def butterworth(effective_cutoff):
    # Compensate the cutoff for the squared amplitude response of two passes.
    order = 2
    correction = (np.sqrt(2) - 1) ** (-1 / (2 * order))
    warped = np.tan(np.pi * effective_cutoff / FPS)
    design_cutoff = FPS / np.pi * np.arctan(warped * correction)
    sos = signal.butter(order, design_cutoff, fs=FPS, output="sos")
    return sos, design_cutoff


def runs(mask):
    boundaries = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return zip(boundaries[::2], boundaries[1::2])


def filter_point(raw, confidence, sos):
    valid = np.isfinite(raw).all(axis=1) & (confidence >= CONFIDENCE_MIN)
    repaired = raw.copy()
    repaired[~valid] = np.nan
    interpolated = np.zeros(len(raw), dtype=bool)
    for first, stop in runs(~valid):
        if first > 0 and stop < len(raw) and stop - first <= SHORT_GAP_MAX:
            repaired[first:stop] = np.linspace(
                raw[first - 1], raw[stop], stop - first + 2
            )[1:-1]
            interpolated[first:stop] = True

    filtered = np.full_like(repaired, np.nan)
    edge = np.zeros(len(raw), dtype=bool)
    for first, stop in runs(valid | interpolated):
        if stop - first > PAD + 1:
            filtered[first:stop] = signal.sosfiltfilt(
                sos, repaired[first:stop], axis=0, padtype="odd", padlen=PAD
            )
            edge[first:first + PAD] = True
            edge[stop - PAD:stop] = True

    status = np.full(len(raw), "gap_unresolved", dtype=object)
    status[valid] = "short_run_unfiltered"
    status[interpolated] = "short_run_unfiltered"
    available = np.isfinite(filtered[:, 0])
    status[available & valid] = "filtered"
    status[available & interpolated] = "filtered_after_interpolation"
    return filtered, status, edge


def point_columns(points, suffix):
    return [f"{point}_{axis}_{suffix}" for point in points for axis in "xy"]


def read_inputs(coordinate_file, window_file):
    data = pd.read_csv(coordinate_file)
    windows = pd.read_csv(window_file).set_index(KEY, verify_integrity=True)
    data = data.sort_values(KEY + ["fotograma"], kind="stable")
    if data.duplicated(["video", "fotograma"]).any():
        raise ValueError("Video and frame must identify a single row.")
    if set(data.groupby(KEY).groups) != set(windows.index):
        raise ValueError("Coordinate and window repetition identifiers differ.")
    for key, rep in data.groupby(KEY, sort=False):
        window = windows.loc[key]
        time = rep.tiempo_s.to_numpy()
        frames = rep.fotograma.to_numpy()
        if not np.all(np.diff(frames) == 1):
            raise ValueError(f"Missing frame rows in {key}. Restore them before filtering.")
        if not np.allclose(time, frames / FPS, atol=6e-7, rtol=0):
            raise ValueError(f"Time column for {key} does not match the verified 30 fps grid.")
        if time[0] < window.inicio_aprox_s - 6e-7 or time[-1] > window.fin_aprox_s + 6e-7:
            raise ValueError(f"Frame timestamps outside the selected window for {key}.")
    return data, windows


def filter_coordinates(data, effective_cutoff=CHOSEN_CUTOFF):
    sos, _ = butterworth(effective_cutoff)
    repetitions = []
    for (_, condition, _), rep in data.groupby(KEY, sort=False):
        time = rep.tiempo_s.to_numpy()
        raw_hip = rep[point_columns(["left_hip"], "px")].to_numpy()
        hip_step = np.r_[np.nan, np.linalg.norm(np.diff(raw_hip, axis=0), axis=1)]
        extra = {
            "tiempo_rep_s": time - time[0],
            "zona_borde_ventana": ((np.arange(len(rep)) < PAD)
                                  | (np.arange(len(rep)) >= len(rep) - PAD)),
            "left_hip_paso_px": hip_step,
            "left_hip_paso_revisar": hip_step > HIP_STEP_REVIEW_PX,
            "left_hip_uso": "review_tracking" if condition == "barra_con_discos" else "preliminary",
            "hombros_uso": "occlusion_review" if condition == "barra_con_discos" else "preliminary",
        }
        for point in POINTS:
            raw = rep[point_columns([point], "px")].to_numpy()
            confidence = rep[f"{point}_confianza"].to_numpy()
            filtered, status, edge = filter_point(raw, confidence, sos)
            x, y = point_columns([point], "filtrada_px")
            extra[x], extra[y] = filtered.T
            extra[f"{point}_estado_filtro"] = status
            extra[f"{point}_borde_filtro"] = edge
        repetitions.append(pd.concat([rep, pd.DataFrame(extra, index=rep.index)], axis=1))
    return pd.concat(repetitions, ignore_index=True)


def apply_scale(data, calibration_file):
    calibration = json.loads(calibration_file.read_text(encoding="utf-8"))
    if set(calibration) != set(data.video):
        raise ValueError("Supply a verified calibration for each video.")
    metric = {}
    for video, reference in calibration.items():
        p1, p2, origin = (np.asarray(reference[name], dtype=float)
                          for name in ("p1_px", "p2_px", "origin_px"))
        for point in (p1, p2, origin):
            if point.shape != (2,) or not np.isfinite(point).all():
                raise ValueError(f"Invalid calibration pixel coordinates for {video}.")
        distance_px = np.linalg.norm(p2 - p1)
        length_m = float(reference["length_m"])
        if not np.isfinite(length_m) or min(distance_px, length_m) <= 0:
            raise ValueError(f"Invalid measured calibration length for {video}.")
        if not reference["source"].strip():
            raise ValueError(f"Describe the measured reference for {video}.")
        rows = data.video == video
        scale = length_m / distance_px
        for point in POINTS:
            x, y = point_columns([point], "filtrada_px")
            for axis, values in zip("xy", (scale * (data.loc[rows, x] - origin[0]),
                                          scale * (origin[1] - data.loc[rows, y]))):
                key = f"{point}_{axis}_filtrada_m"
                if key not in metric:
                    metric[key] = pd.Series(np.nan, index=data.index)
                metric[key].loc[rows] = values
        if "escala_m_por_px" not in metric:
            metric["escala_m_por_px"] = pd.Series(np.nan, index=data.index)
        metric["escala_m_por_px"].loc[rows] = scale
    return pd.concat([data, pd.DataFrame(metric)], axis=1)


def knee_flexion(coordinates):
    hip, knee, ankle = coordinates.reshape(-1, 3, 2).transpose(1, 0, 2)
    thigh, shank = hip - knee, ankle - knee
    cross_abs = abs(thigh[:, 0] * shank[:, 1] - thigh[:, 1] * shank[:, 0])
    dot = np.einsum("ij,ij->i", thigh, shank)
    return 180 - np.degrees(np.arctan2(cross_abs, dot))


def cutoff_comparison(data):
    records = []
    columns = point_columns(LEFT_LEG, "px")
    for condition, group in data.groupby("condicion", sort=False):
        # Run the pilot only on complete, sufficiently confident left-leg windows.
        repetitions = [rep for _, rep in group.groupby("repeticion")
                       if np.isfinite(rep[columns]).all().all()
                       and (rep[[f"{point}_confianza" for point in LEFT_LEG]]
                            >= CONFIDENCE_MIN).all().all()]
        for cutoff in range(2, 7):
            residual, roughness, raw_roughness = [], [], []
            excursions, peak_changes, time_changes = [], [], []
            for rep in repetitions:
                raw = rep[columns].to_numpy()
                filtered = signal.sosfiltfilt(butterworth(cutoff)[0], raw, axis=0, padlen=PAD)
                reference = signal.sosfiltfilt(butterworth(6)[0], raw, axis=0, padlen=PAD)
                primary_angle, reference_angle = knee_flexion(filtered), knee_flexion(reference)
                residual.extend(((filtered - raw) ** 2).ravel())
                roughness.extend((np.diff(filtered, n=2, axis=0)[PAD:-PAD] ** 2).ravel())
                raw_roughness.extend((np.diff(raw, n=2, axis=0)[PAD:-PAD] ** 2).ravel())
                excursions.append(np.ptp(filtered[:, 1]) / np.ptp(reference[:, 1]))
                peak_changes.append(abs(primary_angle.max() - reference_angle.max()))
                time_changes.append(abs(primary_angle.argmax() - reference_angle.argmax()))
            records.append({
                "condition": condition, "cutoff": cutoff,
                "residual": np.sqrt(np.mean(residual)),
                "roughness": 100 * np.sqrt(np.mean(roughness) / np.mean(raw_roughness)),
                "excursion": 100 * min(excursions), "peak": max(peak_changes),
                "timing": max(time_changes),
            })
    return pd.DataFrame(records)


def print_page(pdf, title, subtitle, page):
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    fig.text(0.085, 0.954, "NTUST  /  BIOMECHANICS FINAL PROJECT", color=BLUE, fontsize=10)
    fig.text(0.085, 0.91, title, color=INK, fontsize=24, fontweight="bold")
    fig.text(0.085, 0.879, subtitle, color=GREY, fontsize=10)
    fig.text(0.085, 0.041, "03  /  Calibration and filtering   •   11 December 2026", color=GREY, fontsize=8)
    fig.text(0.91, 0.041, str(page), color=GREY, fontsize=8, ha="right")
    return fig


def section(fig, y, heading, body):
    fig.text(0.085, y, heading, color=INK, fontsize=12, fontweight="bold")
    fig.text(0.085, y - 0.021, body, color=INK, fontsize=10, va="top", linespacing=1.55)


def save_page(pdf, fig):
    pdf.savefig(fig)
    plt.close(fig)


def method_pages(pdf, comparison):
    _, design_cutoff = butterworth(CHOSEN_CUTOFF)
    fig = print_page(pdf, "Calibration and filtering",
                     "Chapter 03  /  Preliminary image-plane coordinates", 1)
    section(fig, 0.815, "Recordings and time base",
            "IMG_2006.mp4 (barbell only): 409 selected frames across six repetitions.\n"
            "IMG_2008.mp4 (barbell plus plates): 339 selected frames across five repetitions.\n"
            "Both original streams are 910 × 512 at 30 frames/s. The frame timestamps\n"
            "from ffprobe match the CSV to the exported precision (six decimal places).\n"
            "The 11 original windows were retained after a visual start/bottom/end check.")
    section(fig, 0.676, "Calibration status",
            "The clips show similar stationary views during the selected windows. The footage\n"
            "provides no verified measured reference in the subject’s sagittal plane. Image\n"
            "coordinates are reported in pixels, with X increasing right and Y down. The\n"
            "near plate occludes the shoulder and lies closer to the camera than the body.\n"
            "The plate diameter cannot establish a sagittal-plane scale for the body.\n"
            "For each video, measure a visible coplanar length L, digitize its two endpoints\n"
            "and record a fixed origin (u₀, v₀). After checking alignment and perspective,\n"
            "use s = L/d in m/px, X = s(u − u₀) and Y = s(v₀ − v). Check against a second\n"
            "known length. Rectify the plane first if perspective or camera roll is material.")
    section(fig, 0.467, "Processing",
            "Coordinates with a YOLO keypoint score below 0.50 are masked. Interior gaps of\n"
            "one or two frames are linearly interpolated. Longer or edge gaps remain blank.\n"
            "A Butterworth low-pass filter is applied separately to X and Y of each point\n"
            "within each contiguous span of each repetition. The filter uses order 2 per pass,\n"
            "forward and backward (zero phase), with nine samples of odd reflection at either\n"
            f"end. The single-pass design cutoff is {design_cutoff:.4f} Hz. The effective cutoff is 4 Hz\n"
            "at −3 dB after both passes. Inspect the flagged nine-sample edge regions before\n"
            "using peaks or derivatives there. The available windows include no extra margins.")
    section(fig, 0.274, "Input files and method references",
            "Master project sheet, v0.1 • Cinematica_preliminar_YOLO_sentadilla.csv\n"
            "Ventanas_repeticiones_sentadilla.csv • IMG_2006.mp4 • IMG_2008.mp4\n"
            "Term Project.docx • Digital Signal Processing and Smoothing Techniques, slides 16, 19–20\n"
            "SciPy 1.17.0 reference, scipy.signal.butter and scipy.signal.sosfiltfilt")
    fig.text(0.085, 0.125,
             "The current export supports preliminary kinematics in pixels. Metric calibration and\n"
             "tracking review are required before using these trajectories for inverse dynamics.",
             color=RED, fontsize=10, fontweight="bold", linespacing=1.5)
    save_page(pdf, fig)

    fig = print_page(pdf, "Cutoff selection",
                     "Sensitivity across the 11 left-leg windows  /  30 frames/s", 2)
    section(fig, 0.815, "Selection rule",
            "Choose the lowest tested cutoff that retains at least 96% of hip Y excursion\n"
            "and keeps the knee-flexion peak within 1° and one frame of the 6 Hz result in\n"
            "every repetition. The 6 Hz run is a sensitivity reference. Knee flexion is used\n"
            "here solely to check whether coordinate filtering changes the motion peaks.")
    labels = ["Hz", "Residual\nRMS (px)", "2nd-diff. RMS\n% of raw", "Min. hip Y\nexcursion %", "Max. peak\nΔ (°)", "Max. timing\nΔ (frames)"]
    for index, (condition, rows) in enumerate(comparison.groupby("condition", sort=False)):
        top = 0.690 - index * 0.235
        fig.text(0.085, top, CONDITIONS[condition], color=INK, fontsize=11, fontweight="bold")
        table_ax = fig.add_axes([0.085, top - 0.191, 0.83, 0.17])
        table_ax.axis("off")
        values = [[f"{r.cutoff:d}", f"{r.residual:.2f}", f"{r.roughness:.1f}",
                   f"{r.excursion:.1f}", f"{r.peak:.2f}", f"{r.timing:d}"]
                  for r in rows.itertuples()]
        table = table_ax.table(cellText=values, colLabels=labels, cellLoc="center", bbox=[0, 0, 1, 1])
        table.auto_set_font_size(False)
        table.set_fontsize(8.5)
        for (row, _), cell in table.get_celld().items():
            cell.set_edgecolor("#d8e4ea")
            cell.set_facecolor(INK if row == 0 else "#e1f2f7" if row == 3 else "white")
            cell.get_text().set_color("white" if row == 0 else INK)
            if row in (0, 3):
                cell.get_text().set_fontweight("bold")
    section(fig, 0.216, "Why 4 Hz",
            "At 4 Hz the largest change in peak flexion is 0.73°, its timing shifts by at most\n"
            "one frame (33 ms), and at least 96.6% of hip Y excursion is retained. At 3 Hz\n"
            "the peak moves by up to three frames. The second-difference RMS, a measure of\n"
            "frame-to-frame roughness, drops to 21.0% and 14.7% of raw values at 4 Hz.")
    fig.text(0.085, 0.092,
             "Residual RMS pools X/Y across the left hip, knee and ankle. Roughness omits nine\n"
             "second differences at each window end. Excursion and peak values use the full windows.",
             color=GREY, fontsize=8.5, linespacing=1.5)
    save_page(pdf, fig)

    fig = print_page(pdf, "Tracking review",
                     "Flags and decisions for the transition to Chapter 04", 3)
    section(fig, 0.815, "Shoulder and hip with plates",
            "The near plate obscures the shoulder even when YOLO gives a high score. In the\n"
            "loaded clip, 10 left-shoulder and 151 right-shoulder estimates are below 0.50.\n"
            "Both shoulders are for diagnostic review. The left hip passes the confidence\n"
            "threshold throughout but jumps 18.2–52.4 px between successive frames at least\n"
            "once in each loaded repetition (22 flagged steps). Overlays show displacements\n"
            "on the shorts. Filtering reduces their abruptness but cannot recover the\n"
            "hip landmark. Review or correct that track before comparing knee flexion.")
    section(fig, 0.626, "Repetition checks",
            "All 748 original frames are retained. The left hip, knee and ankle have complete\n"
            "coordinate series above the score threshold. The start of repetition 4 with barbell\n"
            "only already shows flexion (about 16° in the pilot), so check its start before using\n"
            "full-cycle extrema or timings. Approximate bottom times from the windows CSV\n"
            "are shown as guides on the plots. They were not used to split the filter.")
    section(fig, 0.473, "CSV fields",
            "The original pixel columns and keypoint scores are kept alongside *_filtrada_px.\n"
            "*_estado_filtro labels accepted detections, short-gap interpolation, unresolved\n"
            "gaps and short unfiltered runs. *_borde_filtro marks the nine samples nearest\n"
            "the ends of each filtered span. tiempo_rep_s is relative to the first recorded\n"
            "sample of the repetition, while tiempo_s retains the original video time.\n"
            "left_hip_paso_revisar flags raw jumps greater than 15 px per frame for review.\n"
            "The threshold is a screening heuristic and does not replace any samples.")
    section(fig, 0.286, "Handoff to coordination",
            "Verified: 30 fps and 748 selected frames. Preliminary decision: common effective\n"
            "cutoff of 4 Hz, zero-phase Butterworth, and the documented confidence/gap rule.\n"
            "Pending: measured plane reference for each video, loaded hip correction, shoulder\n"
            "validation and final review of repetition boundaries. Recheck the cutoff after\n"
            "tracking corrections. Carry the calibrated and reviewed coordinates into Chapter 04.")
    save_page(pdf, fig)


def coordinate_pages(pdf, data, windows, first_page):
    for index, (key, rep) in enumerate(data.groupby(KEY, sort=False), start=first_page):
        video, condition, number = key
        fig = print_page(pdf, f"{CONDITIONS[condition]}  /  Rep {number:02d}",
                         f"{video}   •   {len(rep)} frames   •   Image coordinates (px)", index)
        axes = fig.subplots(4, 2, sharex=True)
        fig.subplots_adjust(left=0.13, right=0.91, top=0.805, bottom=0.13, hspace=0.41, wspace=0.4)
        bottom_time = windows.loc[key, "fondo_aprox_s"]
        time = rep.tiempo_s.to_numpy()
        for row, joint in enumerate(("shoulder", "hip", "knee", "ankle")):
            point = f"left_{joint}"
            datalow = rep[f"{point}_confianza"] < CONFIDENCE_MIN
            edge = rep[f"{point}_borde_filtro"].to_numpy()
            for axis, ax in zip("xy", axes[row]):
                raw = rep[f"{point}_{axis}_px"]
                ax.plot(time, raw, color="#989fa8", linewidth=0.9, label="Raw YOLO")
                ax.plot(time, rep[f"{point}_{axis}_filtrada_px"],
                        color=BLUE, linewidth=1.65, label="Filtered")
                ax.axvline(bottom_time, color=GREY, linewidth=1, linestyle=":")
                for first, stop in runs(edge):
                    half_dt = 0.5 / FPS
                    ax.axvspan(time[first] - half_dt, time[stop - 1] + half_dt,
                               color="#d9edf3", alpha=0.7, linewidth=0)
                if datalow.any():
                    ax.scatter(time[datalow], raw[datalow], color=RED, s=11, zorder=3)
                flagged = rep["left_hip_paso_revisar"].to_numpy()
                if joint == "hip" and flagged.any():
                    ax.scatter(time[flagged], raw[flagged], color=RED, s=11, zorder=3)
                ax.set_title(f"{joint.capitalize()}  /  {axis.upper()}", fontsize=10, loc="left", color=INK)
                ax.set_ylabel("px", fontsize=8, color=GREY)
                ax.tick_params(labelsize=8, colors=GREY)
                ax.grid(axis="y", alpha=0.22)
                ax.spines[["top", "right"]].set_visible(False)
                ax.spines[["bottom", "left"]].set_color("#bfcbd3")
                if row == 3:
                    ax.set_xlabel("Original video time (s)", fontsize=9)
        fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="center left",
                   bbox_to_anchor=(0.08, 0.848), ncol=2, frameon=False, fontsize=9)
        fig.text(0.085, 0.069,
                 "Shading: filter edges. Dotted vertical line: visual bottom estimate.\n"
                 "Red dots: low confidence or a flagged raw hip displacement.",
                 color=GREY, fontsize=8, linespacing=1.4)
        save_page(pdf, fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coordinates", type=Path, required=True)
    parser.add_argument("--windows", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, help="Optional verified scale and origin per video")
    parser.add_argument("--reference-report", action="store_true",
                        help="Include the written findings for the original December 2026 inputs")
    args = parser.parse_args()
    data, windows = read_inputs(args.coordinates, args.windows)
    filtered = filter_coordinates(data)
    if args.calibration is not None:
        filtered = apply_scale(filtered, args.calibration)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    filtered.to_csv(args.output_dir / "Coordenadas_filtradas_sentadilla.csv", index=False, float_format="%.6f")
    with PdfPages(args.output_dir / "03_Calibration_and_Filtering.pdf",
                  metadata={"Title": "03 — Calibration and Filtering", "Author": "Biomechanics Final Project"}) as pdf:
        if args.reference_report:
            method_pages(pdf, cutoff_comparison(data))
        coordinate_pages(pdf, filtered, windows, first_page=4 if args.reference_report else 1)


if __name__ == "__main__":
    main()
