"""Process the 11 squat repetitions with YOLOv8n Pose and OpenCV."""

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from math import atan2, degrees, isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import onnxruntime as ort

PACKAGE = Path(__file__).resolve().parent
IMAGE_SIZE = 640
PERSON_MIN_SCORE = 0.25
JOINT_MIN_SCORE = 0.50

# COCO indices for the keypoints used in this project.
LANDMARKS = {
    "left_shoulder": 5, "right_shoulder": 6,
    "left_hip": 11, "right_hip": 12,
    "left_knee": 13, "right_knee": 14,
    "left_ankle": 15, "right_ankle": 16,
}
LEFT_LEG = ("left_hip", "left_knee", "left_ankle")
COORDINATE_FIELDS = [
    f"{name}_{field}"
    for name in LANDMARKS
    for field in ("x_px", "y_px", "confianza")
]
CSV_HEADER = [
    "video", "condicion", "repeticion", "fotograma", "tiempo_s",
    "confianza_persona", *COORDINATE_FIELDS,
    "calidad_preliminar_pierna_izquierda", "flexion_rodilla_izquierda_bruta_deg",
]


@dataclass(frozen=True)
class Trial:
    number: int
    condition: str
    start_s: float
    end_s: float


def read_trials(path):
    trials = defaultdict(list)
    with path.open(newline="", encoding="utf-8-sig") as csv_file:
        for row in csv.DictReader(csv_file):
            source = row["video"]
            trial = Trial(
                int(row["repeticion"]), row["condicion"],
                float(row["inicio_aprox_s"]), float(row["fin_aprox_s"]),
            )
            if not 0 <= trial.start_s < trial.end_s:
                raise ValueError(f"Invalid time window in {source}, repetition {trial.number}")
            if trials[source] and trials[source][-1].end_s >= trial.start_s:
                raise ValueError(f"Overlapping time windows in {source}")
            trials[source].append(trial)
    if not trials:
        raise ValueError("The repetition window CSV is empty.")
    return trials


def estimate_pose(session, frame, crop_left, crop_right):
    """Return YOLO keypoints in the original video pixel coordinates."""
    roi = frame[:, crop_left:crop_right]
    height, width = roi.shape[:2]
    scale = min(IMAGE_SIZE / width, IMAGE_SIZE / height)
    scaled_w, scaled_h = round(width * scale), round(height * scale)
    pad_x = (IMAGE_SIZE - scaled_w) // 2
    pad_y = (IMAGE_SIZE - scaled_h) // 2
    resized = cv2.resize(roi, (scaled_w, scaled_h), interpolation=cv2.INTER_LINEAR)
    image = np.full((IMAGE_SIZE, IMAGE_SIZE, 3), 114, dtype=np.uint8)
    image[pad_y:pad_y + scaled_h, pad_x:pad_x + scaled_w] = resized
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    tensor = np.ascontiguousarray(rgb.transpose(2, 0, 1)[None], dtype=np.float32)
    tensor /= 255.0

    # The included YOLOv8n Pose ONNX model outputs [1, 56, 8400].
    # Each candidate contains a box, a person score, and 17 (x, y, score) keypoints.
    predictions = session.run(None, {"images": tensor})[0][0].T
    center_x, _, bbox_w, bbox_h, scores = predictions[:, :5].T
    valid = (
        (scores > PERSON_MIN_SCORE) & (bbox_w > 50) & (bbox_h > 160)
        & (center_x > pad_x + 40) & (center_x < pad_x + scaled_w - 40)
    )
    if not np.any(valid):
        return None, {}
    index = int(np.argmax(np.where(valid, scores, -1)))
    keypoints = predictions[index, 5:].reshape(17, 3).copy()
    keypoints[:, 0] = (keypoints[:, 0] - pad_x) / (scaled_w / width) + crop_left
    keypoints[:, 1] = (keypoints[:, 1] - pad_y) / (scaled_h / height)
    return float(scores[index]), {
        name: tuple(map(float, keypoints[i])) for name, i in LANDMARKS.items()
    }


def flexion_degrees(points):
    """Calculate 180 degrees minus the interior hip–knee–ankle angle."""
    if any(name not in points or points[name][2] < JOINT_MIN_SCORE for name in LEFT_LEG):
        return None
    hip, knee, ankle = (np.asarray(points[name][:2]) for name in LEFT_LEG)
    thigh = hip - knee
    shank = ankle - knee
    if np.linalg.norm(thigh) <= 1e-6 or np.linalg.norm(shank) <= 1e-6:
        return None
    cross = thigh[0] * shank[1] - thigh[1] * shank[0]
    return 180.0 - degrees(atan2(abs(cross), float(thigh @ shank)))


def draw_overlay(frame, trial, time_s, points, angle):
    """Draw the left leg and mark the occluded shoulder separately."""
    turquoise = (242, 228, 85)
    amber = (80, 186, 255)
    loaded = trial.condition == "barra_con_discos"
    draw_points = {
        name: (round(x), round(y))
        for name, (x, y, score) in points.items()
        if (score >= JOINT_MIN_SCORE or (loaded and name == "left_shoulder"))
        and 0 <= x < frame.shape[1] and 0 <= y < frame.shape[0]
    }
    chain = LEFT_LEG if loaded else ("left_shoulder", *LEFT_LEG)
    for proximal, distal in zip(chain, chain[1:]):
        if proximal in draw_points and distal in draw_points:
            a, b = draw_points[proximal], draw_points[distal]
            cv2.line(frame, a, b, (18, 18, 18), 7, cv2.LINE_AA)
            cv2.line(frame, a, b, turquoise, 3, cv2.LINE_AA)
    for name in chain:
        if name in draw_points:
            cv2.circle(frame, draw_points[name], 7, (18, 18, 18), -1, cv2.LINE_AA)
            cv2.circle(frame, draw_points[name], 5, turquoise, -1, cv2.LINE_AA)
    if loaded and "left_shoulder" in draw_points:
        cv2.circle(frame, draw_points["left_shoulder"], 7, amber, 2, cv2.LINE_AA)

    condition = "Barbell + plates" if loaded else "Barbell only"
    readout = f"{angle:.1f} deg" if angle is not None else "Review"
    captions = [
        f"{condition} | Rep {trial.number} | {time_s:.2f} s",
        f"Left knee flexion | {readout} (unfiltered)",
    ]
    if loaded:
        captions.append("Yellow marker | Occluded shoulder estimated by YOLO")
    for index, label in enumerate(captions):
        origin = (16, 28 + 26 * index)
        cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (18, 18, 18), 4, cv2.LINE_AA)
        cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (248, 248, 248), 1, cv2.LINE_AA)


def process_video(session, source, trials, output_path, csv_writer):
    capture = cv2.VideoCapture(str(source))
    video_writer = None
    try:
        if not capture.isOpened():
            raise OSError(f"Could not open {source}")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not isfinite(fps) or fps <= 0 or width <= 0 or height <= 0:
            raise ValueError(f"Could not read video properties for {source.name}")

        # Scale the region of interest from the 910 x 512 source to the input width.
        crop_left, crop_right = round(315 * width / 910), round(605 * width / 910)
        video_writer = cv2.VideoWriter(
            str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
        )
        if not video_writer.isOpened():
            raise OSError(f"Could not create {output_path}")

        trial_index = 0
        frame_index = 0
        frames_per_trial = [0] * len(trials)
        while trial_index < len(trials):
            success, frame = capture.read()
            if not success:
                break
            time_s = frame_index / fps
            while trial_index < len(trials) and time_s > trials[trial_index].end_s:
                trial_index += 1
            if trial_index < len(trials) and time_s >= trials[trial_index].start_s:
                trial = trials[trial_index]
                score, points = estimate_pose(session, frame, crop_left, crop_right)
                angle = flexion_degrees(points)
                row = [
                    source.name, trial.condition, trial.number, frame_index,
                    f"{time_s:.6f}", f"{score:.4f}" if score is not None else "",
                ]
                for name in LANDMARKS:
                    if name in points:
                        x, y, confidence = points[name]
                        row.extend((f"{x:.2f}", f"{y:.2f}", f"{confidence:.4f}"))
                    else:
                        row.extend(("", "", ""))
                row.append("confianza_suficiente" if angle is not None else "revisar")
                row.append(f"{angle:.2f}" if angle is not None else "")
                csv_writer.writerow(row)
                draw_overlay(frame, trial, time_s, points, angle)
                video_writer.write(frame)
                frames_per_trial[trial_index] += 1
            frame_index += 1

        if any(count == 0 for count in frames_per_trial) or (frame_index - 1) / fps < trials[-1].end_s - 1 / fps:
            raise ValueError(f"{source.name} does not cover all repetition windows in the CSV.")
        print(f"{source.name}: {sum(frames_per_trial)} frames across {len(trials)} repetitions.", flush=True)
    finally:
        capture.release()
        if video_writer is not None:
            video_writer.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--videos-dir", type=Path, default=PACKAGE,
                        help="Directory containing the two source MP4 files.")
    parser.add_argument("--salida", type=Path, default=PACKAGE / "resultados",
                        help="Output directory for the annotated videos and CSV.")
    args = parser.parse_args()

    trials_by_video = read_trials(PACKAGE / "Ventanas_repeticiones_sentadilla.csv")
    for name in trials_by_video:
        if not (args.videos_dir / name).is_file():
            raise FileNotFoundError(f"Missing source video {args.videos_dir / name}")

    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    session = ort.InferenceSession(
        str(PACKAGE / "yolov8n-pose.onnx"), options, providers=["CPUExecutionProvider"]
    )
    args.salida.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="yolo_", dir=args.salida) as work_dir:
        stage = Path(work_dir)
        with (stage / "Cinematica_preliminar_YOLO_sentadilla.csv").open(
            "w", newline="", encoding="utf-8"
        ) as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(CSV_HEADER)
            for name, trials in trials_by_video.items():
                source = args.videos_dir / name
                process_video(session, source, trials, stage / f"{source.stem}_yolo.mp4", writer)
        for file in stage.iterdir():
            file.replace(args.salida / file.name)
    print(f"Results saved to {args.salida.resolve()}", flush=True)


if __name__ == "__main__":
    main()
