"""Fit the left-side squat angles and export physical-time angular derivatives."""

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.polynomial import Chebyshev, Polynomial
from numpy.polynomial.chebyshev import chebvander
from scipy.optimize import LinearConstraint, minimize

from filter_squat_coordinates import (
    FPS, KEY, cutoff_comparison, filter_coordinates, read_inputs,
)


ROOT = Path(__file__).resolve().parent
HANDOFF = ROOT / "inputs" / "Landmark_and_Trunk_Handoff.csv"
FRAME_KEY = KEY + ["fotograma"]
ONLY = "barra_sola"
PLATES = "barra_con_discos"
DEGREES = range(3, 10)
HOLDOUT_BLOCKS = 7
KNEE_TOLERANCE = 1e-7
SEGMENTS = {
    "trunk": ("hip", "shoulder"),
    "thigh": ("knee", "hip"),
    "shank": ("ankle", "knee"),
}
ANGLE_POINTS = {
    **SEGMENTS,
    "hip_flexion": ("shoulder", "hip", "knee"),
    "knee_flexion": ("hip", "knee", "ankle"),
}


@dataclass
class Repetition:
    key: tuple
    frames: pd.DataFrame
    time: np.ndarray
    z: np.ndarray
    angles: dict

    @property
    def duration(self):
        return self.time[-1]

    def edge_mask(self, angle):
        points = ANGLE_POINTS[angle]
        if self.key[1] == PLATES and "trunk_proxy_deg" in self.frames:
            points = tuple(point for point in points if point != "shoulder")
        flags = ["zona_borde_ventana"]
        flags.extend(f"left_{point}_borde_filtro" for point in points)
        return self.frames[flags].to_numpy(dtype=bool).any(axis=1)


def wrap_degrees(angle):
    return (angle + 180) % 360 - 180


def apply_chapter05_landmarks(filtered, handoff_path):
    reviewed = pd.read_csv(handoff_path).rename(
        columns={"condition": "condicion", "repetition": "repeticion", "frame_index": "fotograma"}
    )
    reviewed["condicion"] = reviewed.condicion.map({
        "barbell_only": ONLY, "barbell_plus_plates": PLATES,
    })
    source = reviewed.set_index(FRAME_KEY, verify_integrity=True)
    keys = pd.MultiIndex.from_frame(filtered[FRAME_KEY])
    if len(source.index.symmetric_difference(keys)):
        raise ValueError("The Chapter 05 handoff and filtered data must have the same frame keys.")
    aligned = source.reindex(keys).reset_index(drop=True)
    for model_time, filtered_time in (("time_video_s", "tiempo_s"), ("time_rep_s", "tiempo_rep_s")):
        if not np.allclose(aligned[model_time], filtered[filtered_time], atol=1e-6, rtol=0):
            raise ValueError(f"Chapter 05 times do not match the frame grid in {model_time}.")
    if not np.array_equal(aligned.fit_edge_flag, filtered.zona_borde_ventana):
        raise ValueError("Chapter 05 fit-edge flags do not match the Chapter 04 windows.")
    if not np.allclose(
        aligned[["ankle_u_ch04_px", "ankle_v_ch04_px"]],
        filtered[["left_ankle_x_filtrada_px", "left_ankle_y_filtrada_px"]],
        atol=1e-7, rtol=0,
    ):
        raise ValueError("The Chapter 05 ankle track differs from the reference filtered coordinates.")

    merged = filtered.copy()
    loaded = filtered.condicion.eq(PLATES).to_numpy()
    for point in ("hip", "knee"):
        coords = aligned[[f"{point}_{axis}_for_model_px" for axis in "uv"]].to_numpy()
        original = [f"left_{point}_{axis}_filtrada_px" for axis in "xy"]
        if not np.isfinite(coords).all() or not np.allclose(
            coords[~loaded], filtered.loc[~loaded, original], atol=1e-7, rtol=0,
        ):
            raise ValueError(f"Invalid Chapter 05 {point} trajectory or mismatch in the 20 kg clip.")
        merged.loc[loaded, original] = coords[loaded]
    if not np.isfinite(aligned.trunk_angle_reviewed_deg).all():
        raise ValueError("The Chapter 05 trunk trajectory must cover the selected frames.")
    merged["trunk_proxy_deg"] = aligned.trunk_angle_reviewed_deg.where(loaded).to_numpy()
    merged["hip_knee_source"] = np.where(loaded, "chapter_05_reviewed", "chapter_03_filtered_yolo")
    merged["trunk_angle_source"] = aligned.trunk_angle_source.to_numpy()
    return merged


def angular_positions(frames):
    points = {
        point: frames[[f"left_{point}_x_filtrada_px", f"left_{point}_y_filtrada_px"]]
        .to_numpy(dtype=float) * [1, -1]
        for point in ("shoulder", "hip", "knee", "ankle")
    }
    angles = {}
    for name, (start, end) in SEGMENTS.items():
        vector = points[end] - points[start]
        valid = np.isfinite(vector).all(axis=1) & (np.linalg.norm(vector, axis=1) > 0)
        angle = np.full(len(frames), np.nan)
        angle[valid] = np.degrees(np.unwrap(np.arctan2(vector[valid, 1], vector[valid, 0])))
        angles[name] = angle

    if "trunk_proxy_deg" in frames and frames.trunk_proxy_deg.notna().all():
        angles["trunk"] = np.degrees(np.unwrap(np.radians(frames.trunk_proxy_deg.to_numpy())))
    angles["hip_flexion"] = wrap_degrees(angles["trunk"] - angles["thigh"])
    angles["knee_flexion"] = np.abs(wrap_degrees(angles["shank"] - angles["thigh"]))
    return angles


def repetitions(filtered):
    for key, frames in filtered.groupby(KEY, sort=False):
        frame_index = frames.fotograma.to_numpy()
        time = (frame_index - frame_index[0]) / FPS
        yield Repetition(key, frames, time, 2 * time / time[-1] - 1, angular_positions(frames))


def nonnegative_knee(z, angles, degree):
    """Constrain the fitted knee flexion over its full time interval."""
    scale = max(1.0, np.max(angles))
    response = angles / scale
    design = chebvander(z, degree)
    coeffs = np.linalg.lstsq(design, response, rcond=None)[0]
    constraints = np.array([-1.0, 1.0])

    def objective(values):
        residual = design @ values - response
        return 0.5 * (residual @ residual)

    def gradient(values):
        return design.T @ (design @ values - response)

    for _ in range(20):
        model = Chebyshev(coeffs)
        roots = model.deriv().roots()
        real = roots[np.isreal(roots)].real
        extrema = np.r_[-1.0, real[(real > -1) & (real < 1)], 1.0]
        negative = extrema[model(extrema) < -KNEE_TOLERANCE]
        if not negative.size:
            return (model * scale).convert(kind=Polynomial)

        constraints = np.union1d(constraints, negative)
        # Raise the constant term to give the solver a feasible starting point.
        start = coeffs.copy()
        start[0] += max(0.0, -np.min(model(constraints))) + 1e-5
        bounds = LinearConstraint(chebvander(constraints, degree), 0.0, np.inf)
        result = minimize(
            objective, start, jac=gradient, method="SLSQP", constraints=[bounds],
            options={"ftol": 1e-11, "maxiter": 100},
        )
        if not result.success:
            raise RuntimeError(f"Could not fit a nonnegative knee trajectory: {result.message}")
        coeffs = result.x
    raise RuntimeError("Could not obtain a nonnegative knee trajectory across the window.")


def fit_polynomial(z, observations, degree, angle):
    if angle == "knee_flexion":
        return nonnegative_knee(z, observations, degree)
    return Chebyshev.fit(z, observations, degree, domain=[-1, 1]).convert(kind=Polynomial)


def rms(values):
    return np.sqrt(np.mean(values**2))


def blocked_rmse(z, observations, valid, degree, angle):
    # Retain the first and last valid frames as anchors in every fold.
    held_errors = []
    for hold in np.array_split(valid[1:-1], HOLDOUT_BLOCKS):
        train = np.setdiff1d(valid, hold, assume_unique=True)
        model = fit_polynomial(z[train], observations[train], degree, angle)
        held_errors.extend(model(z[hold]) - observations[hold])
    return rms(np.asarray(held_errors))


def evaluate_models(all_reps):
    candidates = {}
    records = []
    for rep in all_reps:
        for angle, observations in rep.angles.items():
            valid = np.flatnonzero(np.isfinite(observations))
            edge = rep.edge_mask(angle)
            interior = ~edge & np.isfinite(observations)
            if len(valid) < max(DEGREES) + HOLDOUT_BLOCKS or not interior.any():
                raise ValueError(f"Insufficient valid samples for {angle} in {rep.key}.")
            excursion = np.ptp(observations[valid])
            if excursion <= 0:
                raise ValueError(f"No angular excursion for {angle} in {rep.key}.")
            for degree in DEGREES:
                model = fit_polynomial(rep.z[valid], observations[valid], degree, angle)
                residual = model(rep.z[valid]) - observations[valid]
                training_rmse = rms(residual)
                cv = blocked_rmse(rep.z, observations, valid, degree, angle)
                acceleration = model.deriv(2)(rep.z) * (2 / rep.duration)**2
                interior_peak = np.max(np.abs(acceleration[interior]))
                edge_peak = np.max(np.abs(acceleration[edge]), initial=0.0)
                edge_ratio = edge_peak / interior_peak if interior_peak > 0.0 else np.nan
                records.append(dict(zip(KEY, rep.key)) | {
                    "angle": angle,
                    "degree": degree,
                    "n_observed": len(valid),
                    "excursion_deg": excursion,
                    "rmse_deg": training_rmse,
                    "rmse_pct_excursion": 100 * training_rmse / excursion,
                    "heldout_rmse_deg": cv,
                    "heldout_rmse_pct_excursion": 100 * cv / excursion,
                    "max_edge_to_interior_alpha_ratio": edge_ratio,
                })
                candidates[(rep.key, angle, degree)] = model

    results = pd.DataFrame(records)
    summary = results.groupby("degree", as_index=False).agg(
        mean_heldout_rmse_pct_excursion=("heldout_rmse_pct_excursion", "mean"),
        median_heldout_rmse_pct_excursion=("heldout_rmse_pct_excursion", "median"),
        median_rmse_pct_excursion=("rmse_pct_excursion", "median"),
        worst_max_edge_to_interior_alpha_ratio=("max_edge_to_interior_alpha_ratio", "max"),
    )
    chosen = int(summary.loc[summary.mean_heldout_rmse_pct_excursion.idxmin(), "degree"])
    summary["selected"] = summary.degree.eq(chosen)
    return chosen, candidates, results, summary


def frame_curves_and_metrics(all_reps, models, degree):
    frames_out = []
    coeffs_out = []
    metrics_out = []
    for rep in all_reps:
        info = dict(zip(KEY, rep.key))
        frames = rep.frames
        video_time = frames.fotograma.to_numpy() / FPS
        curves = frames[KEY + ["fotograma"]].copy()
        curves["time_video_s"] = video_time
        curves["time_rep_s"] = rep.time
        curves["cycle_pct"] = 50 * (rep.z + 1)
        curves["z"] = rep.z
        curves["left_hip_jump_raw_gt_15_px"] = frames.left_hip_paso_revisar.to_numpy()
        curves["left_shoulder_estimated_with_plates"] = rep.key[1] == PLATES
        curves["left_shoulder_interpolated_short_gap"] = (
            frames.left_shoulder_estado_filtro.eq("filtered_after_interpolation").to_numpy()
        )
        curves["knee_yolo_unfiltered_deg"] = frames.flexion_rodilla_izquierda_bruta_deg.to_numpy()
        for source in ("hip_knee_source", "trunk_angle_source"):
            if source in frames:
                curves[source] = frames[source].to_numpy()
        coeff_start = info | {
            "degree": degree, "t0_video_s": video_time[0], "duration_s": rep.duration,
        }
        for angle, observed in rep.angles.items():
            poly = models[(rep.key, angle, degree)]
            values = poly(rep.z)
            omega = poly.deriv(1)(rep.z) * 2 / rep.duration
            alpha = poly.deriv(2)(rep.z) * (2 / rep.duration)**2
            edge = rep.edge_mask(angle)
            valid = np.flatnonzero(np.isfinite(observed))
            fitted_only = ~np.isfinite(observed)

            curves[f"{angle}_prefit_deg"] = observed
            curves[f"{angle}_fit_deg"] = values
            curves[f"{angle}_omega_deg_s"] = omega
            curves[f"{angle}_alpha_deg_s2"] = alpha
            curves[f"{angle}_fit_rad"] = np.radians(values)
            curves[f"{angle}_omega_rad_s"] = np.radians(omega)
            curves[f"{angle}_alpha_rad_s2"] = np.radians(alpha)
            curves[f"{angle}_filter_edge"] = edge
            curves[f"{angle}_fit_only"] = fitted_only

            residual = values[valid] - observed[valid]
            observed_peak = valid[np.argmax(observed[valid])]
            fitted_peak = valid[np.argmax(values[valid])]
            interior = ~edge & ~fitted_only
            frame_index = frames.fotograma.to_numpy()
            metrics_out.append(info | {
                "angle": angle,
                "degree": degree,
                "duration_s": rep.duration,
                "n_frames": len(observed),
                "n_observed": len(valid),
                "n_fit_only": len(observed) - len(valid),
                "first_prefit_deg": observed[0],
                "last_prefit_deg": observed[-1],
                "prefit_min_deg": np.min(observed[valid]),
                "prefit_max_deg": observed[observed_peak],
                "fit_min_deg": np.min(values[valid]),
                "fit_max_deg": values[fitted_peak],
                "rmse_deg": rms(residual),
                "mae_deg": np.mean(np.abs(residual)),
                "max_abs_error_deg": np.max(np.abs(residual)),
                "peak_fit_minus_prefit_deg": values[fitted_peak] - observed[observed_peak],
                "prefit_max_time_rep_s": rep.time[observed_peak],
                "fit_max_time_rep_s": rep.time[fitted_peak],
                "prefit_max_frame": frame_index[observed_peak],
                "fit_max_frame": frame_index[fitted_peak],
                "peak_shift_frames": frame_index[fitted_peak] - frame_index[observed_peak],
                "omega_min_interior_deg_s": np.min(omega[interior]),
                "omega_max_interior_deg_s": np.max(omega[interior]),
                "alpha_min_interior_deg_s2": np.min(alpha[interior]),
                "alpha_max_interior_deg_s2": np.max(alpha[interior]),
            })
            coeffs = {f"a{i}_deg": value for i, value in enumerate(poly.coef)}
            coeffs_out.append(coeff_start | {"angle": angle} | coeffs)
        frames_out.append(curves)
    return pd.concat(frames_out, ignore_index=True), pd.DataFrame(coeffs_out), pd.DataFrame(metrics_out)


def summarize_conditions(metrics):
    return metrics.groupby(["condicion", "angle"], sort=False, as_index=False).agg(
        n_reps=("repeticion", "size"),
        window_mean_s=("duration_s", "mean"),
        window_sd_s=("duration_s", "std"),
        mean_prefit_peak_deg=("prefit_max_deg", "mean"),
        sd_prefit_peak_deg=("prefit_max_deg", "std"),
        min_prefit_peak_deg=("prefit_max_deg", "min"),
        max_prefit_peak_deg=("prefit_max_deg", "max"),
        mean_fit_peak_deg=("fit_max_deg", "mean"),
        sd_fit_peak_deg=("fit_max_deg", "std"),
        median_rmse_deg=("rmse_deg", "median"),
        max_abs_peak_error_deg=("peak_fit_minus_prefit_deg", lambda x: x.abs().max()),
        max_abs_peak_shift_frames=("peak_shift_frames", lambda x: x.abs().max()),
    )


def choose_cutoff(data):
    recheck = cutoff_comparison(data)
    recheck["passes"] = (recheck.excursion >= 96) & (recheck.peak <= 1) & (recheck.timing <= 1)
    common = recheck.groupby("cutoff").passes.all()
    if not common.any():
        raise ValueError("No cutoff meets the Chapter 03 sensitivity rule in both conditions.")
    cutoff = float(common[common].index.min())
    recheck["selected"] = recheck.cutoff.eq(cutoff)
    return cutoff, recheck


def run(coordinates, windows_path, output, handoff_path=HANDOFF):
    raw, _ = read_inputs(coordinates, windows_path)
    cutoff, recheck = choose_cutoff(raw)
    filtered = filter_coordinates(raw, effective_cutoff=cutoff)
    model_landmarks = apply_chapter05_landmarks(filtered, handoff_path)
    all_reps = list(repetitions(model_landmarks))
    degree, models, candidate_metrics, degree_summary = evaluate_models(all_reps)
    curves, coefficients, metrics = frame_curves_and_metrics(all_reps, models, degree)

    tables = {
        "03_Filtered_Coordinates_02_Reference": filtered,
        "04_Cutoff_Recheck": recheck,
        "04_Angular_Kinematics": curves,
        "04_Polynomial_Coefficients": coefficients,
        "04_Fit_Metrics": metrics,
        "04_Degree_Comparison": candidate_metrics,
        "04_Degree_Summary": degree_summary,
        "04_Condition_Summary": summarize_conditions(metrics),
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False, float_format="%.12g")

    print(f"{len(curves)} frames, {len(all_reps)} repetitions, {len(metrics)} fits")
    print(f"Effective cutoff {cutoff:g} Hz, selected polynomial degree {degree}")
    print(f"CSV results: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coordinates", type=Path,
                        default=ROOT / "inputs" / "Cinematica_YOLO_Sentadillas_02.csv")
    parser.add_argument("--windows", type=Path,
                        default=ROOT / "inputs" / "Ventanas_repeticiones_sentadilla.csv")
    parser.add_argument("--landmark-handoff", type=Path, default=HANDOFF,
                        help="Filtered hip and knee coordinates and provisional trunk from Chapter 05")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    run(args.coordinates, args.windows, args.output_dir, args.landmark_handoff)


if __name__ == "__main__":
    main()
