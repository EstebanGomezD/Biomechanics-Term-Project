"""Estimate sagittal hip, knee and ankle kinetics for the NTUST squat trials."""

from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import butter, savgol_filter, sosfiltfilt


ROOT = Path(__file__).resolve().parent
FPS = 30.0
GRAVITY = np.array([0.0, -9.81])
PIXEL_ORIGIN = np.array([0.0, 511.0])
IMAGE_TO_MODEL = np.array([1.0, -1.0])
JOINTS = ("hip", "knee", "ankle")
SEGMENTS = ("hat", "bar", "thigh_pair", "shank_pair")
KEY = ["video", "condition", "repetition", "frame_index"]
CONDITIONS = {"barra_sola": "barbell_only", "barra_con_discos": "barbell_plus_plates"}
ANGULAR_FIELDS = [f"{segment}_{value}" for segment in ("trunk", "thigh", "shank")
                  for value in ("fit_rad", "omega_rad_s", "alpha_rad_s2")]
PEAK_FIELDS = ["peak_abs_fx_N", "peak_fy_N", "peak_force_N", "peak_abs_moment_Nm"]
PEAK_TIMES = ["peak_fy_cycle_pct", "peak_moment_cycle_pct", "lowest_bar_cycle_pct"]
SOURCE_EDGE_FRAMES = 9
NOMINAL_WINDOW = 13
CORE_TRIM = SOURCE_EDGE_FRAMES + NOMINAL_WINDOW // 2


@dataclass(frozen=True)
class Scenario:
    name: str
    scale_case: str = "nominal"
    plate_thickness_m: float = 0.040
    loaded_trunk_offset_deg: float = 0.0
    window: int = NOMINAL_WINDOW
    degree: int = 3
    fixed_ankle: bool = False
    projected_leg_lengths: bool = False
    trim: int = CORE_TRIM


NOMINAL = Scenario("nominal")
SCENARIOS = (
    NOMINAL,
    Scenario("near_sole_25mm_plate", "near", 0.025),
    Scenario("near_sole_43mm_plate", "near", 0.043),
    Scenario("far_sole_25mm_plate", "far", 0.025),
    Scenario("far_sole_43mm_plate", "far", 0.043),
    Scenario("loaded_trunk_minus_3p6deg", loaded_trunk_offset_deg=-3.6),
    Scenario("loaded_trunk_plus_3p6deg", loaded_trunk_offset_deg=3.6),
    Scenario("local_cubic_9_frames", window=9),
    Scenario("five_point_differences", window=5, degree=4),
    Scenario("fixed_ankle", fixed_ankle=True),
    Scenario("pooled_projected_leg_lengths", projected_leg_lengths=True),
    Scenario("nine_edge_frames_only", trim=SOURCE_EDGE_FRAMES),
)


def read_inputs(folder):
    angles = pd.read_csv(folder / "04_Angular_Kinematics.csv").rename(columns={
        "condicion": "condition", "repeticion": "repetition", "fotograma": "frame_index",
    })
    angles["condition"] = angles["condition"].map(CONDITIONS)
    landmarks = pd.read_csv(folder / "Landmark_and_Trunk_Handoff.csv")
    bar = pd.read_csv(folder / "Barbell_Trajectory.csv")
    scale = pd.read_csv(folder / "Video_Scale.csv").set_index("video", verify_integrity=True)
    parameters = pd.read_csv(folder / "Model_Parameters.csv").set_index(
        ["element_id", "condition"], verify_integrity=True)

    angles, landmarks, bar = [table.set_index(KEY, verify_integrity=True).sort_index()
                              for table in (angles, landmarks, bar)]
    for source in (landmarks, bar):
        if not angles.index.equals(source.index):
            raise ValueError("The frame keys in Chapters 04 and 05 differ.")
        np.testing.assert_allclose(angles[["time_video_s", "time_rep_s"]],
                                   source[["time_video_s", "time_rep_s"]], rtol=0, atol=1e-7)
    if not angles["trunk_angle_source"].equals(landmarks["trunk_angle_source"]):
        raise ValueError("The angular fits do not identify the Chapter 05 trunk inputs.")
    np.testing.assert_allclose(
        angles[["trunk_fit_rad", "trunk_omega_rad_s", "trunk_alpha_rad_s2"]],
        landmarks[["trunk_angle_fit_rad", "trunk_angular_velocity_rad_s",
                   "trunk_angular_acceleration_rad_s2"]], rtol=0, atol=1e-7)
    if angles[["trunk_fit_only", "thigh_fit_only", "shank_fit_only"]].any().any():
        raise ValueError("Review the repetition windows with missing pre-fit orientations.")
    np.testing.assert_array_equal(bar["filter_edge_flag"], landmarks["fit_edge_flag"])
    for segment in ("trunk", "thigh", "shank"):
        np.testing.assert_array_equal(angles[f"{segment}_filter_edge"], bar["filter_edge_flag"])
    np.testing.assert_array_equal(bar["external_load_kg"], landmarks["external_load_kg"])
    np.testing.assert_allclose(bar["nominal_image_scale_m_per_px"],
                               scale.loc[bar.index.get_level_values("video"), "nominal_m_per_px"],
                               rtol=0, atol=1e-10)
    indispensable = ["ankle_u_ch04_px", "ankle_v_ch04_px", "hip_u_for_model_px",
                     "hip_v_for_model_px", "knee_u_for_model_px", "knee_v_for_model_px"]
    video_times = ["time_video_s", "time_rep_s", "cycle_pct"]
    data = (angles[video_times + ANGULAR_FIELDS + ["hip_knee_source", "trunk_angle_source"]]
            .join(landmarks[indispensable])
            .join(bar.drop(columns=["time_video_s", "time_rep_s"]))
            .reset_index())
    if not np.isfinite(data[ANGULAR_FIELDS + indispensable]).all().all():
        raise ValueError("A required Chapter 04 fit or Chapter 05 landmark is missing.")
    return data, scale, parameters


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def to_metric(pixels, scale):
    return (pixels - PIXEL_ORIGIN) * IMAGE_TO_MODEL * scale


def filter_midpoint(pixel_path):
    # Same two-pass Butterworth as Chapters 03 and 05 (effective cutoff 4 Hz).
    cutoff = FPS / np.pi * np.arctan(np.tan(np.pi * 4.0 / FPS) / (np.sqrt(2) - 1)**0.25)
    return sosfiltfilt(butter(2, cutoff, fs=FPS, output="sos"), pixel_path, axis=0)


def geometry(data, scale, scenario):
    """Return clip scales and filtered bar pixels in a Chapter 05 geometry case."""
    if scenario.scale_case == "nominal":
        return scale["nominal_m_per_px"], data[["midpoint_u_filtered_px", "midpoint_v_filtered_px"]]

    clip_scale = scale[f"sensitivity_{scenario.scale_case}_sole_mm_per_px"] / 1000.0
    loaded = data["condition"].eq("barbell_plus_plates").to_numpy()
    diameter_px = data.loc[loaded, "near_plate_visible_diameter_px"].to_numpy()
    lambda_loaded = (0.415 - scenario.plate_thickness_m) / 1.100
    lambda_bare = 0.415 / 1.100
    plate_depth = 0.450 / (data.loc[loaded, "video"].map(clip_scale).to_numpy() * diameter_px)
    tip_depth = (plate_depth - lambda_loaded) / (1.0 - lambda_loaded)
    factor = np.full(len(data), 1.0 + (1.0 / lambda_bare - 1.0) * np.median(tip_depth))
    factor[loaded] = plate_depth / lambda_loaded
    tip = data[["tip_u_px", "tip_v_px"]].to_numpy()
    near = data[["near_reference_u_px", "near_reference_v_px"]].to_numpy()
    midpoint_raw = tip + factor[:, None] * (near - tip)
    filtered = np.empty_like(midpoint_raw)
    for row_indices in data.groupby(KEY[:3], sort=False).indices.values():
        filtered[row_indices] = filter_midpoint(midpoint_raw[row_indices])
    return clip_scale, pd.DataFrame(filtered, index=data.index,
                                    columns=["midpoint_u_filtered_px", "midpoint_v_filtered_px"])


def local_kinematics(positions, scenario):
    # A common local fit supplies positions and accelerations in SI units.
    return tuple(savgol_filter(positions, scenario.window, scenario.degree, deriv=order,
                               delta=1.0 / FPS, axis=0, mode="interp") for order in (0, 2))


def segment_vectors(theta, omega, alpha):
    direction = np.stack([np.cos(theta), np.sin(theta)], axis=-1)
    normal = np.stack([-np.sin(theta), np.cos(theta)], axis=-1)
    acceleration = alpha[..., None] * normal - omega[..., None]**2 * direction
    return direction, acceleration


def joint_balances(joints, com, acceleration, alpha, masses, inertias):
    """Positive reaction is distal on proximal, in the Chapter 05 coordinates."""
    force_terms = (acceleration - GRAVITY) * masses[None, :, None]
    spin_terms = alpha * inertias
    force = np.cumsum(force_terms, axis=1)[:, 1:]
    moment = np.column_stack([
        (spin_terms[:, :j+2] + cross(com[:, :j+2] - joints[:, j:j+1],
                                   force_terms[:, :j+2])).sum(axis=1)
        for j in range(3)
    ])
    return force, moment, force_terms, spin_terms


def free_body_residuals(joints, com, acceleration, alpha, masses, inertias, forces, moments):
    """Check the individual free-body diagrams about their COMs."""
    f = forces[:, 0] + (masses[0] + masses[1]) * GRAVITY
    f -= masses[0]*acceleration[:, 0] + masses[1]*acceleration[:, 1]
    m = moments[:, 0] + cross(joints[:, 0] - com[:, 0], forces[:, 0])
    m -= inertias[0] * alpha[:, 0]
    m -= cross(com[:, 1] - com[:, 0], masses[1] * (acceleration[:, 1] - GRAVITY))
    force_residuals = [f]
    moment_residuals = [m]
    for j, body in [(1, 2), (2, 3)]:
        f = forces[:, j] - forces[:, j-1] + masses[body]*GRAVITY
        f -= masses[body]*acceleration[:, body]
        m = moments[:, j] - moments[:, j-1]
        m += cross(joints[:, j] - com[:, body], forces[:, j])
        m -= cross(joints[:, j-1] - com[:, body], forces[:, j-1])
        m -= inertias[body]*alpha[:, body]
        force_residuals.append(f)
        moment_residuals.append(m)
    return [float(np.max(np.abs(x))) for x in (force_residuals, moment_residuals)]


def model_parameters(parameters, condition, projected_lengths=None):
    links = parameters.loc[[("hat", "both"), ("thigh_pair", "both"), ("shank_pair", "both")]]
    body_masses = links["sagittal_model_mass_kg"].to_numpy()
    bar_mass = parameters.loc[("bar_assembly", condition), "sagittal_model_mass_kg"]
    foot_mass = parameters.loc[("foot_pair", "both"), "sagittal_model_mass_kg"]
    length = links["nominal_length_m"].to_numpy()
    com_fraction = links["com_fraction_from_proximal"].to_numpy()
    gyration = links["radius_of_gyration_divided_by_length"].to_numpy()
    inertia = body_masses * (gyration * length)**2
    np.testing.assert_allclose(inertia, links["nominal_sagittal_inertia_about_com_kg_m2"], atol=5e-7)
    np.testing.assert_allclose(body_masses.sum() + foot_mass, 77.0, atol=1e-8)
    if projected_lengths is not None:
        length = length.copy()
        length[1:] = projected_lengths
        inertia = body_masses * (gyration * length)**2
    masses = np.insert(body_masses, 1, bar_mass)
    inertias = np.insert(inertia, 1, 0.0)
    return masses, inertias, length, com_fraction


def pooled_leg_lengths(data, scales):
    lengths = []
    for (video, _, _), rep in data.groupby(KEY[:3], sort=False):
        core = rep.iloc[CORE_TRIM:-CORE_TRIM]
        hip = core[["hip_u_for_model_px", "hip_v_for_model_px"]].to_numpy()
        knee = core[["knee_u_for_model_px", "knee_v_for_model_px"]].to_numpy()
        ankle = core[["ankle_u_ch04_px", "ankle_v_ch04_px"]].to_numpy()
        image_lengths = np.column_stack([np.linalg.norm(hip - knee, axis=1),
                                         np.linalg.norm(knee - ankle, axis=1)])
        lengths.append(np.median(image_lengths, axis=0) * scales.loc[video])
    return np.median(lengths, axis=0)


def run_repetition(rep, scale, bar_px, parameters, scenario, projected_lengths):
    condition = rep["condition"].iloc[0]
    masses, inertias, (lt, lth, ls), (ct, cth, cs) = model_parameters(
        parameters, condition, projected_lengths if scenario.projected_leg_lengths else None)
    np.testing.assert_allclose(rep["external_load_kg"], masses[1])
    np.testing.assert_allclose(rep["time_video_s"], rep["frame_index"] / FPS, rtol=0, atol=1e-7)
    np.testing.assert_array_equal(np.diff(rep["frame_index"]), 1)
    ordinal = np.minimum(np.arange(len(rep)), np.arange(len(rep))[::-1])
    np.testing.assert_array_equal(rep["filter_edge_flag"], ordinal < SOURCE_EDGE_FRAMES)
    usable = ordinal >= scenario.trim

    ankle_observed = to_metric(rep[["ankle_u_ch04_px", "ankle_v_ch04_px"]].to_numpy(), scale)
    ankle, ankle_accel = local_kinematics(ankle_observed, scenario)
    if scenario.fixed_ankle:
        ankle[:] = np.median(ankle_observed[usable], axis=0)
        ankle_accel[:] = 0.0
    bar, bar_accel = local_kinematics(to_metric(bar_px.to_numpy(), scale), scenario)

    theta, omega, alpha = [rep[[f"{s}_{suffix}" for s in ("trunk", "thigh", "shank")]].to_numpy()
                            for suffix in ("fit_rad", "omega_rad_s", "alpha_rad_s2")]
    if condition == "barbell_plus_plates":
        theta[:, 0] += np.radians(scenario.loaded_trunk_offset_deg)
    unit, unit_accel = segment_vectors(theta, omega, alpha)
    knee = ankle + ls * unit[:, 2]
    hip = knee + lth * unit[:, 1]
    knee_accel = ankle_accel + ls * unit_accel[:, 2]
    hip_accel = knee_accel + lth * unit_accel[:, 1]

    joints = np.stack([hip, knee, ankle], axis=1)
    com = np.stack([hip + ct*lt*unit[:, 0], bar,
                    hip - cth*lth*unit[:, 1], knee - cs*ls*unit[:, 2]], axis=1)
    acceleration = np.stack([hip_accel + ct*lt*unit_accel[:, 0], bar_accel,
                             hip_accel - cth*lth*unit_accel[:, 1],
                             knee_accel - cs*ls*unit_accel[:, 2]], axis=1)
    segment_alpha = np.insert(alpha, 1, 0.0, axis=1)
    force, moment, force_terms, spin = joint_balances(
        joints, com, acceleration, segment_alpha, masses, inertias)
    residuals = free_body_residuals(joints, com, acceleration, segment_alpha,
                                    masses, inertias, force, moment)
    if max(residuals) > 1e-9 or not np.isfinite(force).all() or not np.isfinite(moment).all():
        raise ValueError("Numerical force or moment closure failed.")

    hip_observed = to_metric(rep[["hip_u_for_model_px", "hip_v_for_model_px"]].to_numpy(), scale)
    knee_observed = to_metric(rep[["knee_u_for_model_px", "knee_v_for_model_px"]].to_numpy(), scale)
    values = {"scenario": scenario.name, "scale_m_per_px": scale, "use_for_peaks": usable,
              "distance_from_edge_frames": ordinal, "ankle_input_x_m": ankle_observed[:, 0],
              "ankle_input_y_m": ankle_observed[:, 1], "ankle_ax_m_s2": ankle_accel[:, 0],
              "ankle_ay_m_s2": ankle_accel[:, 1],
              "hip_landmark_distance_m": np.linalg.norm(hip - hip_observed, axis=1),
              "knee_landmark_distance_m": np.linalg.norm(knee - knee_observed, axis=1)}
    for i, joint in enumerate(JOINTS):
        values[f"{joint}_x_m"], values[f"{joint}_y_m"] = joints[:, i].T
        values[f"{joint}_fx_N"], values[f"{joint}_fy_N"] = force[:, i].T
        values[f"{joint}_force_N"] = np.linalg.norm(force[:, i], axis=1)
        values[f"{joint}_moment_Nm"] = moment[:, i]
    for i, segment in enumerate(SEGMENTS):
        values[f"{segment}_com_x_m"], values[f"{segment}_com_y_m"] = com[:, i].T
        values[f"{segment}_ax_m_s2"], values[f"{segment}_ay_m_s2"] = acceleration[:, i].T
        values[f"{segment}_spin_moment_Nm"] = spin[:, i]
    markers = ["time_video_s", "time_rep_s", "cycle_pct", "external_load_kg", "filter_edge_flag",
               "hip_knee_source", "trunk_angle_source"]
    results = pd.concat([rep[KEY + markers], pd.DataFrame(values, index=rep.index)], axis=1)

    lowest = results.loc[usable, "bar_com_y_m"].idxmin()
    example = []
    if condition == "barbell_plus_plates" and rep["repetition"].iloc[0] == 3 and scenario == NOMINAL:
        i = rep.index.get_loc(lowest)
        for j, joint in enumerate(JOINTS):
            for b in range(j+2):
                arm = com[i, b] - joints[i, j]
                px, py = force_terms[i, b]
                torque = cross(arm, force_terms[i, b])
                example.append({"joint": joint, "segment": SEGMENTS[b],
                                "frame_index": int(rep.loc[lowest, "frame_index"]),
                                "time_video_s": float(rep.loc[lowest, "time_video_s"]),
                                "mass_kg": masses[b], "dx_m": arm[0], "dy_m": arm[1],
                                "ax_m_s2": acceleration[i, b, 0], "ay_m_s2": acceleration[i, b, 1],
                                "term_fx_N": px, "term_fy_N": py, "arm_moment_Nm": torque,
                                "spin_moment_Nm": spin[i, b], "total_term_moment_Nm": torque+spin[i, b]})
    return results, residuals, example


def repetition_peaks(rep):
    valid = rep[rep["use_for_peaks"]]
    t = valid["cycle_pct"]
    bottom = t.loc[valid["bar_com_y_m"].idxmin()]
    trial = rep.iloc[0][KEY[:3] + ["external_load_kg", "scenario"]].to_dict()
    rows = []
    for joint in JOINTS:
        fx, fy = valid[f"{joint}_fx_N"], valid[f"{joint}_fy_N"]
        force, moment = valid[f"{joint}_force_N"], valid[f"{joint}_moment_Nm"]
        signed_peak = moment.loc[moment.abs().idxmax()]
        peak_time_s = valid.loc[moment.abs().idxmax(), "time_rep_s"]
        bottom_time_s = valid.loc[valid["bar_com_y_m"].idxmin(), "time_rep_s"]
        rows.append({**trial, "joint": joint, "frames_available": len(rep),
                     "frames_used": len(valid), "lowest_bar_cycle_pct": bottom,
                     "peak_abs_fx_N": fx.abs().max(), "peak_fy_N": fy.max(),
                     "peak_fy_cycle_pct": t.loc[fy.idxmax()], "peak_force_N": force.max(),
                     "peak_abs_moment_Nm": abs(signed_peak), "signed_peak_moment_Nm": signed_peak,
                     "peak_moment_cycle_pct": t.loc[moment.abs().idxmax()],
                     "peak_moment_relative_to_bottom_s": peak_time_s - bottom_time_s,
                     "peak_fy_frame": int(valid.loc[fy.idxmax(), "frame_index"]),
                     "peak_moment_frame": int(valid.loc[moment.abs().idxmax(), "frame_index"])})
    return rows


def condition_summary(peaks):
    rows = []
    for key, group in peaks.groupby(["scenario", "condition", "joint"], sort=False):
        data = dict(zip(["scenario", "condition", "joint"], key))
        data["n_reps"] = len(group)
        for field in PEAK_FIELDS + PEAK_TIMES + ["signed_peak_moment_Nm"]:
            data[f"median_{field}"] = group[field].median()
        for field in PEAK_FIELDS:
            data[f"q25_{field}"] = group[field].quantile(0.25)
            data[f"q75_{field}"] = group[field].quantile(0.75)
        rows.append(data)
    return pd.DataFrame(rows)


def condition_curves(frames):
    usable = frames[frames["use_for_peaks"]]
    coverage = usable.groupby(KEY[:3])["cycle_pct"].agg(["min", "max"])
    # Report group bands on the sector supported by all 11 repetitions.
    grid = np.arange(np.ceil(coverage["min"].max()), np.floor(coverage["max"].min())+1)
    rows = []
    for condition, group in usable.groupby("condition", sort=False):
        repetitions = list(group.groupby("repetition", sort=False))
        for joint in JOINTS:
            for measure in ("fx_N", "fy_N", "force_N", "moment_Nm"):
                field = f"{joint}_{measure}"
                interpolated = np.stack([np.interp(grid, rep["cycle_pct"], rep[field])
                                         for _, rep in repetitions])
                q25, median, q75 = np.quantile(interpolated, [0.25, 0.50, 0.75], axis=0)
                rows.append(pd.DataFrame({"condition": condition, "joint": joint, "measure": measure,
                                          "cycle_pct": grid, "n_reps": len(repetitions),
                                          "q25": q25, "median": median, "q75": q75}))
    return pd.concat(rows, ignore_index=True)


def static_checks(parameters):
    joints = np.array([[[0.0, 0.9], [0.0, 0.5], [0.0, 0.1]]])
    com = np.array([[[0.0, 1.2], [0.0, 1.5], [0.0, 0.7], [0.0, 0.3]]])
    results = {}
    for condition, reference in [("barbell_only", [708.34, 859.41, 929.66]),
                                 ("barbell_plus_plates", [1002.64, 1153.71, 1223.96])]:
        masses, inertias, _, _ = model_parameters(parameters, condition)
        zero_a, zero_alpha = np.zeros((1, 4, 2)), np.zeros((1, 4))
        force, moment, _, _ = joint_balances(joints, com, zero_a, zero_alpha, masses, inertias)
        np.testing.assert_allclose(force[0, :, 1], reference, atol=0.005, rtol=0)
        np.testing.assert_allclose(force[0, :, 0], 0, atol=1e-10)
        np.testing.assert_allclose(moment, 0, atol=1e-10)
        shifted = com.copy()
        shifted[0, 1, 0] += 0.1
        _, offset_moment, _, _ = joint_balances(joints, shifted, zero_a, zero_alpha, masses, inertias)
        np.testing.assert_allclose(offset_moment[0], 0.1*masses[1]*9.81, atol=1e-10)
        results[condition] = {"fy_N": force[0, :, 1].tolist(),
                              "fx_N": force[0, :, 0].tolist(), "mz_Nm": moment[0].tolist(),
                              "bar_0p10m_posterior_mz_Nm": offset_moment[0].tolist()}
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=ROOT / "inputs")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    data, scale, parameters = read_inputs(args.inputs)
    static = static_checks(parameters)
    observed_lengths = pooled_leg_lengths(data, scale["nominal_m_per_px"])
    args.output.mkdir(parents=True, exist_ok=True)
    peaks, frames, example, residuals = [], [], [], []
    for scenario in SCENARIOS:
        clip_scale, bar_pixels = geometry(data, scale, scenario)
        for (video, _, _), rep in data.groupby(KEY[:3], sort=False):
            result, residual, worked_terms = run_repetition(
                rep, clip_scale.loc[video], bar_pixels.loc[rep.index], parameters, scenario,
                observed_lengths)
            residuals.append(residual)
            peaks.extend(repetition_peaks(result))
            if scenario == NOMINAL:
                frames.append(result)
                example.extend(worked_terms)
    frames = pd.concat(frames, ignore_index=True)
    peaks = pd.DataFrame(peaks)
    curves = condition_curves(frames)
    static["numerical_checks"] = {"joined_frames": len(frames),
                                  "repetitions": len(frames[KEY[:3]].drop_duplicates()),
                                  "nominal_core_frames": int(frames["use_for_peaks"].sum()),
                                  "max_force_residual_N": np.max(residuals, axis=0)[0],
                                  "max_moment_residual_Nm": np.max(residuals, axis=0)[1],
                                  "alternative_projected_thigh_length_m": observed_lengths[0],
                                  "alternative_projected_shank_length_m": observed_lengths[1],
                                  "common_curve_start_pct": curves["cycle_pct"].min(),
                                  "common_curve_end_pct": curves["cycle_pct"].max()}
    for filename, table in [
        ("06_Frame_Kinetics.csv", frames), ("06_Repetition_Peaks.csv", peaks),
        ("06_Condition_Summary.csv", condition_summary(peaks)),
        ("06_Condition_Curves.csv", curves), ("06_Worked_Example.csv", pd.DataFrame(example)),
    ]:
        table.to_csv(args.output / filename, index=False, float_format="%.9g")
    (args.output / "06_Numerical_Checks.json").write_text(json.dumps(static, indent=2) + "\n",
                                                           encoding="utf-8")
    print(json.dumps(static["numerical_checks"], indent=2))


if __name__ == "__main__":
    main()
