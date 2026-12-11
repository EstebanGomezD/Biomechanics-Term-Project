# Squat analysis with YOLOv8n Pose and OpenCV

## Run on Windows

1. Extract the ZIP and place `IMG_2006.mp4` and `IMG_2008.mp4` next to `sentadilla_opencv.py`.
2. Open Anaconda Prompt in that folder and activate a Python 3.12 environment.
3. Run the following commands.

```bat
python -m pip install -r requirements.txt
python sentadilla_opencv.py
```

If the source videos are in a different folder, pass its path.

```bat
python sentadilla_opencv.py --videos-dir "C:\Path\To\Videos"
```

The `resultados` directory contains the annotated clips `IMG_2006_yolo.mp4` and `IMG_2008_yolo.mp4`, plus `Cinematica_preliminar_YOLO_sentadilla.csv`. The two clips cover the selected squat repetitions. The CSV stores image coordinates in pixels, with x increasing rightward and y increasing downward.

OpenCV reads and annotates each frame. ONNX Runtime runs YOLO on the CPU. Left knee flexion is computed from the hip, knee and ankle when all three keypoint scores are at least 0.50. The displayed angles are unfiltered 2D estimates. The yellow marker in the clip with plates shows the model's estimate of the occluded shoulder.

The script uses the original model, region of interest and repetition windows. Using OpenCV for frame reading and resizing produced an average absolute difference of 1.1° and a maximum of 13.3° in unfiltered knee flexion across the same 748 frames compared with the earlier CSV. Process both conditions with the same implementation for the report.

## Model

The included `yolov8n-pose.onnx` is Ultralytics YOLOv8n Pose trained on COCO Pose. The analysis used the [ONNX export hosted by Xenova](https://huggingface.co/Xenova/yolov8n-pose/tree/main/onnx). Its metadata identifies the model license as [AGPL-3.0](https://www.ultralytics.com/license). The license text is included in `LICENCIA_MODELO.txt`. The YOLO source code is in the [Ultralytics repository](https://github.com/ultralytics/ultralytics). See [OpenCV's video I/O examples](https://docs.opencv.org/4.x/dd/d43/tutorial_py_video_display.html) and the [ONNX Runtime Python API](https://onnxruntime.ai/docs/api/python/api_summary.html).
